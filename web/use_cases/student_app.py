"""Authenticated use cases for the Streamlit student experience."""

from __future__ import annotations

import json
from datetime import date
from functools import lru_cache
from pathlib import Path
from typing import Optional

from models.item import Item, PersiapanUjian, SesiBelajar, Tugas
from models.nilai import NilaiAkademik
from models.portofolio import PortofolioAkademik, PrestasiAkademik
from models.pengguna import Murid
from models.target import Beasiswa, Jurusan, Lomba, Target
from services.minat_bakat import buat_riwayat
from services.penjadwalan import Penjadwalan
from services.progres_belajar import sinkronkan_status_selesai
from web.auth.principal import AuthenticatedPrincipal
from web.db.base import session_scope
from web.db.repository import (
    FavoriteMajorRepository,
    ItemRepository,
    NilaiRepository,
    PortofolioRepository,
    ProfilMinatRepository,
    RiasecAnswerRepository,
    RiasecHistoryRepository,
    ScheduleRepository,
    TargetRepository,
    UserRepository,
)

ALL_STUDENT_DATA_SECTIONS = frozenset(
    {"grades", "items", "targets", "portfolio", "riasec", "schedule"}
)
PAGE_DATA_SECTIONS = {
    "dashboard": frozenset({"grades", "items", "portfolio", "schedule"}),
    "tugas_jadwal": frozenset({"items", "schedule"}),
    "nilai": frozenset({"grades"}),
    "minat_bakat": frozenset({"riasec"}),
    "portofolio": frozenset({"portfolio"}),
}


