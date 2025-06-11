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


def is_integer(s):
    """Returns True if string is a parseable int number."""
    try:
        int(s)
        return True
    except ValueError:
        return False

@app.route("/", methods=("GET",))
@limiter.limit("1 per second")
def airports_index():
    """Show all the airports, most recent first."""

    with pool.connection() as conn:
        with conn.cursor() as cur:
            airports = cur.execute(
                """
                SELECT nome, cidade
                FROM aeroporto
                ORDER BY cidade DESC;
                """,
                {},
            ).fetchall()
            log.debug(f"Found {cur.rowcount} rows.")

    return jsonify(airports), 200

@app.route("/voos/<partida>", methods=("GET",))
@limiter.limit("1 per second")
def departures(partida):
    """Show all the flights departing from a given airport in the next 12 hours."""
    
    with pool.connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT 1 FROM aeroporto WHERE codigo = %(partida)s", {"partida": partida})
            if cur.fetchone() is None:
                return jsonify({"message": "Airport not found.", "status": "error"}), 404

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
            log.debug(f"Found {cur.rowcount} rows.")
    
    return jsonify(voos), 200

@app.route("/voos/<partida>/<chegada>", methods=("GET",))
@limiter.limit("1 per second")
def flights(partida, chegada):
    """Show the next 3 flights between two airports."""
    if partida == chegada:
        return jsonify({"message": "Departure and arrival airports must be different.", "status": "error"}), 400

    with pool.connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT 1 FROM aeroporto WHERE codigo = %(partida)s", {"partida": partida})
            if cur.fetchone() is None:
                return jsonify({"message": "Departure airport not found.", "status": "error"}), 404
            
            cur.execute("SELECT 1 FROM aeroporto WHERE codigo = %(chegada)s", {"chegada": chegada})
            if cur.fetchone() is None:
                return jsonify({"message": "Arrival airport not found.", "status": "error"}), 404
            
            voos = cur.execute(
                """
                SELECT no_serie, hora_partida
                FROM voo
                WHERE partida = %(partida)s
                AND chegada = %(chegada)s
                AND hora_partida > NOW()
                ORDER BY hora_partida
                LIMIT 3;
                """,
                {"partida": partida, "chegada": chegada},
            ).fetchall()
            log.debug(f"Found {cur.rowcount} rows.")
    
    return jsonify(voos), 200

@app.route("/checkin/<bilhete>/", methods=("POST",))
@limiter.limit("1 per second")
def checkin(bilhete):
    if not is_integer(bilhete):
        return jsonify({"message": "Invalid bilhete number.", "status": "error"}), 400

    with pool.connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                WITH ticket_info AS (
                    SELECT voo_id, prim_classe
                    FROM bilhete
                    WHERE id = %(bilhete)s
                ),
                available_seat AS (
                    SELECT lugar
                    FROM assento
                    JOIN ticket_info ti ON s.plane_id = (SELECT plane_id FROM flights WHERE flight_id = ti.flight_id)
                    WHERE s.class = (SELECT class FROM ticket_info)
                      AND s.is_occupied = FALSE
                    LIMIT 1
                    FOR UPDATE SKIP LOCKED
                ),
                update_ticket AS (
                    UPDATE tickets t
                    SET checked_in = TRUE,
                        seat = (SELECT seat_number FROM available_seat)
                    WHERE t.bilhete = %(bilhete)s
                      AND NOT t.checked_in
                    RETURNING t.bilhete, t.seat
                )
                UPDATE seats s
                SET is_occupied = TRUE
                FROM update_ticket ut
                WHERE s.seat_number = ut.seat;
                """,
                {"bilhete": bilhete},
            )

            if cur.rowcount == 0:
                return jsonify({"message": "Bilhete not found, already checked in, or no seat available.", "status": "error"}), 404

            conn.commit()

    return "", 204

@app.route("/ping", methods=("GET",))
@limiter.exempt
def ping():
    log.debug("ping!")
    return jsonify({"message": "pong!", "status": "success"})


if __name__ == "__main__":
    app.run()
