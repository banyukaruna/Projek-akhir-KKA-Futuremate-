"""Focused tests for database-backed Streamlit authentication."""

from __future__ import annotations

import hashlib
import unittest
from datetime import datetime, timedelta, timezone

from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from web.auth.manager import AuthManager, AuthenticationError
from web.db.base import Base, configure_engine, session_scope
from web.db.models import AuthSession, User
from web.db.repository import UserRepository


class AuthManagerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        configure_engine(self.engine)
        Base.metadata.create_all(self.engine)
        self.auth = AuthManager()

    def tearDown(self) -> None:
        configure_engine(None)

    def test_password_is_bcrypt_hashed_and_verifiable(self) -> None:
        hashed = self.auth.hash_password("rahasia123")
        self.assertNotEqual(hashed, "rahasia123")
        self.assertTrue(hashed.startswith("$2"))
        self.assertTrue(self.auth.verify_password("rahasia123", hashed))
        self.assertFalse(self.auth.verify_password("salah12345", hashed))
        self.assertFalse(self.auth.verify_password("rahasia123", "not-a-hash"))

    def test_password_bounds_match_bcrypt_limits(self) -> None:
        with self.assertRaises(ValueError):
            self.auth.hash_password("")
        with self.assertRaises(ValueError):
            self.auth.register_user("siswa", "short")
        with self.assertRaises(ValueError):
            self.auth.hash_password("é" * 37)

    def test_account_repository_rejects_plaintext_password(self) -> None:
        with self.assertRaises(ValueError):
            with session_scope() as session:
                UserRepository().create_user(
                    session, "siswa", "plaintext-password", "siswa"
                )

    def test_register_and_authenticate_store_no_plaintext_password_or_token(self) -> None:
        self.auth.register_user("Siswa1", "rahasia123")
        result = self.auth.authenticate("siswa1", "rahasia123")

        self.assertIsNotNone(result)
        assert result is not None
        self.assertNotEqual(result["session_token"], "rahasia123")
        self.assertIsNotNone(self.auth.verify_session(result["session_token"]))

        with Session(self.engine) as session:
            user = session.query(User).filter_by(username="siswa1").one()
            stored_session = session.query(AuthSession).one()
            self.assertNotEqual(user.password_hash, "rahasia123")
            self.assertNotEqual(
                stored_session.token_hash, result["session_token"]
            )
            self.assertEqual(
                stored_session.token_hash,
                hashlib.sha256(
                    result["session_token"].encode("utf-8")
                ).hexdigest(),
            )

    def test_invalid_credentials_do_not_issue_a_session(self) -> None:
        self.auth.register_user("siswa", "rahasia123")
        self.assertIsNone(self.auth.authenticate("missing", "rahasia123"))
        self.assertIsNone(self.auth.authenticate("siswa", "wrongpass"))

    def test_duplicate_account_and_privileged_self_registration_are_rejected(self) -> None:
        self.auth.register_user("siswa", "rahasia123")
        with self.assertRaises(AuthenticationError):
            self.auth.register_user("SISWA", "anotherpass")
        with self.assertRaises(ValueError):
            self.auth.register_user("admin", "rahasia123", role="admin")

    def test_student_registration_is_atomic_and_session_can_be_revoked(self) -> None:
        result = self.auth.register_student(
            "siswa", "rahasia123", "Nama Siswa", "XI-1"
        )
        principal = self.auth.verify_session(result["session_token"])
        self.assertIsNotNone(principal)
        assert principal is not None
        student_id = self.auth.get_or_create_student_profile(
            principal, "Nama Baru", "XI-2"
        )
        self.assertGreater(student_id, 0)

        self.assertTrue(self.auth.revoke_session(result["session_token"]))
        self.assertIsNone(self.auth.verify_session(result["session_token"]))

    def test_expired_session_is_rejected(self) -> None:
        self.auth.register_student("siswa", "rahasia123", "Nama", "XI-1")
        result = self.auth.authenticate("siswa", "rahasia123")
        assert result is not None
        token_hash = hashlib.sha256(
            result["session_token"].encode("utf-8")
        ).hexdigest()

        with session_scope() as session:
            auth_session = (
                session.query(AuthSession)
                .filter_by(token_hash=token_hash)
                .one()
            )
            auth_session.expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)

        self.assertIsNone(self.auth.verify_session(result["session_token"]))


if __name__ == "__main__":
    unittest.main()
