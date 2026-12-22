import unittest
from datetime import date, timedelta

from models.item import Tugas
from models.pengguna import Murid
from services.progres_belajar import ringkasan_aktivitas, sinkronkan_status_selesai


class ProgresBelajarTests(unittest.TestCase):
    def test_completion_is_synchronized_in_both_directions(self):
        task = Tugas("Tugas", "Matematika", date.today() + timedelta(days=2))
        sessions = [
            {"judul": "Tugas", "mapel": "Matematika", "jenis": "Tugas", "selesai": True},
            {"judul": "Tugas", "mapel": "Matematika", "jenis": "Tugas", "selesai": False},
        ]

        sinkronkan_status_selesai([task], sessions)
        self.assertFalse(task.selesai)

        sessions[1]["selesai"] = True
        sinkronkan_status_selesai([task], sessions)
        self.assertTrue(task.selesai)

        other_task = Tugas("Lain", "Fisika", date.today() + timedelta(days=3))
        other_task.tandai_selesai()
        other_sessions = [
            {"judul": "Lain", "mapel": "Fisika", "jenis": "Tugas", "selesai": False}
        ]
        sinkronkan_status_selesai([other_task], other_sessions)
        self.assertTrue(other_sessions[0]["selesai"])

    def test_dashboard_activity_counts_and_agenda_order_are_preserved(self):
        student = Murid("Siswa", "XI-1")
        later = Tugas("Zeta", "Fisika", date.today() + timedelta(days=2))
        earlier_z = Tugas("zeta", "Matematika", date.today() + timedelta(days=1))
        completed = Tugas("Selesai", "Kimia", date.today())
        completed.tandai_selesai()
        student.items = [later, earlier_z, completed]

        total, done, agenda = ringkasan_aktivitas(student)

        self.assertEqual((3, 1), (total, done))
        self.assertEqual(
            ["zeta", "Zeta"], [entry[1] for entry in agenda]
        )


if __name__ == "__main__":
    unittest.main()
