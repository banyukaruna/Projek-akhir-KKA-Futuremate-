"""Persistence repositories with verified-session student data isolation."""

from __future__ import annotations

import hashlib
import json
from datetime import date, datetime, timezone
from typing import Optional

from sqlalchemy.orm import Session

from web.auth.principal import AuthenticatedPrincipal
from web.db.models import (
    AuthSession,
    FavoriteMajor,
    Item,
    Nilai,
    Portofolio,
    ProfilMinat,
    RiasecAnswer,
    RiasecAttempt,
    ScheduleEntry,
    Student,
    Target,
    User,
)
from web.utils.serialization import db_row_to_dict


class BaseRepository:
    """Resolve the current student's scope from a valid server-side session."""

    def _require_student_id(
        self, session: Session, principal: AuthenticatedPrincipal
    ) -> int:
        if not isinstance(principal, AuthenticatedPrincipal):
            raise PermissionError("Sesi pengguna tidak valid.")
        if (
            isinstance(principal.user_id, bool)
            or not isinstance(principal.user_id, int)
            or principal.user_id <= 0
            or not isinstance(principal.session_token, str)
            or not principal.session_token
        ):
            raise PermissionError("Sesi pengguna tidak valid.")

        token_hash = hashlib.sha256(
            principal.session_token.encode("utf-8")
        ).hexdigest()
        scope_key = (principal.user_id, token_hash)
        student_scopes = session.info.setdefault("futuremate_student_scopes", {})
        if scope_key in student_scopes:
            return student_scopes[scope_key]

        active_scope = (
            session.query(AuthSession.id, Student.id)
            .outerjoin(Student, Student.user_id == AuthSession.user_id)
            .filter(
                AuthSession.token_hash == token_hash,
                AuthSession.user_id == principal.user_id,
                AuthSession.revoked_at.is_(None),
                AuthSession.expires_at > datetime.now(timezone.utc),
            )
            .first()
        )
        if active_scope is None:
            raise PermissionError("Sesi pengguna tidak aktif atau telah kedaluwarsa.")
        student_id = active_scope[1]
        if student_id is None:
            raise PermissionError("Akun tidak memiliki profil siswa.")
        student_scopes[scope_key] = student_id
        return student_id


