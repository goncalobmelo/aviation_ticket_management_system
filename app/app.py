#!/usr/bin/python3
# Copyright (c) BDist Development Team
# Distributed under the terms of the Modified BSD License.
import os
from logging.config import dictConfig

from flask import Flask, jsonify, request
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from psycopg.rows import namedtuple_row
from psycopg_pool import ConnectionPool

dictConfig(
    {
        "version": 1,
        "formatters": {
            "default": {
                "format": "[%(asctime)s] %(levelname)s in %(module)s:%(lineno)s - %(funcName)20s(): %(message)s",
            }
        },
        "handlers": {
            "wsgi": {
                "class": "logging.StreamHandler",
                "stream": "ext://flask.logging.wsgi_errors_stream",
                "formatter": "default",
            }
        },
        "root": {"level": "INFO", "handlers": ["wsgi"]},
    }
)

RATELIMIT_STORAGE_URI = os.environ.get("RATELIMIT_STORAGE_URI", "memory://")

app = Flask(__name__)
app.config.from_prefixed_env()
log = app.logger
limiter = Limiter(
    get_remote_address,
    app=app,
    default_limits=["200 per day", "50 per hour"],
    storage_uri=RATELIMIT_STORAGE_URI,
)

# Use the DATABASE_URL environment variable if it exists, otherwise use the default.
# Use the format postgres://username:password@hostname/database_name to connect to the database.
DATABASE_URL = os.environ.get("DATABASE_URL", "postgres://aviacao:aviacao@postgres/aviacao")

pool = ConnectionPool(
    conninfo=DATABASE_URL,
    kwargs={
        "autocommit": True,  # If True don’t start transactions automatically.
        "row_factory": namedtuple_row,
    },
    min_size=4,
    max_size=10,
    open=True,
    # check=ConnectionPool.check_connection,
    name="postgres_pool",
    timeout=5,
)

@app.route("/", methods=("GET",))
@limiter.limit("1 per second")
def aeroportos():
    with pool.connection() as conn:
        with conn.cursor() as cur:
            aeroportos = cur.execute(
                """
                SELECT nome, cidade
                FROM aeroporto
                ORDER BY cidade DESC;
                """,
                {},
            ).fetchall()

    return jsonify(aeroportos), 200

@app.route("/voos/<partida>", methods=("GET",))
@limiter.limit("1 per second")
def partidas(partida):
    with pool.connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT 1 FROM aeroporto WHERE codigo = %(partida)s", {"partida": partida})
            if cur.fetchone() is None:
                return jsonify({"message": "Aeroporto não encontrado.", "status": "error"}), 404

            voos = cur.execute(
                """
                SELECT no_serie, hora_partida, chegada
                FROM voo
                WHERE partida = %(partida)s
                AND hora_partida > NOW()
                AND hora_partida < NOW() + INTERVAL '12 hours'
                ORDER BY hora_partida;
                """,
                {"partida": partida},
            ).fetchall()
    
    return jsonify(voos), 200

@app.route("/voos/<partida>/<chegada>", methods=("GET",))
@limiter.limit("1 per second")
def voos(partida, chegada):
    if partida == chegada:
        return jsonify({"message": "Os aeroportos de partida e chegada devem ser diferentes.", "status": "error"}), 404

    with pool.connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT 1 FROM aeroporto WHERE codigo = %(partida)s", {"partida": partida})
            if cur.fetchone() is None:
                return jsonify({"message": "Aeroporto de partida não encontrado.", "status": "error"}), 404
            
            cur.execute("SELECT 1 FROM aeroporto WHERE codigo = %(chegada)s", {"chegada": chegada})
            if cur.fetchone() is None:
                return jsonify({"message": "Aeroporto de chegada não encontrado.", "status": "error"}), 404
            
            voos = cur.execute(
                """
                SELECT v.no_serie, v.hora_partida
                FROM voo v
                WHERE v.partida = %(partida)s
                AND v.chegada = %(chegada)s
                AND v.hora_partida > NOW()
                AND EXISTS (
                    SELECT 1 
                    FROM assento a 
                    WHERE a.no_serie = v.no_serie 
                    AND NOT EXISTS (
                        SELECT 1 
                        FROM bilhete b 
                        WHERE b.voo_id = v.id 
                        AND b.lugar = a.lugar 
                        AND b.no_serie = a.no_serie
                    )
                )
                ORDER BY v.hora_partida
                LIMIT 3;
                """,
                {"partida": partida, "chegada": chegada},
            ).fetchall()
    
    return jsonify(voos), 200

