"""Tests for authenticated, per-student repository isolation."""

from __future__ import annotations

import unittest
from datetime import date

from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool

from web.auth.manager import AuthManager
from web.auth.principal import AuthenticatedPrincipal
from web.db.base import Base, configure_engine, session_scope
from web.db.repository import (
    FavoriteMajorRepository,
    ItemRepository,
    NilaiRepository,
    PortofolioRepository,
    ProfilMinatRepository,
    RiasecAnswerRepository,
    TargetRepository,
)


class RepositoryIsolationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        configure_engine(self.engine)
        Base.metadata.create_all(self.engine)
        auth = AuthManager()
        self.student_a = auth.register_student(
            "siswa-a", "password-a1", "Siswa A", "XI-1"
        )["principal"]
        self.student_b = auth.register_student(
            "siswa-b", "password-b1", "Siswa B", "XI-2"
        )["principal"]

    def tearDown(self) -> None:
        configure_engine(None)

    def test_records_are_scoped_to_the_verified_student(self) -> None:
        with session_scope() as session:
            grades = NilaiRepository()
            grades.add(session, self.student_a, "Matematika", 90.0)
            grades.add(session, self.student_b, "Matematika", 80.0)

            items = ItemRepository()
            item_a = items.add(
                session,
                self.student_a,
                "Tugas",
                "Tugas A",
                "Matematika",
                date(2026, 12, 31),
            )
            items.add(
                session,
                self.student_b,
                "Tugas",
                "Tugas B",
                "Fisika",
                date(2026, 12, 31),
            )

            targets = TargetRepository()
            targets.add(session, self.student_a, "Jurusan", "Teknik Informatika")
            targets.add(session, self.student_b, "Jurusan", "Kedokteran")

            portfolio = PortofolioRepository()
            portfolio.add(
                session,
                self.student_a,
                "Lomba A",
                "Nasional",
                "Juara 1",
                "Kementerian",
                "Individu",
                "Berjenjang",
                2026,
            )
            portfolio.add(
                session,
                self.student_b,
                "Lomba B",
                "Provinsi",
                "Juara 2",
                "PTN",
                "Tim",
                "Non-Berjenjang",
                2026,
            )

            favorites = FavoriteMajorRepository()
            favorites.add(
                session, self.student_a, "Teknik Informatika", "Teknik", 90.0
            )
            favorites.add(
                session, self.student_b, "Kedokteran", "Kesehatan", 85.0
            )

            self.assertEqual(
                [row["nilai"] for row in grades.get_all_by_student(session, self.student_a)],
                [90.0],
            )
            self.assertEqual(
                [row["nilai"] for row in grades.get_all_by_student(session, self.student_b)],
                [80.0],
            )
            self.assertEqual(
                [row["judul"] for row in items.get_all_by_student(session, self.student_a)],
                ["Tugas A"],
            )
            self.assertEqual(
                [row["nama"] for row in targets.get_all_by_student(session, self.student_b)],
                ["Kedokteran"],
            )
            self.assertEqual(
                [row["judul"] for row in portfolio.get_all_by_student(session, self.student_a)],
                ["Lomba A"],
            )
            self.assertTrue(
                favorites.is_favorite(
                    session, self.student_a, "Teknik Informatika"
                )
            )
            self.assertFalse(
                favorites.is_favorite(session, self.student_a, "Kedokteran")
            )
            self.assertFalse(
                items.mark_complete(session, self.student_b, item_a)
            )
            self.assertTrue(items.mark_complete(session, self.student_a, item_a))

    def test_riasec_answer_and_profile_are_isolated(self) -> None:
        answers = RiasecAnswerRepository()
        profiles = ProfilMinatRepository()
        with session_scope() as session:
            answers.save_answers(session, self.student_a, {0: 4, 1: 5})
            answers.save_answers(session, self.student_b, {0: 3, 1: 2})
            profiles.save(
                session,
                self.student_a,
                {"R": 80, "I": 70, "A": 50, "S": 40, "E": 30, "C": 60},
            )
            profiles.save(
                session,
                self.student_b,
                {"R": 30, "I": 40, "A": 80, "S": 70, "E": 60, "C": 50},
            )

            self.assertEqual(
                answers.get_answers_by_student(session, self.student_a),
                {"0": 4, "1": 5},
            )
            self.assertEqual(
                answers.get_answers_by_student(session, self.student_b),
                {"0": 3, "1": 2},
            )
            self.assertEqual(
                answers.get_answer_count_by_student(session, self.student_a), 2
            )
            self.assertEqual(
                profiles.get_latest_by_student(session, self.student_a)["skor"]["R"],
                80,
            )
            self.assertEqual(
                profiles.get_latest_by_student(session, self.student_b)["skor"]["A"],
                80,
            )

    def test_unverified_or_mismatched_identity_cannot_query_student_data(self) -> None:
        forged = AuthenticatedPrincipal(
            user_id=self.student_b.user_id,
            session_token=self.student_a.session_token,
            username=self.student_b.username,
            role=self.student_b.role,
        )
        with session_scope() as session:
            with self.assertRaises(PermissionError):
                NilaiRepository().get_all_by_student(session, forged)
            with self.assertRaises(PermissionError):
                NilaiRepository().get_all_by_student(session, None)

    def test_revoked_session_cannot_access_repository(self) -> None:
        AuthManager().revoke_session(self.student_a.session_token)
        with session_scope() as session:
            with self.assertRaises(PermissionError):
                ItemRepository().get_all_by_student(session, self.student_a)


if __name__ == "__main__":
    unittest.main()