class UserRepository(BaseRepository):
    """Account, profile, and server-side authentication-session access."""

    def create_student(
        self, session: Session, user_id: int, nama: str, kelas: str
    ) -> int:
        student = Student(user_id=user_id, nama=nama, kelas=kelas)
        session.add(student)
        session.flush()
        return student.id

    def create_user(
        self, session: Session, username: str, password_hash: str, role: str = "siswa"
    ) -> int:
        if not isinstance(password_hash, str) or not password_hash.startswith(
            ("$2a$", "$2b$", "$2y$")
        ):
            raise ValueError("Password harus disimpan sebagai bcrypt hash.")
        user = User(username=username, password_hash=password_hash, role=role)
        session.add(user)
        session.flush()
        return user.id

    def get_user_by_username(self, session: Session, username: str) -> Optional[dict]:
        user = session.query(User).filter(User.username == username).first()
        return db_row_to_dict(user) if user is not None else None

    def create_auth_session(
        self,
        session: Session,
        user_id: int,
        token_hash: str,
        expires_at: datetime,
    ) -> None:
        session.add(
            AuthSession(
                user_id=user_id,
                token_hash=token_hash,
                expires_at=expires_at,
            )
        )
        session.flush()

    def get_user_by_session(
        self,
        session: Session,
        token_hash: str,
        now: Optional[datetime] = None,
    ) -> Optional[dict]:
        user = (
            session.query(User)
            .join(AuthSession, AuthSession.user_id == User.id)
            .filter(
                AuthSession.token_hash == token_hash,
                AuthSession.revoked_at.is_(None),
                AuthSession.expires_at > (now or datetime.now(timezone.utc)),
            )
            .first()
        )
        return db_row_to_dict(user) if user is not None else None

    def revoke_auth_session(self, session: Session, token_hash: str) -> bool:
        auth_session = (
            session.query(AuthSession)
            .filter(
                AuthSession.token_hash == token_hash,
                AuthSession.revoked_at.is_(None),
            )
            .first()
        )
        if auth_session is None:
            return False
        auth_session.revoked_at = datetime.now(timezone.utc)
        return True

    def get_student_for_principal(
        self, session: Session, principal: AuthenticatedPrincipal
    ) -> dict:
        self._require_active_user(session, principal)
        student = (
            session.query(Student)
            .filter(Student.user_id == principal.user_id)
            .first()
        )
        if student is None:
            raise LookupError("Profil siswa belum tersedia.")
        token_hash = hashlib.sha256(
            principal.session_token.encode("utf-8")
        ).hexdigest()
        session.info.setdefault("futuremate_student_scopes", {})[
            (principal.user_id, token_hash)
        ] = student.id
        return db_row_to_dict(student)

    def get_optional_student_for_principal(
        self, session: Session, principal: AuthenticatedPrincipal
    ) -> Optional[dict]:
        self._require_active_user(session, principal)
        student = (
            session.query(Student)
            .filter(Student.user_id == principal.user_id)
            .first()
        )
        return db_row_to_dict(student) if student is not None else None

    def create_student_for_principal(
        self,
        session: Session,
        principal: AuthenticatedPrincipal,
        nama: str,
        kelas: str,
    ) -> int:
        self._require_active_user(session, principal)
        existing = (
            session.query(Student.id)
            .filter(Student.user_id == principal.user_id)
            .first()
        )
        if existing is not None:
            raise ValueError("Akun sudah memiliki profil siswa.")
        student = Student(user_id=principal.user_id, nama=nama, kelas=kelas)
        session.add(student)
        session.flush()
        return student.id

    def update_student_profile(
        self,
        session: Session,
        principal: AuthenticatedPrincipal,
        nama: str,
        kelas: str,
    ) -> None:
        student_id = self._require_student_id(session, principal)
        student = session.query(Student).filter(Student.id == student_id).one()
        student.nama = nama
        student.kelas = kelas

    def save_academic_target(
        self,
        session: Session,
        principal: AuthenticatedPrincipal,
        target: Optional[float],
    ) -> None:
        student_id = self._require_student_id(session, principal)
        student = session.query(Student).filter(Student.id == student_id).one()
        student.target_akhir = target

    def save_schedule_preferences(
        self,
        session: Session,
        principal: AuthenticatedPrincipal,
        preferences: dict,
    ) -> None:
        student_id = self._require_student_id(session, principal)
        student = session.query(Student).filter(Student.id == student_id).one()
        student.preferensi_jadwal_json = json.dumps(
            preferences, ensure_ascii=False, separators=(",", ":")
        )

    def _require_active_user(
        self, session: Session, principal: AuthenticatedPrincipal
    ) -> None:
        if not isinstance(principal, AuthenticatedPrincipal):
            raise PermissionError("Sesi pengguna tidak valid.")
        if (
            isinstance(principal.user_id, bool)
            or not isinstance(principal.user_id, int)
            or principal.user_id <= 0
            or not isinstance(principal.session_token, str)
            or not principal.session_token
        ):
            raise PermissionError("Sesi pengguna tidak valid.")
        token_hash = hashlib.sha256(
            principal.session_token.encode("utf-8")
        ).hexdigest()
        active_session = (
            session.query(AuthSession.id)
            .filter(
                AuthSession.token_hash == token_hash,
                AuthSession.user_id == principal.user_id,
                AuthSession.revoked_at.is_(None),
                AuthSession.expires_at > datetime.now(timezone.utc),
            )
            .first()
        )
        if active_session is None:
            raise PermissionError("Sesi pengguna tidak aktif atau telah kedaluwarsa.")


