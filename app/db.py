import psycopg
from psycopg.rows import dict_row


def get_connection():
    return psycopg.connect(
        connect_timeout=5,
        row_factory=dict_row,
    )