class StudentApplicationService:
    """Translate authenticated requests into domain operations and repositories."""

    def __init__(self) -> None:
        self.users = UserRepository()
        self.grades = NilaiRepository()
        self.items = ItemRepository()
        self.targets = TargetRepository()
        self.portfolio = PortofolioRepository()
        self.profiles = ProfilMinatRepository()
        self.answers = RiasecAnswerRepository()
        self.history = RiasecHistoryRepository()
        self.favorites = FavoriteMajorRepository()
        self.schedule = ScheduleRepository()

    @staticmethod
    @lru_cache(maxsize=1)
    def load_catalog() -> list[dict]:
        path = Path(__file__).resolve().parents[2] / "data" / "jurusan_minat.json"
        with path.open(encoding="utf-8") as file:
            data = json.load(file)
        if not isinstance(data, list):
            raise ValueError("Katalog program studi harus berupa daftar.")
        return data

    @staticmethod
    @lru_cache(maxsize=1)
    def load_target_catalog() -> list[dict]:
        path = Path(__file__).resolve().parents[2] / "data" / "jurusan.json"
        with path.open(encoding="utf-8") as file:
            data = json.load(file)
        if not isinstance(data, list):
            raise ValueError("Katalog target program studi harus berupa daftar.")
        return data

    def load_student(
        self,
        principal: AuthenticatedPrincipal,
        sections: Optional[frozenset[str]] = None,
    ) -> Murid:
        selected_sections = (
            ALL_STUDENT_DATA_SECTIONS if sections is None else frozenset(sections)
        )
        unknown_sections = selected_sections - ALL_STUDENT_DATA_SECTIONS
        if unknown_sections:
            raise ValueError(
                "Kategori data siswa tidak dikenal: "
                + ", ".join(sorted(unknown_sections))
            )

        with session_scope() as session:
            profile = self.users.get_student_for_principal(session, principal)
            murid = Murid(profile["nama"], profile["kelas"])
            if "grades" in selected_sections:
                for row in self.grades.get_all_by_student(session, principal):
                    if row["semester"] is None:
                        murid.nilai.tambah(row["mapel"], row["nilai"])
                    else:
                        murid.nilai.tambah_nilai_rapor(
                            row["semester"], row["mapel"], row["nilai"]
                        )
                if profile.get("target_akhir") is not None:
                    murid.nilai.set_target_akhir(profile["target_akhir"])

            if "items" in selected_sections:
                for row in self.items.get_all_by_student(session, principal):
                    jenis = (
                        "Persiapan Ujian"
                        if row["jenis"] == "Ujian"
                        else row["jenis"]
                    )
                    item_data = {
                        "tipe": jenis,
                        "judul": row["judul"],
                        "mapel": row["mapel"],
                        "deadline": row["deadline"],
                        "durasi_menit": row["durasi_menit"],
                        "tanggal_selesai": row["tanggal_selesai"],
                    }
                    if jenis == "Tugas":
                        item_data["kesulitan"] = row["kesulitan"]
                    item = Item.dari_dict(item_data)
                    item.web_id = row["id"]
                    murid.tambah_item(item)

            if "targets" in selected_sections:
                for row in self.targets.get_all_by_student(session, principal):
                    raw_details = row.get("details_json")
                    if raw_details:
                        target = Target.dari_dict(json.loads(raw_details))
                    elif row["jenis"] == "Jurusan":
                        name, separator, campus = row["nama"].rpartition(" - ")
                        target = Jurusan(
                            name if separator else row["nama"],
                            campus if separator else "",
                            row.get("rata_min") or 0,
                            {},
                            [],
                        )
                    elif row["jenis"] == "Beasiswa":
                        target = Beasiswa(
                            row["nama"],
                            date.fromisoformat(row["deadline"])
                            if row.get("deadline")
                            else None,
                            row.get("rata_min") or 0,
                            row.get("min_prestasi") or 0,
                        )
                    elif row["jenis"] == "Lomba":
                        target = Lomba(
                            row["nama"],
                            date.fromisoformat(row["deadline"])
                            if row.get("deadline")
                            else None,
                            row.get("mapel") or "Mata pelajaran",
                            row.get("nilai_min") or 0,
                        )
                    else:
                        raise ValueError(
                            f"Jenis target tersimpan tidak dikenal: {row['jenis']}"
                        )
                    target.web_id = row["id"]
                    murid.tambah_target(target)

            if "portfolio" in selected_sections:
                portfolio_rows = self.portfolio.get_all_by_student(
                    session, principal
                )
                murid.portofolio = PortofolioAkademik.dari_dict(
                    [
                        {
                            "judul": row["judul"],
                            "tingkat": row["tingkat"],
                            "juara": row["juara"],
                            "penyelenggara": row["penyelenggara"],
                            "jenis_kepesertaan": row["jenis_kepesertaan"],
                            "jenjang_lomba": row["jenjang_lomba"],
                            "tahun": row["tahun"],
                            "catatan": row["catatan"],
                            "data_lama": row["data_lama"],
                        }
                        for row in portfolio_rows
                    ]
                )
                for record, row in zip(murid.portofolio.daftar(), portfolio_rows):
                    record.web_id = row["id"]

            if "riasec" in selected_sections:
                murid.riasec_answers = self.answers.get_answers_by_student(
                    session, principal
                )
                murid.riasec_history = self.history.get_all_by_student(
                    session, principal
                )
                if murid.riasec_history:
                    murid.profil_minat = murid.riasec_history[-1]["skor"]
                else:
                    latest_profile = self.profiles.get_latest_by_student(
                        session, principal
                    )
                    murid.profil_minat = (
                        latest_profile["skor"] if latest_profile is not None else {}
                    )
                murid.favorite_majors = [
                    {
                        "nama": row["nama_jurusan"],
                        "bidang": row["bidang"],
                        "kecocokan": row["kecocokan"],
                        "tanggal": row["tanggal"],
                    }
                    for row in self.favorites.get_all_by_student(session, principal)
                ]

            if "schedule" in selected_sections:
                schedule_rows = self.schedule.get_all_by_student(
                    session, principal
                )
                murid.jadwal = [
                    {
                        "id": row["id"],
                        "judul": row["judul"],
                        "mapel": row["mapel"],
                        "jenis": row["jenis"],
                        "tanggal": row["tanggal"],
                        "mulai": row["mulai"],
                        "durasi": row["durasi"],
                        "manual": row["manual"],
                        "selesai": row["selesai"],
                    }
                    for row in schedule_rows
                ]
            try:
                murid.preferensi_jadwal = json.loads(
                    profile["preferensi_jadwal_json"]
                )
            except (KeyError, TypeError, json.JSONDecodeError):
                murid.preferensi_jadwal = {
                    "hari": [0, 1, 2, 3, 4],
                    "mulai": "16:00",
                    "selesai": "18:00",
                }

            if {"items", "schedule"} <= selected_sections:
                sinkronkan_status_selesai(murid.items, murid.jadwal)
            return murid

    def save_grade(
        self,
        principal: AuthenticatedPrincipal,
        semester: int,
        mapel: str,
        nilai: float,
        old_mapel: Optional[str] = None,
    ) -> None:
        model = NilaiAkademik()
        model.tambah_nilai_rapor(semester, mapel, nilai)
        normalized = mapel.strip().title()
        with session_scope() as session:
            if old_mapel and old_mapel != normalized:
                duplicate = any(
                    row["semester"] == semester and row["mapel"] == normalized
                    for row in self.grades.get_all_by_student(session, principal)
                )
                if duplicate:
                    raise ValueError(
                        f"Nilai untuk {normalized} sudah ada pada Semester {semester}."
                    )
            self.grades.save_rapor(
                session, principal, semester, normalized, float(nilai), old_mapel
            )

    def delete_grade(
        self, principal: AuthenticatedPrincipal, semester: int, mapel: str
    ) -> bool:
        with session_scope() as session:
            deleted = self.grades.delete_rapor(
                session, principal, semester, mapel
            )
            if not deleted:
                raise LookupError("Nilai rapor tidak ditemukan.")
            return deleted

    def save_academic_target(
        self, principal: AuthenticatedPrincipal, target: float
    ) -> None:
        model = NilaiAkademik()
        model.set_target_akhir(target)
        with session_scope() as session:
            self.users.save_academic_target(session, principal, float(target))

    def add_item(
        self,
        principal: AuthenticatedPrincipal,
        jenis: str,
        judul: str,
        mapel: str,
        deadline: date,
        durasi_menit: int,
        kesulitan: str,
    ) -> int:
        if jenis == "Tugas":
            model = Tugas(judul, mapel, deadline, kesulitan, durasi_menit)
        elif jenis in ("Ujian", "Persiapan Ujian"):
            model = PersiapanUjian(judul, mapel, deadline, durasi_menit)
        elif jenis == "Sesi Belajar":
            model = SesiBelajar(judul, mapel, deadline, durasi_menit)
        else:
            raise ValueError("Jenis kegiatan tidak dikenal.")
        with session_scope() as session:
            return self.items.add(
                session,
                principal,
                model.jenis(),
                model.judul,
                model.mapel,
                model.deadline,
                model.durasi_menit,
                getattr(model, "kesulitan", "Sedang"),
            )

    def complete_item(
        self, principal: AuthenticatedPrincipal, item_id: int
    ) -> None:
        with session_scope() as session:
            if not self.items.mark_complete(session, principal, item_id):
                raise LookupError("Kegiatan tidak ditemukan.")

    def delete_item(self, principal: AuthenticatedPrincipal, item_id: int) -> None:
        with session_scope() as session:
            if not self.items.delete(session, principal, item_id):
                raise LookupError("Kegiatan tidak ditemukan.")

    def save_schedule_preferences(
        self,
        principal: AuthenticatedPrincipal,
        preferences: dict,
    ) -> None:
        with session_scope() as session:
            self.users.save_schedule_preferences(session, principal, preferences)

    def generate_schedule(
        self,
        principal: AuthenticatedPrincipal,
        preferences: dict,
    ) -> list[dict]:
        murid = self.load_student(
            principal, sections=frozenset({"items", "schedule"})
        )
        schedule = Penjadwalan.buat_jadwal(
            murid.item_aktif(),
            preferences["hari"],
            preferences["mulai"],
            preferences["selesai"],
        )
        previous = {
            (
                entry["judul"],
                entry["mapel"],
                entry["jenis"],
                entry["tanggal"],
                entry["mulai"],
                entry["durasi"],
            ): entry.get("selesai", False)
            for entry in murid.jadwal
        }
        for entry in schedule:
            key = (
                entry["judul"],
                entry["mapel"],
                entry["jenis"],
                entry["tanggal"],
                entry["mulai"],
                entry["durasi"],
            )
            entry["selesai"] = previous.get(key, False)
        with session_scope() as session:
            self.users.save_schedule_preferences(
                session, principal, preferences
            )
            self.schedule.replace_all(session, principal, schedule)
        return schedule

    def complete_schedule_entry(
        self, principal: AuthenticatedPrincipal, entry_id: int
    ) -> None:
        with session_scope() as session:
            if not self.schedule.mark_complete(session, principal, entry_id):
                raise LookupError("Sesi jadwal tidak ditemukan.")

    def add_target(
        self, principal: AuthenticatedPrincipal, target: Target
    ) -> int:
        data = target.to_dict()
        deadline = (
            date.fromisoformat(data["deadline"]) if data.get("deadline") else None
        )
        with session_scope() as session:
            return self.targets.add(
                session,
                principal,
                target.jenis(),
                data["nama"],
                deadline=deadline,
                rata_min=data.get("rata_min"),
                min_prestasi=data.get("min_prestasi"),
                mapel=data.get("mapel"),
                nilai_min=data.get("nilai_min"),
                details_json=json.dumps(
                    data, ensure_ascii=False, separators=(",", ":")
                ),
            )

    def delete_target(
        self, principal: AuthenticatedPrincipal, target_id: int
    ) -> None:
        with session_scope() as session:
            if not self.targets.delete(session, principal, target_id):
                raise LookupError("Target tidak ditemukan.")

    def add_achievement(
        self,
        principal: AuthenticatedPrincipal,
        achievement: PrestasiAkademik,
    ) -> int:
        data = achievement.to_dict()
        with session_scope() as session:
            return self.portfolio.add(
                session,
                principal,
                data["judul"],
                data["tingkat"],
                data["juara"],
                data["penyelenggara"],
                data["jenis_kepesertaan"],
                data["jenjang_lomba"],
                data["tahun"],
                data["catatan"],
                data["data_lama"],
            )

    def delete_achievement(
        self, principal: AuthenticatedPrincipal, entry_id: int
    ) -> None:
        with session_scope() as session:
            if not self.portfolio.delete(session, principal, entry_id):
                raise LookupError("Prestasi tidak ditemukan.")

    def save_riasec_answers(
        self, principal: AuthenticatedPrincipal, answers: dict[int, int]
    ) -> None:
        if any(
            isinstance(index, bool)
            or not isinstance(index, int)
            or not 0 <= index < 60
            or isinstance(value, bool)
            or not isinstance(value, int)
            or not 1 <= value <= 5
            for index, value in answers.items()
        ):
            raise ValueError("Jawaban RIASEC tidak valid.")
        with session_scope() as session:
            self.answers.save_answers(session, principal, answers)

    def finish_riasec(self, principal: AuthenticatedPrincipal) -> dict:
        with session_scope() as session:
            saved = self.answers.get_answers_by_student(session, principal)
            if set(saved) != {str(index) for index in range(60)}:
                raise ValueError("Jawab seluruh 60 pertanyaan sebelum menyelesaikan tes.")
            result = buat_riwayat(
                [saved[str(index)] for index in range(60)], self.load_catalog()
            )
            self.profiles.save(session, principal, result["skor"])
            self.history.add(session, principal, result)
            self.answers.clear_answers(session, principal)
            return result

    def toggle_favorite(
        self,
        principal: AuthenticatedPrincipal,
        major: dict,
        match: Optional[float] = None,
    ) -> bool:
        with session_scope() as session:
            if self.favorites.is_favorite(session, principal, major["nama"]):
                self.favorites.delete(session, principal, major["nama"])
                return False
            self.favorites.add(
                session, principal, major["nama"], major.get("bidang"), match
            )
            return True
