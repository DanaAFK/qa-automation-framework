"""Run pytest against a local PostgreSQL started by pgserver.

This is a local fallback for developers who do not have Docker installed.
CI uses the official postgres service container instead.
"""

import os
import subprocess
import sys

import pgserver

DATA_DIR = os.path.expanduser("~/.cache/qa-pgserver")
DATABASE = "qa_test"

server = pgserver.get_server(DATA_DIR)
server.psql(
    "SELECT pg_terminate_backend(pid) FROM pg_stat_activity "
    f"WHERE datname = '{DATABASE}' AND pid <> pg_backend_pid();"
)
server.psql(f"DROP DATABASE IF EXISTS {DATABASE};")
server.psql(f"CREATE DATABASE {DATABASE};")

uri = server.get_uri().replace("/postgres?", f"/{DATABASE}?")
if uri.startswith("postgresql://"):
    uri = "postgresql+psycopg://" + uri.removeprefix("postgresql://")

environment = os.environ.copy()
environment["TEST_DATABASE_URL"] = uri
environment["DATABASE_URL"] = uri

subprocess.run(
    [sys.executable, "-m", "alembic", "upgrade", "head"],
    env=environment,
    check=True,
)

raise SystemExit(subprocess.call([sys.executable, "-m", "pytest", *sys.argv[1:]], env=environment))
