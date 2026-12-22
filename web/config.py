"""Configuration for the Streamlit application."""

from __future__ import annotations

import os
from typing import Optional

try:
    import streamlit as st
    from streamlit.errors import StreamlitSecretNotFoundError
except ImportError:  # Streamlit is optional for unit tests of the domain layer.
    st = None

    class StreamlitSecretNotFoundError(Exception):
        """Fallback when Streamlit is not installed."""


def get_database_url() -> Optional[str]:
    """Read the database URL from the environment or Streamlit secrets."""
    url = os.environ.get("DATABASE_URL")
    if url:
        return url

    if st is not None:
        try:
            return st.secrets["database"]["url"]
        except (KeyError, StreamlitSecretNotFoundError):
            return None

    return None


def is_production() -> bool:
    """Return whether production-only database safeguards should be enabled."""
    if os.environ.get("FUTUREMATE_ENV", "").lower() == "production":
        return True
    if st is not None:
        try:
            return st.secrets["app"]["environment"].lower() == "production"
        except (KeyError, StreamlitSecretNotFoundError):
            return False
    return False


def get_database_kind() -> str:
    """Return the configured backend name, or SQLite for local development."""
    url = get_database_url()
    if not url:
        return "sqlite"
    if url.startswith(("postgresql://", "postgresql+psycopg2://")):
        return "postgresql"
    if url.startswith("sqlite://"):
        return "sqlite"
    raise ValueError("DATABASE_URL harus menggunakan PostgreSQL atau SQLite.")
