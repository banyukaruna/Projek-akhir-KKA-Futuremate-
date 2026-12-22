"""Password verification and database-backed authentication sessions."""

from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional

import bcrypt
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from web.auth.principal import AuthenticatedPrincipal
from web.db.base import session_scope
from web.db.repository import UserRepository

SESSION_DURATION = timedelta(hours=8)
MIN_PASSWORD_LENGTH = 8
MAX_BCRYPT_PASSWORD_BYTES = 72


class AuthenticationError(Exception):
    """Raised when account registration or session operations fail."""


class AuthManager:
    """Manage student accounts without storing plaintext passwords or tokens."""

    def __init__(self) -> None:
        self._repo = UserRepository()

    @staticmethod
    def hash_password(password: str) -> str:
        """Return a bcrypt hash for a valid password."""
        if not isinstance(password, str) or not password:
            raise ValueError("Password harus berupa string non-kosong.")
        if len(password.encode("utf-8")) > MAX_BCRYPT_PASSWORD_BYTES:
            raise ValueError("Password tidak boleh lebih dari 72 byte UTF-8.")
        return bcrypt.hashpw(
            password.encode("utf-8"), bcrypt.gensalt()
        ).decode("utf-8")

    @staticmethod
    def verify_password(password: str, password_hash: str) -> bool:
        """Check a password against a stored bcrypt hash."""
        if not isinstance(password, str) or not isinstance(password_hash, str):
            return False
        if len(password.encode("utf-8")) > MAX_BCRYPT_PASSWORD_BYTES:
            return False
        try:
            return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
        except (ValueError, TypeError):
            return False

    @classmethod
    def _validate_new_account(cls, username: str, password: str) -> str:
        if not isinstance(username, str) or not username.strip():
            raise ValueError("Username wajib diisi.")
        normalized_username = username.strip().lower()
        if len(normalized_username) > 100:
            raise ValueError("Username maksimal 100 karakter.")
        if not isinstance(password, str) or len(password) < MIN_PASSWORD_LENGTH:
            raise ValueError(
                f"Password minimal {MIN_PASSWORD_LENGTH} karakter."
            )
        if len(password.encode("utf-8")) > MAX_BCRYPT_PASSWORD_BYTES:
            raise ValueError("Password tidak boleh lebih dari 72 byte UTF-8.")
        return normalized_username

    @staticmethod
    def _new_session(session: Session, user_id: int) -> str:
        token = secrets.token_urlsafe(32)
        token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
        expires_at = datetime.now(timezone.utc) + SESSION_DURATION
        UserRepository().create_auth_session(
            session, user_id, token_hash, expires_at
        )
        return token

    @staticmethod
    def _principal(user: dict, token: str) -> AuthenticatedPrincipal:
        return AuthenticatedPrincipal(
            user_id=user["id"],
            session_token=token,
            username=user["username"],
            role=user["role"],
        )

    def register_user(
        self, username: str, password: str, role: str = "siswa"
    ) -> int:
        """Create an account. Public registration is restricted to student role."""
        normalized_username = self._validate_new_account(username, password)
        if role != "siswa":
            raise ValueError("Pendaftaran mandiri hanya tersedia untuk siswa.")

        try:
            with session_scope() as session:
                if self._repo.get_user_by_username(session, normalized_username):
                    raise AuthenticationError("Username sudah terdaftar.")
                return self._repo.create_user(
                    session,
                    normalized_username,
                    self.hash_password(password),
                    role="siswa",
                )
        except IntegrityError as error:
            raise AuthenticationError("Username sudah terdaftar.") from error

    def register_student(
        self, username: str, password: str, nama: str, kelas: str
    ) -> dict:
        """Create account, student profile, and login session atomically."""
        normalized_username = self._validate_new_account(username, password)
        if not isinstance(nama, str) or not nama.strip():
            raise ValueError("Nama lengkap wajib diisi.")
        if not isinstance(kelas, str) or not kelas.strip():
            raise ValueError("Kelas wajib diisi.")

        try:
            with session_scope() as session:
                if self._repo.get_user_by_username(session, normalized_username):
                    raise AuthenticationError("Username sudah terdaftar.")
                user_id = self._repo.create_user(
                    session,
                    normalized_username,
                    self.hash_password(password),
                    role="siswa",
                )
                self._repo.create_student(
                    session, user_id, nama.strip(), kelas.strip()
                )
                token = self._new_session(session, user_id)
                user = {
                    "id": user_id,
                    "username": normalized_username,
                    "role": "siswa",
                }
                return {
                    "user_id": user_id,
                    "username": normalized_username,
                    "role": "siswa",
                    "session_token": token,
                    "principal": self._principal(user, token),
                }
        except IntegrityError as error:
            raise AuthenticationError("Username sudah terdaftar.") from error

    def authenticate(self, username: str, password: str) -> Optional[dict]:
        """Verify credentials and issue an opaque server-validated session."""
        if not isinstance(username, str) or not username.strip():
            return None
        if not isinstance(password, str) or not password:
            return None

        normalized_username = username.strip().lower()
        with session_scope() as session:
            user = self._repo.get_user_by_username(session, normalized_username)
            if user is None or not self.verify_password(
                password, user["password_hash"]
            ):
                return None

            token = self._new_session(session, user["id"])
            return {
                "user_id": user["id"],
                "username": user["username"],
                "role": user["role"],
                "session_token": token,
                "principal": self._principal(user, token),
            }

    def verify_session(self, token: str) -> Optional[AuthenticatedPrincipal]:
        """Resolve a token against its unexpired, unrevoked database record."""
        if not isinstance(token, str) or not token:
            return None
        token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
        with session_scope() as session:
            user = self._repo.get_user_by_session(session, token_hash)
        if user is None:
            return None
        return self._principal(user, token)

    def revoke_session(self, token: str) -> bool:
        """Revoke one server-side session."""
        if not isinstance(token, str) or not token:
            return False
        token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
        with session_scope() as session:
            return self._repo.revoke_auth_session(session, token_hash)

    def get_or_create_student_profile(
        self, principal: AuthenticatedPrincipal, nama: str, kelas: str
    ) -> int:
        """Return the active account's profile, creating it only if absent."""
        with session_scope() as session:
            student = self._repo.get_optional_student_for_principal(
                session, principal
            )
            if student is not None:
                return student["id"]
            return self._repo.create_student_for_principal(
                session, principal, nama, kelas
            )