@app.route("/compra/<voo>/", methods=("POST",))
@limiter.limit("1 per second")
def compra(voo):
    nif_cliente = request.args.get("nif_cliente")
    
    try:
        data = request.get_json()
        if not data or 'bilhetes' not in data:
            return jsonify({"message": "Campo 'bilhetes' obrigatório no corpo JSON.", "status": "error"}), 400
        
        bilhetes = data['bilhetes']
    except Exception:
        return jsonify({"message": "Corpo da requisição deve ser JSON válido.", "status": "error"}), 400

    if not nif_cliente:
        return jsonify({"message": "Parâmetro 'nif_cliente' obrigatório.", "status": "error"}), 400
    
    if not nif_cliente.isdigit():
        return jsonify({"message": "Parâmetro 'nif_cliente' deve ser numérico.", "status": "error"}), 400

    if not isinstance(bilhetes, list) or not all(
        isinstance(b, dict) and 'nome' in b and 'classe' in b 
        for b in bilhetes
    ):
        return jsonify({
            "message": "Formato de 'bilhetes' inválido. Esperado: [{'nome': 'João', 'classe': 'true'}, ...]", 
            "status": "error"
        }), 400

    with pool.connection() as conn:
        try:
            conn.execute("BEGIN")
            with conn.cursor() as cur:
                info_voo = cur.execute("""
                    SELECT partida, no_serie 
                    FROM voo 
                    WHERE id = %(voo)s
                """, {"voo": voo}).fetchone()

                if not info_voo:
                    return jsonify({"message": "Voo não encontrado.", "status": "error"}), 404

                partida = info_voo[0]
                no_serie = info_voo[1]

                codigo_reserva = cur.execute("""
                    INSERT INTO venda (nif_cliente, balcao, hora)
                    VALUES (%(nif_cliente)s, %(balcao)s, NOW())
                    RETURNING codigo_reserva
                """, {"nif_cliente": nif_cliente, "balcao": partida}).fetchone()[0]

                bilhetes_criados = []

                for bilhete in bilhetes:
                    nome = bilhete['nome']
                    classe = bilhete['classe']
                    prim_classe = classe.lower() == 'true'
                    preco = 200 if prim_classe else 90

                    bilhete_id = cur.execute("""
                        INSERT INTO bilhete (voo_id, codigo_reserva, nome_passegeiro, preco, prim_classe, lugar, no_serie)
                        VALUES (%(voo)s, %(codigo_reserva)s, %(nome)s, %(preco)s, %(prim_classe)s, NULL, %(no_serie)s)
                        RETURNING id
                    """, {
                        "voo": voo, "codigo_reserva": codigo_reserva, "nome": nome,
                        "preco": preco, "prim_classe": prim_classe, "no_serie": no_serie
                    }).fetchone()[0]

                    bilhetes_criados.append({"id": bilhete_id, "nome": nome, "classe": classe, "lugar": None})

                conn.commit()

                return jsonify({
                    "message": "Compra realizada com sucesso.",
                    "reserva": codigo_reserva,
                    "bilhetes": bilhetes_criados
                }), 201

        except Exception as e:
            conn.rollback()
            return jsonify({
                "message": str(e),
                "status": "error"
            }), 409

@app.route("/checkin/<bilhete>/", methods=("POST",))
@limiter.limit("1 per second")
def checkin(bilhete):
    with pool.connection() as conn:
        with conn.cursor() as cur:
            data_bilhete = cur.execute(
                """
                SELECT b.voo_id, b.prim_classe, v.no_serie
                FROM bilhete b
                JOIN voo v ON b.voo_id = v.id
                WHERE b.id = %(bilhete)s AND b.lugar IS NULL
                """,
                {"bilhete": bilhete}
            ).fetchone()

            if not data_bilhete:
                return jsonify({
                    "message": "Bilhete não encontrado ou já foi feito o check-in.", 
                    "status": "error"
                }), 404

            voo_id, prim_classe, no_serie = data_bilhete

            assento = cur.execute(
                """
                SELECT a.lugar
                FROM assento a
                WHERE a.no_serie = %(no_serie)s
                  AND a.prim_classe = %(prim_classe)s
                  AND NOT EXISTS (
                      SELECT 1 FROM bilhete b2
                      WHERE b2.voo_id = %(voo_id)s AND b2.lugar = a.lugar
                  )
                LIMIT 1
                FOR UPDATE SKIP LOCKED
                """,
                {"no_serie": no_serie, "prim_classe": prim_classe, "voo_id": voo_id}
            ).fetchone()

            cur.execute(
                "UPDATE bilhete SET lugar = %(lugar)s, no_serie = %(no_serie)s WHERE id = %(bilhete)s",
                {"lugar": assento[0], "no_serie": no_serie, "bilhete": bilhete}
            )

    return "", 204


@app.route("/ping", methods=("GET",))
@limiter.exempt
def ping():
    log.debug("ping!")
    return jsonify({"message": "pong!", "status": "success"})


if __name__ == "__main__":
    app.run()