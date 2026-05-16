#!/usr/bin/env python3
from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR))

from risk360_app.config import ROOT
from risk360_app.database import get_connection
from risk360_app.db.seed import seed


SCHEMA = ROOT / "risk360_app" / "db" / "schema.sql"


def main():
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(SCHEMA.read_text())
        seed(connection)
        connection.commit()
    print("Seeded PostgreSQL database for Risk360.")


if __name__ == "__main__":
    main()
