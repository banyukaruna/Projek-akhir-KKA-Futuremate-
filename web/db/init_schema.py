"""Explicitly create the schema in an empty database during initial setup."""

from __future__ import annotations

import argparse

from sqlalchemy import inspect

from web.db import models
from web.db.base import get_engine


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Create FutureMate tables in a confirmed empty database."
    )
    parser.add_argument(
        "--confirm-empty-database",
        action="store_true",
        required=True,
        help="Confirm that the selected database is empty and intended for setup.",
    )
    parser.parse_args()

    engine = get_engine()
    existing_tables = inspect(engine).get_table_names()
    if existing_tables:
        raise RuntimeError(
            "Database tidak kosong; pembuatan schema dibatalkan. "
            "Jangan gunakan perintah ini untuk migrasi data."
        )

    models.Base.metadata.create_all(engine)
    print("Schema FutureMate berhasil dibuat pada database kosong.")


if __name__ == "__main__":
    main()
