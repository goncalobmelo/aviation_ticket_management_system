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


def is_decimal(s):
    """Returns True if string is a parseable float number."""
    try:
        float(s)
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
    
    with pool.connection() as conn:
        with conn.cursor() as cur:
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

@app.route("/ping", methods=("GET",))
@limiter.exempt
def ping():
    log.debug("ping!")
    return jsonify({"message": "pong!", "status": "success"})


if __name__ == "__main__":
    app.run()
