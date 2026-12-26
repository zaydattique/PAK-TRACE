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
