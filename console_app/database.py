import os

import psycopg


def connect():
    return psycopg.connect(
        host="127.0.0.1",
        port=5432,
        dbname="bookstore",
        user="postgres",
        password=os.environ["BOOKSTORE_DB_PASSWORD"],
        connect_timeout=5,
    )