class NilaiRepository(BaseRepository):
    def save_rapor(
        self,
        session: Session,
        principal: AuthenticatedPrincipal,
        semester: int,
        mapel: str,
        nilai: float,
        old_mapel: Optional[str] = None,
    ) -> int:
        student_id = self._require_student_id(session, principal)
        row = None
        if old_mapel is not None:
            row = (
                session.query(Nilai)
                .filter(
                    Nilai.student_id == student_id,
                    Nilai.semester == semester,
                    Nilai.mapel == old_mapel,
                )
                .first()
            )
        if row is None:
            row = (
                session.query(Nilai)
                .filter(
                    Nilai.student_id == student_id,
                    Nilai.semester == semester,
                    Nilai.mapel == mapel,
                )
                .first()
            )
        if row is None:
            row = Nilai(
                student_id=student_id,
                semester=semester,
                mapel=mapel,
                nilai=nilai,
            )
            session.add(row)
        else:
            row.mapel = mapel
            row.nilai = nilai
        session.flush()
        return row.id

    def add(
        self,
        session: Session,
        principal: AuthenticatedPrincipal,
        mapel: str,
        nilai: float,
        semester: Optional[int] = None,
    ) -> int:
        row = Nilai(
            student_id=self._require_student_id(session, principal),
            mapel=mapel,
            nilai=nilai,
            semester=semester,
        )
        session.add(row)
        session.flush()
        return row.id

    def get_all_by_student(
        self, session: Session, principal: AuthenticatedPrincipal
    ) -> list[dict]:
        student_id = self._require_student_id(session, principal)
        return [
            db_row_to_dict(row)
            for row in session.query(Nilai)
            .filter(Nilai.student_id == student_id)
            .order_by(Nilai.id)
            .all()
        ]

    def delete_rapor(
        self,
        session: Session,
        principal: AuthenticatedPrincipal,
        semester: int,
        mapel: str,
    ) -> bool:
        student_id = self._require_student_id(session, principal)
        row = (
            session.query(Nilai)
            .filter(
                Nilai.student_id == student_id,
                Nilai.semester == semester,
                Nilai.mapel == mapel,
            )
            .first()
        )
        if row is None:
            return False
        session.delete(row)
        return True

    def update_rapor(
        self,
        session: Session,
        principal: AuthenticatedPrincipal,
        semester: int,
        old_mapel: str,
        mapel: str,
        nilai: float,
    ) -> bool:
        student_id = self._require_student_id(session, principal)
        row = (
            session.query(Nilai)
            .filter(
                Nilai.student_id == student_id,
                Nilai.semester == semester,
                Nilai.mapel == old_mapel,
            )
            .first()
        )
        if row is None:
            return False
        row.mapel = mapel
        row.nilai = nilai
        return True


class ItemRepository(BaseRepository):
    def add(
        self,
        session: Session,
        principal: AuthenticatedPrincipal,
        jenis: str,
        judul: str,
        mapel: str,
        deadline: date,
        durasi_menit: int = 60,
        kesulitan: str = "Sedang",
    ) -> int:
        row = Item(
            student_id=self._require_student_id(session, principal),
            jenis=jenis,
            judul=judul,
            mapel=mapel,
            deadline=deadline,
            durasi_menit=durasi_menit,
            kesulitan=kesulitan,
        )
        session.add(row)
        session.flush()
        return row.id

    def get_all_by_student(
        self, session: Session, principal: AuthenticatedPrincipal
    ) -> list[dict]:
        student_id = self._require_student_id(session, principal)
        return [
            db_row_to_dict(row)
            for row in session.query(Item)
            .filter(Item.student_id == student_id)
            .order_by(Item.deadline, Item.id)
            .all()
        ]

    def mark_complete(
        self, session: Session, principal: AuthenticatedPrincipal, item_id: int
    ) -> bool:
        student_id = self._require_student_id(session, principal)
        row = (
            session.query(Item)
            .filter(Item.id == item_id, Item.student_id == student_id)
            .first()
        )
        if row is None:
            return False
        row.selesai = True
        row.tanggal_selesai = date.today()
        session.query(ScheduleEntry).filter(
            ScheduleEntry.student_id == student_id,
            ScheduleEntry.judul == row.judul,
            ScheduleEntry.mapel == row.mapel,
            ScheduleEntry.jenis == row.jenis,
        ).update({"selesai": True}, synchronize_session=False)
        return True

    def delete(
        self, session: Session, principal: AuthenticatedPrincipal, item_id: int
    ) -> bool:
        student_id = self._require_student_id(session, principal)
        row = (
            session.query(Item)
            .filter(Item.id == item_id, Item.student_id == student_id)
            .first()
        )
        if row is None:
            return False
        session.query(ScheduleEntry).filter(
            ScheduleEntry.student_id == student_id,
            ScheduleEntry.judul == row.judul,
            ScheduleEntry.mapel == row.mapel,
            ScheduleEntry.jenis == row.jenis,
        ).delete(synchronize_session=False)
        session.delete(row)
        return True


