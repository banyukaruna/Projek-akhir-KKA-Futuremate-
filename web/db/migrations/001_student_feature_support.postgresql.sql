-- Apply manually to an existing Phase 1 PostgreSQL database after taking a backup.
-- This is a schema-only change; it does not import or alter student records.

ALTER TABLE students
    ADD COLUMN IF NOT EXISTS target_akhir DOUBLE PRECISION,
    ADD COLUMN IF NOT EXISTS preferensi_jadwal_json TEXT NOT NULL
        DEFAULT '{"hari":[0,1,2,3,4],"mulai":"16:00","selesai":"18:00"}';

ALTER TABLE targets
    ADD COLUMN IF NOT EXISTS details_json TEXT;

CREATE TABLE IF NOT EXISTS schedule_entries (
    id SERIAL PRIMARY KEY,
    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    judul VARCHAR(200) NOT NULL,
    mapel VARCHAR(100) NOT NULL,
    jenis VARCHAR(50) NOT NULL,
    tanggal DATE NOT NULL,
    mulai VARCHAR(5) NOT NULL,
    durasi INTEGER NOT NULL,
    manual BOOLEAN NOT NULL DEFAULT FALSE,
    selesai BOOLEAN NOT NULL DEFAULT FALSE
);
CREATE INDEX IF NOT EXISTS ix_schedule_entries_student_id
    ON schedule_entries(student_id);

CREATE TABLE IF NOT EXISTS riasec_attempts (
    id SERIAL PRIMARY KEY,
    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    tanggal TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    result_json TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_riasec_attempts_student_id
    ON riasec_attempts(student_id);

CREATE UNIQUE INDEX IF NOT EXISTS uq_favorite_major_per_student
    ON favorite_majors(student_id, nama_jurusan);
