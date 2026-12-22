"""Tests for fail-closed database configuration."""

from __future__ import annotations

import unittest
from unittest.mock import patch

from web.db.base import configure_engine, get_engine


class DatabaseConfigurationTests(unittest.TestCase):
    def tearDown(self) -> None:
        configure_engine(None)

    def test_missing_database_url_does_not_fall_back_to_local_sqlite(self) -> None:
        configure_engine(None)
        with patch("web.db.base.get_database_url", return_value=None):
            with self.assertRaisesRegex(RuntimeError, "DATABASE_URL"):
                get_engine()

    def test_production_mode_rejects_sqlite(self) -> None:
        configure_engine(None)
        with patch(
            "web.db.base.get_database_url", return_value="sqlite:///local.db"
        ):
            with patch("web.db.base.get_database_kind", return_value="sqlite"):
                with patch("web.db.base.is_production", return_value=True):
                    with self.assertRaisesRegex(RuntimeError, "PostgreSQL"):
                        get_engine()


if __name__ == "__main__":
    unittest.main()
