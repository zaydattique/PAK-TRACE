from contextlib import contextmanager
import psycopg
from psycopg.rows import dict_row
from .config import settings

CITIES = ("lahore", "karachi", "islamabad")

@contextmanager
def connection(city: str):
    if city not in CITIES:
        raise ValueError("Unknown city node")
    with psycopg.connect(settings.databases[city], row_factory=dict_row, connect_timeout=4) as conn:
        yield conn

def query(city: str, sql: str, params=()):
    with connection(city) as conn:
        return conn.execute(sql, params).fetchall()

def execute(city: str, sql: str, params=()):
    with connection(city) as conn:
        cur = conn.execute(sql, params)
        return cur.fetchone() if cur.description else None


def prepared_transaction_command(city: str, command: str, gid: str) -> None:
    """Execute a PostgreSQL prepared-transaction utility command safely.

    PREPARE/COMMIT/ROLLBACK PREPARED cannot use bind parameters and must run
    outside a transaction block. The command is selected from a fixed allowlist
    and the GID is rendered as a safely quoted SQL literal.
    """
    from psycopg import sql

    if command not in {"PREPARE TRANSACTION", "COMMIT PREPARED", "ROLLBACK PREPARED"}:
        raise ValueError("Unsupported prepared-transaction command")
    if city not in CITIES or not gid or len(gid) > 200:
        raise ValueError("Invalid city or transaction identifier")
    with psycopg.connect(
        settings.databases[city],
        autocommit=True,
        connect_timeout=4,
    ) as conn:
        conn.execute(
            sql.SQL("{} {}").format(sql.SQL(command), sql.Literal(gid))
        )