class TargetRepository(BaseRepository):
    def add(
        self,
        session: Session,
        principal: AuthenticatedPrincipal,
        jenis: str,
        nama: str,
        deadline: Optional[date] = None,
        rata_min: Optional[float] = None,
        min_prestasi: Optional[int] = None,
        mapel: Optional[str] = None,
        nilai_min: Optional[float] = None,
        details_json: Optional[str] = None,
    ) -> int:
        row = Target(
            student_id=self._require_student_id(session, principal),
            jenis=jenis,
            nama=nama,
            deadline=deadline,
            rata_min=rata_min,
            min_prestasi=min_prestasi,
            mapel=mapel,
            nilai_min=nilai_min,
            details_json=details_json,
        )
        session.add(row)
        session.flush()
        return row.id

    def get_all_by_student(
        self, session: Session, principal: AuthenticatedPrincipal
    ) -> list[dict]:
        student_id = self._require_student_id(session, principal)
        return [
            db_row_to_dict(row)
            for row in session.query(Target)
            .filter(Target.student_id == student_id)
            .order_by(Target.id)
            .all()
        ]

    def delete(
        self, session: Session, principal: AuthenticatedPrincipal, target_id: int
    ) -> bool:
        student_id = self._require_student_id(session, principal)
        row = (
            session.query(Target)
            .filter(Target.id == target_id, Target.student_id == student_id)
            .first()
        )
        if row is None:
            return False
        session.delete(row)
        return True


class PortofolioRepository(BaseRepository):
    def add(
        self,
        session: Session,
        principal: AuthenticatedPrincipal,
        judul: str,
        tingkat: str,
        juara: str,
        penyelenggara: str,
        jenis_kepesertaan: str,
        jenjang_lomba: str,
        tahun: Optional[int] = None,
        catatan: str = "",
        data_lama: bool = False,
    ) -> int:
        row = Portofolio(
            student_id=self._require_student_id(session, principal),
            judul=judul,
            tingkat=tingkat,
            juara=juara,
            penyelenggara=penyelenggara,
            jenis_kepesertaan=jenis_kepesertaan,
            jenjang_lomba=jenjang_lomba,
            tahun=tahun,
            catatan=catatan,
            data_lama=data_lama,
        )
        session.add(row)
        session.flush()
        return row.id

    def get_all_by_student(
        self, session: Session, principal: AuthenticatedPrincipal
    ) -> list[dict]:
        student_id = self._require_student_id(session, principal)
        return [
            db_row_to_dict(row)
            for row in session.query(Portofolio)
            .filter(Portofolio.student_id == student_id)
            .order_by(Portofolio.id)
            .all()
        ]

    def delete(
        self, session: Session, principal: AuthenticatedPrincipal, entry_id: int
    ) -> bool:
        student_id = self._require_student_id(session, principal)
        row = (
            session.query(Portofolio)
            .filter(Portofolio.id == entry_id, Portofolio.student_id == student_id)
            .first()
        )
        if row is None:
            return False
        session.delete(row)
        return True


