"""Persistence/use-case tests for the Streamlit student experience."""

from __future__ import annotations

import unittest
from datetime import date, timedelta

from sqlalchemy import create_engine, event
from sqlalchemy.pool import StaticPool

from models.portofolio import PrestasiAkademik
from models.target import Beasiswa
from web.auth.manager import AuthManager
from web.db.base import Base, configure_engine
from web.use_cases.student_app import StudentApplicationService


class StudentApplicationServiceTests(unittest.TestCase):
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
            "app-student-a", "password-a1", "Siswa A", "XI-1"
        )["principal"]
        self.student_b = auth.register_student(
            "app-student-b", "password-b1", "Siswa B", "XI-2"
        )["principal"]
        self.service = StudentApplicationService()

    def tearDown(self) -> None:
        configure_engine(None)

    def test_student_features_persist_through_domain_models_and_are_isolated(self):
        self.service.save_grade(self.student_a, 1, "matematika", 88.5)
        self.service.save_academic_target(self.student_a, 90)
        item_id = self.service.add_item(
            self.student_a,
            "Tugas",
            "Latihan aljabar",
            "Matematika",
            date.today() + timedelta(days=5),
            90,
            "Sulit",
        )
        self.service.add_achievement(
            self.student_a,
            PrestasiAkademik(
                "Olimpiade Matematika",
                "Nasional",
                "Juara 1",
                "Kementerian / Lembaga Negara",
                "Individu",
                "Berjenjang",
                tahun=2026,
            ),
        )
        self.service.add_target(
            self.student_a,
            Beasiswa("Beasiswa Sains", date.today() + timedelta(days=60), 85, 1),
        )
        self.service.save_riasec_answers(self.student_a, {0: 4, 1: 5})

        loaded_a = self.service.load_student(self.student_a)
        loaded_b = self.service.load_student(self.student_b)

        self.assertEqual(88.5, loaded_a.nilai.rata_semester(1))
        self.assertEqual(90.0, loaded_a.nilai.target_akhir())
        self.assertEqual("Latihan aljabar", loaded_a.items[0].judul)
        self.assertEqual(item_id, loaded_a.items[0].web_id)
        self.assertEqual(1, loaded_a.portofolio.jumlah())
        self.assertEqual(1, len(loaded_a.targets))
        self.assertGreater(getattr(loaded_a.targets[0], "web_id"), 0)
        self.assertEqual({"0": 4, "1": 5}, loaded_a.riasec_answers)
        self.assertEqual([], loaded_b.items)
        self.assertEqual({}, loaded_b.riasec_answers)
        self.assertEqual(0, loaded_b.portofolio.jumlah())
        self.assertEqual([], loaded_b.targets)

    def test_page_scoped_load_avoids_unneeded_student_data_queries(self):
        self.service.save_grade(self.student_a, 1, "Matematika", 88.5)
        self.service.add_item(
            self.student_a,
            "Tugas",
            "Latihan aljabar",
            "Matematika",
            date.today() + timedelta(days=5),
            60,
            "Sedang",
        )
        statements = []

        def capture_statement(
            connection, cursor, statement, parameters, context, executemany
        ):
            if statement.lstrip().upper().startswith("SELECT"):
                statements.append(statement)

        event.listen(self.engine, "before_cursor_execute", capture_statement)
        try:
            loaded = self.service.load_student(
                self.student_a, sections=frozenset({"grades"})
            )
        finally:
            event.remove(self.engine, "before_cursor_execute", capture_statement)

        self.assertEqual(88.5, loaded.nilai.rata_semester(1))
        self.assertEqual([], loaded.items)
        self.assertEqual(0, loaded.portofolio.jumlah())
        self.assertEqual(3, len(statements))
        self.assertTrue(any("FROM nilai" in statement for statement in statements))
        self.assertFalse(any("FROM items" in statement for statement in statements))
        self.assertFalse(
            any("FROM portofolio" in statement for statement in statements)
        )

    def test_schedule_completion_and_riasec_result_are_saved(self):
        self.service.add_item(
            self.student_a,
            "Sesi Belajar",
            "Belajar Biologi",
            "Biologi",
            date.today() + timedelta(days=20),
            60,
            "Sedang",
        )
        preferences = {"hari": [0, 1, 2, 3, 4, 5, 6], "mulai": "16:00", "selesai": "18:00"}
        schedule = self.service.generate_schedule(self.student_a, preferences)
        self.assertTrue(schedule)

        loaded = self.service.load_student(self.student_a)
        schedule_id = loaded.jadwal[0]["id"]
        self.service.complete_schedule_entry(self.student_a, schedule_id)
        self.assertTrue(self.service.load_student(self.student_a).items[0].selesai)
        self.assertGreater(schedule_id, 0)

        self.service.save_riasec_answers(self.student_a, {index: 3 for index in range(60)})
        result = self.service.finish_riasec(self.student_a)
        saved = self.service.load_student(self.student_a)
        self.assertEqual({code: 50.0 for code in "RIASEC"}, result["skor"])
        self.assertEqual(result["skor"], saved.profil_minat)
        self.assertEqual(1, len(saved.riasec_history))
        self.assertEqual({}, saved.riasec_answers)
        other_student = self.service.load_student(self.student_b)
        self.assertEqual([], other_student.jadwal)
        self.assertEqual([], other_student.riasec_history)


if __name__ == "__main__":
    unittest.main()
