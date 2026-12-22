"""Persistence models for FutureMate web accounts and student data."""

from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Optional

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from web.db.base import Base


class User(Base):
    """Login account; passwords are stored only as password hashes."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(
        String(100), unique=True, nullable=False, index=True
    )
    password_hash: Mapped[str] = mapped_column(Text, nullable=False)
    role: Mapped[str] = mapped_column(String(20), default="siswa", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    sessions: Mapped[list["AuthSession"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    students: Mapped[list["Student"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )


class AuthSession(Base):
    """Server-verified, expiring login session; only token hashes are persisted."""

    __tablename__ = "auth_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, index=True)
    revoked_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    user: Mapped[User] = relationship(back_populates="sessions")


class Student(Base):
    """Student profile linked to exactly one login account."""

    __tablename__ = "students"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    nama: Mapped[str] = mapped_column(String(100), nullable=False)
    kelas: Mapped[str] = mapped_column(String(50), nullable=False)
    target_akhir: Mapped[Optional[float]] = mapped_column(nullable=True)
    preferensi_jadwal_json: Mapped[str] = mapped_column(
        Text,
        default='{"hari":[0,1,2,3,4],"mulai":"16:00","selesai":"18:00"}',
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    user: Mapped[User] = relationship(back_populates="students")
    nilai: Mapped[list["Nilai"]] = relationship(
        back_populates="student", cascade="all, delete-orphan"
    )
    items: Mapped[list["Item"]] = relationship(
        back_populates="student", cascade="all, delete-orphan"
    )
    targets: Mapped[list["Target"]] = relationship(
        back_populates="student", cascade="all, delete-orphan"
    )
    portofolio: Mapped[list["Portofolio"]] = relationship(
        back_populates="student", cascade="all, delete-orphan"
    )
    profil_minat: Mapped[list["ProfilMinat"]] = relationship(
        back_populates="student", cascade="all, delete-orphan"
    )
    riasec_answers: Mapped[list["RiasecAnswer"]] = relationship(
        back_populates="student", cascade="all, delete-orphan"
    )
    favorite_majors: Mapped[list["FavoriteMajor"]] = relationship(
        back_populates="student", cascade="all, delete-orphan"
    )
    schedule_entries: Mapped[list["ScheduleEntry"]] = relationship(
        back_populates="student", cascade="all, delete-orphan"
    )
    riasec_attempts: Mapped[list["RiasecAttempt"]] = relationship(
        back_populates="student", cascade="all, delete-orphan"
    )


class Nilai(Base):
    """Academic grade for one subject."""

    __tablename__ = "nilai"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    student_id: Mapped[int] = mapped_column(
        ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True
    )
    mapel: Mapped[str] = mapped_column(String(100), nullable=False)
    nilai: Mapped[float] = mapped_column(nullable=False)
    semester: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    student: Mapped[Student] = relationship(back_populates="nilai")


class Item(Base):
    """Task, exam preparation, or study session."""

    __tablename__ = "items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    student_id: Mapped[int] = mapped_column(
        ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True
    )
    jenis: Mapped[str] = mapped_column(String(50), nullable=False)
    judul: Mapped[str] = mapped_column(String(200), nullable=False)
    mapel: Mapped[str] = mapped_column(String(100), nullable=False)
    deadline: Mapped[date] = mapped_column(Date, nullable=False)
    durasi_menit: Mapped[int] = mapped_column(Integer, default=60)
    kesulitan: Mapped[str] = mapped_column(String(20), default="Sedang")
    selesai: Mapped[bool] = mapped_column(Boolean, default=False)
    tanggal_selesai: Mapped[Optional[date]] = mapped_column(Date, nullable=True)

    student: Mapped[Student] = relationship(back_populates="items")


class Target(Base):
    """Academic or future-planning target."""

    __tablename__ = "targets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    student_id: Mapped[int] = mapped_column(
        ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True
    )
    jenis: Mapped[str] = mapped_column(String(50), nullable=False)
    nama: Mapped[str] = mapped_column(String(200), nullable=False)
    deadline: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    rata_min: Mapped[Optional[float]] = mapped_column(nullable=True)
    min_prestasi: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    mapel: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    nilai_min: Mapped[Optional[float]] = mapped_column(nullable=True)
    details_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    student: Mapped[Student] = relationship(back_populates="targets")


class Portofolio(Base):
    """Academic achievement portfolio entry."""

    __tablename__ = "portofolio"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    student_id: Mapped[int] = mapped_column(
        ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True
    )
    judul: Mapped[str] = mapped_column(String(200), nullable=False)
    tingkat: Mapped[str] = mapped_column(String(50), nullable=False)
    juara: Mapped[str] = mapped_column(String(50), nullable=False)
    penyelenggara: Mapped[str] = mapped_column(String(100), nullable=False)
    jenis_kepesertaan: Mapped[str] = mapped_column(String(20), nullable=False)
    jenjang_lomba: Mapped[str] = mapped_column(String(20), nullable=False)
    tahun: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    catatan: Mapped[str] = mapped_column(Text, default="")
    data_lama: Mapped[bool] = mapped_column(Boolean, default=False)

    student: Mapped[Student] = relationship(back_populates="portofolio")


class ProfilMinat(Base):
    """RIASEC profile snapshot."""

    __tablename__ = "profil_minat"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    student_id: Mapped[int] = mapped_column(
        ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True
    )
    tanggal: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    skor_r: Mapped[float] = mapped_column(default=0.0)
    skor_i: Mapped[float] = mapped_column(default=0.0)
    skor_a: Mapped[float] = mapped_column(default=0.0)
    skor_s: Mapped[float] = mapped_column(default=0.0)
    skor_e: Mapped[float] = mapped_column(default=0.0)
    skor_c: Mapped[float] = mapped_column(default=0.0)

    student: Mapped[Student] = relationship(back_populates="profil_minat")


class RiasecAnswer(Base):
    """Answer to one RIASEC question."""

    __tablename__ = "riasec_answers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    student_id: Mapped[int] = mapped_column(
        ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True
    )
    question_index: Mapped[int] = mapped_column(Integer, nullable=False)
    nilai: Mapped[int] = mapped_column(Integer, nullable=False)

    student: Mapped[Student] = relationship(back_populates="riasec_answers")


class FavoriteMajor(Base):
    """Student's saved study program."""

    __tablename__ = "favorite_majors"
    __table_args__ = (
        UniqueConstraint(
            "student_id", "nama_jurusan", name="uq_favorite_major_per_student"
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    student_id: Mapped[int] = mapped_column(
        ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True
    )
    nama_jurusan: Mapped[str] = mapped_column(String(200), nullable=False)
    bidang: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    kecocokan: Mapped[Optional[float]] = mapped_column(nullable=True)
    tanggal: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    student: Mapped[Student] = relationship(back_populates="favorite_majors")


class ScheduleEntry(Base):
    """A generated or manual study session belonging to one student."""

    __tablename__ = "schedule_entries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    student_id: Mapped[int] = mapped_column(
        ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True
    )
    judul: Mapped[str] = mapped_column(String(200), nullable=False)
    mapel: Mapped[str] = mapped_column(String(100), nullable=False)
    jenis: Mapped[str] = mapped_column(String(50), nullable=False)
    tanggal: Mapped[date] = mapped_column(Date, nullable=False)
    mulai: Mapped[str] = mapped_column(String(5), nullable=False)
    durasi: Mapped[int] = mapped_column(Integer, nullable=False)
    manual: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    selesai: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    student: Mapped[Student] = relationship(back_populates="schedule_entries")


class RiasecAttempt(Base):
    """A completed RIASEC test snapshot, including its recommendations."""

    __tablename__ = "riasec_attempts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    student_id: Mapped[int] = mapped_column(
        ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True
    )
    tanggal: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    result_json: Mapped[str] = mapped_column(Text, nullable=False)

    student: Mapped[Student] = relationship(back_populates="riasec_attempts")
