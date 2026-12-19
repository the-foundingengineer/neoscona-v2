"""Create or upgrade the private editorial database using environment config."""
import os
import sys
from contextlib import closing

import psycopg2
from psycopg2 import sql
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT, parse_dsn


def connection_config():
    database_url = os.environ.get("DATABASE_URL")
    if database_url:
        config = parse_dsn(database_url)
        config["dbname"] = "postgres"
        return config, os.environ.get("DB_NAME", "neoscona_db")
    password = os.environ.get("DB_PASS")
    user = os.environ.get("DB_USER")
    if not password or not user:
        raise RuntimeError("DATABASE_URL or DB_USER and DB_PASS are required.")
    return ({"user": user, "password": password,
             "host": os.environ.get("DB_HOST", "localhost"),
             "port": os.environ.get("DB_PORT", "5432"),
             "dbname": "postgres"}, os.environ.get("DB_NAME", "neoscona_db"))


def init_db():
    try:
        config, database = connection_config()
        with closing(psycopg2.connect(**config)) as connection:
            connection.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
            with connection:
                with connection.cursor() as cursor:
                    cursor.execute("SELECT 1 FROM pg_catalog.pg_database WHERE datname = %s", (database,))
                    if cursor.fetchone() is None:
                        cursor.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(database)))

        config["dbname"] = database
        with closing(psycopg2.connect(**config)) as connection:
            with connection:
                with connection.cursor() as cursor:
                    cursor.execute("""
                        CREATE TABLE IF NOT EXISTS posts (
                            id SERIAL PRIMARY KEY,
                            title VARCHAR(255) NOT NULL,
                            category VARCHAR(100) NOT NULL,
                            content TEXT,
                            image_url VARCHAR(500),
                            created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                            publication_status TEXT NOT NULL DEFAULT 'draft',
                            published_at TIMESTAMPTZ
                        )
                    """)
                    cursor.execute("ALTER TABLE posts ADD COLUMN IF NOT EXISTS publication_status TEXT NOT NULL DEFAULT 'draft'")
                    cursor.execute("ALTER TABLE posts ADD COLUMN IF NOT EXISTS published_at TIMESTAMPTZ")
                    cursor.execute("ALTER TABLE posts ALTER COLUMN publication_status SET DEFAULT 'draft'")
        print("Editorial database initialized. New posts default to draft.")
        return 0
    except Exception:
        # Driver exceptions can include full connection URLs and credentials.
        print("Database initialization failed; check configuration and database access.")
        return 1


if __name__ == "__main__":
    sys.exit(init_db())
