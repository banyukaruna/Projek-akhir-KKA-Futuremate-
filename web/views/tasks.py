"""Task and study-schedule management."""

from __future__ import annotations

from datetime import date, datetime, time

import streamlit as st

from services.penjadwalan import Penjadwalan
from web.auth.principal import AuthenticatedPrincipal
from web.use_cases.student_app import StudentApplicationService
from web.views.common import page_header


def _time_value(raw: str) -> time:
    return datetime.strptime(raw, "%H:%M").time()


def _activity_title(title: str, subject: str) -> str:
    return f"{title} · {subject}".replace("**", "").strip().strip("*").strip()


def render(
    principal: AuthenticatedPrincipal,
    murid,
    service: StudentApplicationService,
) -> None:
    if st.session_state.pop("item_form_reset", False):
        for key in (
            "item_title",
            "item_subject",
            "item_kind",
            "item_deadline",
            "item_duration",
            "item_difficulty",
        ):
            st.session_state.pop(key, None)
    page_header(
        "Tugas & Jadwal",
        "Catat tugas, ujian, dan sesi belajar. Buat jadwal otomatis berdasarkan tenggat dan waktu luang.",
    )

    with st.expander("Tambah kegiatan", expanded=not murid.items):
        with st.form("add_item_form"):
            title = st.text_input("Nama kegiatan", key="item_title")
            subject = st.text_input("Mata pelajaran", key="item_subject")
            kind = st.selectbox(
                "Jenis kegiatan",
                ["Tugas", "Ujian", "Sesi Belajar"],
                key="item_kind",
            )
            deadline = st.date_input(
                "Tenggat", value=date.today(), key="item_deadline"
            )
            duration = st.number_input(
                "Estimasi durasi (menit)",
                min_value=15,
                max_value=480,
                value=60,
                step=15,
                key="item_duration",
            )
            difficulty = st.selectbox(
                "Kesulitan tugas",
                ["Mudah", "Sedang", "Sulit"],
                index=1,
                key="item_difficulty",
            )
            submitted = st.form_submit_button("Simpan kegiatan")
        if submitted:
            try:
                service.add_item(
                    principal,
                    kind,
                    title,
                    subject,
                    deadline,
                    int(duration),
                    difficulty,
                )
                st.session_state["item_form_reset"] = True
                st.success("Kegiatan berhasil ditambahkan.")
                st.rerun()
            except ValueError as error:
                st.error(str(error))

    active = [item for item in murid.items if not item.selesai]
    completed = [item for item in murid.items if item.selesai]
    st.subheader(f"Daftar kegiatan · {len(active)} aktif · {len(completed)} selesai")
    if not murid.items:
        st.info("Belum ada kegiatan. Gunakan formulir di atas untuk mulai mencatat.")
    for item in sorted(murid.items, key=lambda value: (value.selesai, value.deadline)):
        with st.container():
            display_title = _activity_title(item.judul, item.mapel)
            st.markdown(f"**{display_title}**")
            difficulty_label = (
                f" · Kesulitan {item.kesulitan}" if item.jenis() == "Tugas" else ""
            )
            status = "Selesai" if item.selesai else "Belum selesai"
            st.caption(
                f"{item.jenis()} · {item.deadline:%d-%m-%Y} · "
                f"{item.durasi_menit} menit{difficulty_label} · {status}"
            )
            with st.container(
                key=f"task_actions_{item.web_id}",
                horizontal=True,
                horizontal_alignment="right",
                gap="small",
            ):
                if st.button(
                    "Selesai" if not item.selesai else "Tuntas",
                    key=f"complete_item_{item.web_id}",
                    disabled=item.selesai,
                    width="content",
                ):
                    service.complete_item(principal, item.web_id)
                    st.rerun()
                if st.button(
                    "Hapus",
                    key=f"delete_item_{item.web_id}",
                    width="content",
                ):
                    service.delete_item(principal, item.web_id)
                    st.rerun()

    st.divider()
    st.subheader("Jadwal belajar otomatis")
    preferences = murid.preferensi_jadwal
    with st.form("schedule_preferences_form"):
        days = st.multiselect(
            "Hari tersedia",
            options=list(range(7)),
            default=preferences.get("hari", [0, 1, 2, 3, 4]),
            format_func=lambda index: Penjadwalan.HARI[index],
        )
        start, end = st.columns(2)
        with start:
            start_time = st.time_input(
                "Jam mulai", value=_time_value(preferences.get("mulai", "16:00"))
            )
        with end:
            end_time = st.time_input(
                "Jam selesai", value=_time_value(preferences.get("selesai", "18:00"))
            )
        generate = st.form_submit_button("Simpan & buat jadwal")

    selected_preferences = {
        "hari": days,
        "mulai": start_time.strftime("%H:%M"),
        "selesai": end_time.strftime("%H:%M"),
    }
    if generate:
        try:
            schedule = service.generate_schedule(principal, selected_preferences)
            if schedule:
                st.success(f"{len(schedule)} sesi jadwal berhasil dibuat.")
            else:
                st.warning("Belum ada sesi yang dapat dijadwalkan. Periksa kegiatan, hari, waktu, dan tenggat.")
            st.rerun()
        except ValueError as error:
            st.error(str(error))

    st.caption("Jadwal mencakup 30 hari ke depan. Setiap sesi maksimal 60 menit dengan jeda 15 menit.")
    if not murid.jadwal:
        st.info("Belum ada jadwal tersimpan.")
    else:
        for entry in murid.jadwal:
            with st.container():
                details, action = st.columns([6, 1.5])
                with details:
                    session_date = date.fromisoformat(entry["tanggal"])
                    weekday = Penjadwalan.HARI[session_date.weekday()]
                    display_title = _activity_title(
                        entry["judul"], entry["mapel"]
                    )
                    st.markdown(f"**{display_title}**")
                    st.caption(
                        f"{entry['jenis']} · {weekday}, {session_date:%d-%m-%Y} · "
                        f"{entry['mulai']} · {entry['durasi']} menit"
                    )
                with action:
                    if st.button(
                        "Tuntas" if entry["selesai"] else "Selesai",
                        key=f"complete_schedule_{entry['id']}",
                        disabled=entry["selesai"],
                    ):
                        service.complete_schedule_entry(principal, entry["id"])
                        st.rerun()
