"""Identity passed to data repositories after database session verification."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class AuthenticatedPrincipal:
    """Opaque login credential paired with its account identifier."""

    user_id: int
    session_token: str
    username: str
    role: str