class ProfilMinatRepository(BaseRepository):
    def save(
        self,
        session: Session,
        principal: AuthenticatedPrincipal,
        skor: dict[str, float],
    ) -> int:
        row = ProfilMinat(
            student_id=self._require_student_id(session, principal),
            skor_r=skor["R"],
            skor_i=skor["I"],
            skor_a=skor["A"],
            skor_s=skor["S"],
            skor_e=skor["E"],
            skor_c=skor["C"],
        )
        session.add(row)
        session.flush()
        return row.id

    def get_latest_by_student(
        self, session: Session, principal: AuthenticatedPrincipal
    ) -> Optional[dict]:
        student_id = self._require_student_id(session, principal)
        row = (
            session.query(ProfilMinat)
            .filter(ProfilMinat.student_id == student_id)
            .order_by(ProfilMinat.tanggal.desc(), ProfilMinat.id.desc())
            .first()
        )
        if row is None:
            return None
        return {
            "id": row.id,
            "tanggal": row.tanggal.isoformat(),
            "skor": {
                "R": row.skor_r,
                "I": row.skor_i,
                "A": row.skor_a,
                "S": row.skor_s,
                "E": row.skor_e,
                "C": row.skor_c,
            },
        }


class RiasecAnswerRepository(BaseRepository):
    def save_answers(
        self,
        session: Session,
        principal: AuthenticatedPrincipal,
        answers: dict[int, int],
    ) -> None:
        student_id = self._require_student_id(session, principal)
        session.query(RiasecAnswer).filter(
            RiasecAnswer.student_id == student_id
        ).delete(synchronize_session=False)
        session.add_all(
            RiasecAnswer(
                student_id=student_id,
                question_index=int(question_index),
                nilai=value,
            )
            for question_index, value in answers.items()
        )
        session.flush()

    def get_answers_by_student(
        self, session: Session, principal: AuthenticatedPrincipal
    ) -> dict[str, int]:
        student_id = self._require_student_id(session, principal)
        rows = (
            session.query(RiasecAnswer)
            .filter(RiasecAnswer.student_id == student_id)
            .order_by(RiasecAnswer.question_index)
            .all()
        )
        return {str(row.question_index): row.nilai for row in rows}

    def get_answer_count_by_student(
        self, session: Session, principal: AuthenticatedPrincipal
    ) -> int:
        student_id = self._require_student_id(session, principal)
        return (
            session.query(RiasecAnswer)
            .filter(RiasecAnswer.student_id == student_id)
            .count()
        )

    def clear_answers(
        self, session: Session, principal: AuthenticatedPrincipal
    ) -> None:
        student_id = self._require_student_id(session, principal)
        session.query(RiasecAnswer).filter(
            RiasecAnswer.student_id == student_id
        ).delete(synchronize_session=False)


class FavoriteMajorRepository(BaseRepository):
    def add(
        self,
        session: Session,
        principal: AuthenticatedPrincipal,
        nama_jurusan: str,
        bidang: Optional[str] = None,
        kecocokan: Optional[float] = None,
    ) -> int:
        student_id = self._require_student_id(session, principal)
        existing = (
            session.query(FavoriteMajor)
            .filter(
                FavoriteMajor.student_id == student_id,
                FavoriteMajor.nama_jurusan == nama_jurusan,
            )
            .first()
        )
        if existing is not None:
            existing.bidang = bidang
            existing.kecocokan = kecocokan
            return existing.id
        row = FavoriteMajor(
            student_id=student_id,
            nama_jurusan=nama_jurusan,
            bidang=bidang,
            kecocokan=kecocokan,
        )
        session.add(row)
        session.flush()
        return row.id

    def get_all_by_student(
        self, session: Session, principal: AuthenticatedPrincipal
    ) -> list[dict]:
        student_id = self._require_student_id(session, principal)
        return [
            db_row_to_dict(row)
            for row in session.query(FavoriteMajor)
            .filter(FavoriteMajor.student_id == student_id)
            .order_by(FavoriteMajor.id)
            .all()
        ]

    def is_favorite(
        self,
        session: Session,
        principal: AuthenticatedPrincipal,
        nama_jurusan: str,
    ) -> bool:
        student_id = self._require_student_id(session, principal)
        return (
            session.query(FavoriteMajor.id)
            .filter(
                FavoriteMajor.student_id == student_id,
                FavoriteMajor.nama_jurusan == nama_jurusan,
            )
            .first()
            is not None
        )

    def delete(
        self,
        session: Session,
        principal: AuthenticatedPrincipal,
        nama_jurusan: str,
    ) -> bool:
        student_id = self._require_student_id(session, principal)
        row = (
            session.query(FavoriteMajor)
            .filter(
                FavoriteMajor.student_id == student_id,
                FavoriteMajor.nama_jurusan == nama_jurusan,
            )
            .first()
        )
        if row is None:
            return False
        session.delete(row)
        return True


