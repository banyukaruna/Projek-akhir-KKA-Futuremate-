"""Round-trip serialization tests for existing domain models."""

from __future__ import annotations

import unittest
from datetime import date

from models.item import Item, Tugas
from models.portofolio import PrestasiAkademik
from web.utils.serialization import dict_to_db_row, model_to_dict


class SerializationTests(unittest.TestCase):
    def test_item_domain_model_round_trip_preserves_dates_and_fields(self) -> None:
        original = Tugas(
            "Latihan aljabar",
            "Matematika",
            date(2026, 12, 31),
            kesulitan="Sulit",
            durasi_menit=90,
        )
        data = model_to_dict(original)
        restored = Item.dari_dict(data)

        self.assertEqual(data["deadline"], "2026-12-31")
        self.assertEqual(restored.to_dict(), data)

    def test_portfolio_serialization_preserves_business_model_data(self) -> None:
        original = PrestasiAkademik(
            "Olimpiade Matematika",
            "Nasional",
            "Juara 1",
            penyelenggara="Kementerian / Lembaga Negara",
            jenis_kepesertaan="Tim",
            jenjang_lomba="Berjenjang",
            tahun=2026,
        )

        data = model_to_dict(original)
        restored = PrestasiAkademik.dari_dict(data)

        self.assertEqual(restored, original)
        self.assertEqual(restored.poin, original.poin)

    def test_database_mapping_keeps_native_date_values(self) -> None:
        deadline = date(2026, 12, 31)
        data = dict_to_db_row({"deadline": deadline, "judul": "Tugas"})

        self.assertIs(data["deadline"], deadline)
        self.assertEqual(data["judul"], "Tugas")


if __name__ == "__main__":
    unittest.main()
