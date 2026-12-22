"""Academic achievements portfolio."""

from __future__ import annotations

from datetime import date

import streamlit as st

from models.portofolio import PortofolioAkademik, PrestasiAkademik
from web.auth.principal import AuthenticatedPrincipal
from web.use_cases.student_app import StudentApplicationService
from web.views.common import page_header


def render(
    principal: AuthenticatedPrincipal,
    murid,
    service: StudentApplicationService,
) -> None:
    page_header(
        "Portofolio Akademik",
        "Catat prestasi lomba akademik dan lihat perhitungan poin berdasarkan model FutureMate.",
    )

    with st.expander("Tambah prestasi akademik", expanded=not murid.portofolio.jumlah()):
        with st.form("achievement_form"):
            title = st.text_input("Nama lomba")
            level = st.selectbox("Tingkat lomba", PortofolioAkademik.TINGKAT)
            winner = st.selectbox("Peringkat yang diraih", PortofolioAkademik.JUARA)
            organizer = st.selectbox(
                "Penyelenggara", PortofolioAkademik.PENYELENGGARA
            )
            participation = st.selectbox(
                "Jenis kepesertaan", PortofolioAkademik.KEPESERTAAN
            )
            stage = st.selectbox("Jenjang lomba", PortofolioAkademik.JENJANG)
            year_text = st.text_input("Tahun prestasi (opsional)", str(date.today().year))
            notes = st.text_area("Catatan tambahan (opsional)")
            submitted = st.form_submit_button("Simpan prestasi")
        if submitted:
            try:
                year = int(year_text) if year_text.strip() else None
                achievement = PrestasiAkademik(
                    title,
                    level,
                    winner,
                    organizer,
                    participation,
                    stage,
                    tahun=year,
                    catatan=notes,
                )
                service.add_achievement(principal, achievement)
                st.success("Prestasi berhasil ditambahkan.")
                st.rerun()
            except (TypeError, ValueError) as error:
                st.error(str(error))

    portfolio = murid.portofolio
    metric_a, metric_b, metric_c = st.columns(3)
    metric_a.metric("Total poin", f"{portfolio.total_poin():g}")
    metric_b.metric("Jumlah prestasi", str(portfolio.jumlah()))
    metric_c.metric("Rata-rata 3 terbaik", f"{portfolio.rata_rata_poin():g}")
    st.caption(
        "Total poin dan rata-rata menggunakan maksimal tiga prestasi dengan poin tertinggi."
    )

    records = portfolio.daftar()
    if not records:
        st.info("Belum ada prestasi yang dicatat.")
        return

    best_ids = {id(record) for record in portfolio.daftar_terbaik()}
    for record in records:
        with st.expander(record.judul):
            details, action = st.columns([5, 1])
            with details:
                if record.data_lama:
                    st.warning("Data lama belum memiliki rincian lengkap; perbarui jika memungkinkan.")
                st.write(
                    f"{record.tingkat} · {record.juara} · "
                    f"{record.tahun or 'Tahun tidak dicatat'}"
                )
                st.write(
                    f"{record.penyelenggara} · {record.jenis_kepesertaan} · "
                    f"{record.jenjang_lomba}"
                )
                if id(record) in best_ids:
                    st.success("Masuk tiga prestasi terbaik")
                st.metric("Poin prestasi", f"{record.poin:g}")
                breakdown = record.rincian_poin()
                st.caption(
                    f"Skor dasar {breakdown['skor_dasar']} × penyelenggara "
                    f"{breakdown['faktor_penyelenggara']:g} × kepesertaan "
                    f"{breakdown['faktor_kepesertaan']:g} × jenjang "
                    f"{breakdown['faktor_jenjang']:g}"
                )
                if record.catatan:
                    st.write(record.catatan)
            with action:
                if st.button("Hapus", key=f"delete_achievement_{record.web_id}"):
                    service.delete_achievement(principal, record.web_id)
                    st.rerun()

    st.caption(
        "Poin adalah estimasi internal FutureMate, bukan nilai resmi seleksi perguruan tinggi."
    )
