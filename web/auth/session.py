"""Streamlit adapter for opaque, database-verified authentication tokens."""

from __future__ import annotations

from typing import Optional

import streamlit as st

from web.auth.manager import AuthManager
from web.auth.principal import AuthenticatedPrincipal


class SessionManager:
    """Keep only an opaque token in Streamlit; verify it against the database."""

    KEY_SESSION_TOKEN = "session_token"

    @classmethod
    def get_principal(cls) -> Optional[AuthenticatedPrincipal]:
        token = st.session_state.get(cls.KEY_SESSION_TOKEN)
        if not token:
            return None

        principal = AuthManager().verify_session(token)
        if principal is None:
            st.session_state.pop(cls.KEY_SESSION_TOKEN, None)
        return principal

    @classmethod
    def is_authenticated(cls) -> bool:
        return cls.get_principal() is not None

    @classmethod
    def get_user_id(cls) -> Optional[int]:
        principal = cls.get_principal()
        return principal.user_id if principal is not None else None

    @classmethod
    def get_username(cls) -> Optional[str]:
        principal = cls.get_principal()
        return principal.username if principal is not None else None

    @classmethod
    def get_role(cls) -> Optional[str]:
        principal = cls.get_principal()
        return principal.role if principal is not None else None

    @classmethod
    def set_session(cls, session_token: str) -> None:
        """Store only the token produced by successful database authentication."""
        if not isinstance(session_token, str) or not session_token:
            raise ValueError("Token sesi tidak valid.")
        st.session_state[cls.KEY_SESSION_TOKEN] = session_token

    @classmethod
    def clear_session(cls) -> None:
        """Revoke the server-side token before removing it from Streamlit."""
        token = st.session_state.get(cls.KEY_SESSION_TOKEN)
        if token:
            AuthManager().revoke_session(token)
        st.session_state.pop(cls.KEY_SESSION_TOKEN, None)