class ScheduleRepository(BaseRepository):
    def get_all_by_student(
        self, session: Session, principal: AuthenticatedPrincipal
    ) -> list[dict]:
        student_id = self._require_student_id(session, principal)
        return [
            db_row_to_dict(row)
            for row in session.query(ScheduleEntry)
            .filter(ScheduleEntry.student_id == student_id)
            .order_by(ScheduleEntry.tanggal, ScheduleEntry.mulai, ScheduleEntry.id)
            .all()
        ]

    def replace_all(
        self,
        session: Session,
        principal: AuthenticatedPrincipal,
        entries: list[dict],
    ) -> None:
        student_id = self._require_student_id(session, principal)
        session.query(ScheduleEntry).filter(
            ScheduleEntry.student_id == student_id
        ).delete(synchronize_session=False)
        session.add_all(
            ScheduleEntry(
                student_id=student_id,
                judul=entry["judul"],
                mapel=entry["mapel"],
                jenis=entry["jenis"],
                tanggal=(
                    date.fromisoformat(entry["tanggal"])
                    if isinstance(entry["tanggal"], str)
                    else entry["tanggal"]
                ),
                mulai=entry["mulai"],
                durasi=entry["durasi"],
                manual=entry.get("manual", False),
                selesai=entry.get("selesai", False),
            )
            for entry in entries
        )

    def mark_complete(
        self, session: Session, principal: AuthenticatedPrincipal, entry_id: int
    ) -> bool:
        student_id = self._require_student_id(session, principal)
        row = (
            session.query(ScheduleEntry)
            .filter(
                ScheduleEntry.id == entry_id,
                ScheduleEntry.student_id == student_id,
            )
            .first()
        )
        if row is None:
            return False
        row.selesai = True
        sessions = (
            session.query(ScheduleEntry)
            .filter(
                ScheduleEntry.student_id == student_id,
                ScheduleEntry.judul == row.judul,
                ScheduleEntry.mapel == row.mapel,
                ScheduleEntry.jenis == row.jenis,
            )
            .all()
        )
        if sessions and all(entry.selesai for entry in sessions):
            session.query(Item).filter(
                Item.student_id == student_id,
                Item.judul == row.judul,
                Item.mapel == row.mapel,
                Item.jenis == row.jenis,
            ).update(
                {"selesai": True, "tanggal_selesai": date.today()},
                synchronize_session=False,
            )
        return True


class RiasecHistoryRepository(BaseRepository):
    def add(
        self,
        session: Session,
        principal: AuthenticatedPrincipal,
        result: dict,
    ) -> int:
        row = RiasecAttempt(
            student_id=self._require_student_id(session, principal),
            result_json=json.dumps(
                result, ensure_ascii=False, separators=(",", ":")
            ),
        )
        session.add(row)
        session.flush()
        return row.id

    def get_all_by_student(
        self, session: Session, principal: AuthenticatedPrincipal
    ) -> list[dict]:
        student_id = self._require_student_id(session, principal)
        records = (
            session.query(RiasecAttempt)
            .filter(RiasecAttempt.student_id == student_id)
            .order_by(RiasecAttempt.tanggal, RiasecAttempt.id)
            .all()
        )
        results = []
        for row in records:
            result = json.loads(row.result_json)
            result.setdefault("id", row.id)
            result.setdefault("tanggal", row.tanggal.isoformat())
            results.append(result)
        return results
