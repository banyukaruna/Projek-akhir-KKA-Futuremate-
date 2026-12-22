"""Student dashboard."""

from __future__ import annotations

import streamlit as st

from services.progres_belajar import ringkasan_aktivitas
from web.auth.principal import AuthenticatedPrincipal
from web.use_cases.student_app import StudentApplicationService
from web.views.common import page_header


def render(
    principal: AuthenticatedPrincipal,
    murid,
    service: StudentApplicationService,
) -> None:
    page_header(
        "Dashboard",
        f"Selamat datang, {murid.nama}. Ini ringkasan progresmu.",
    )

    total, selesai, agenda = ringkasan_aktivitas(murid)
    progress = selesai / total if total else 0
    progress_percent = round(progress * 100)
    best_achievements = murid.portofolio.daftar_pemenang_terbaik()
    best_total = round(sum(record.poin for record in best_achievements), 2)

    portfolio_column, grade_column = st.columns(2)
    with portfolio_column:
        st.subheader("Rangkuman Portofolio")
        if best_achievements:
            for index, record in enumerate(best_achievements, start=1):
                st.markdown(f"**{index}. {record.judul}**")
                st.caption(
                    f"{record.juara} · {record.tingkat} · {record.poin:g} poin"
                )
        else:
            st.caption("Belum ada prestasi lomba yang dimenangkan.")
        st.markdown(f"**Total 3 terbaik: {best_total:g} poin**")

    with grade_column:
        st.metric("Rata-rata nilai", f"{murid.nilai.rata_rata():.1f}")
        st.caption(
            "Belum ada nilai"
            if not murid.nilai.daftar_mapel()
            else "Dari seluruh mata pelajaran"
        )

    st.subheader("Progres & Agenda Belajar")
    st.caption("Ringkasan seluruh kegiatan yang tercatat")
    progress_column, agenda_column = st.columns(2)
    with progress_column:
        st.metric("Progres belajar", f"{progress_percent}%")
        st.progress(progress_percent)
        st.caption(f"{selesai} dari {total} aktivitas selesai")
        st.caption(f"{total - selesai} aktivitas masih perlu dikerjakan")

    with agenda_column:
        st.markdown("**Agenda terdekat**")
        if agenda:
            for deadline, title, subject, kind, item in agenda[:5]:
                with st.container():
                    detail, action = st.columns([5, 1.5])
                    with detail:
                        display_title = title.replace("**", "").strip().strip("*").strip()
                        st.markdown(f"**{display_title}**")
                        st.caption(f"{kind} · {subject} · {deadline:%d %b}")
                    with action:
                        if st.checkbox(
                            "Selesai",
                            value=item.selesai,
                            key=f"dashboard_complete_{item.web_id}",
                        ):
                            service.complete_item(principal, item.web_id)
                            st.rerun()
                    st.divider()
        else:
            st.caption("Belum ada kegiatan aktif.")
