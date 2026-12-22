"""RIASEC test, results, study-program catalog, favorites, and history."""

from __future__ import annotations

from typing import Optional

import streamlit as st

from services.minat_bakat import (
    DESKRIPSI_TIPE,
    KETERANGAN_INSTRUMEN,
    NAMA_TIPE,
    PERTANYAAN_PER_TIPE,
    SKALA_JAWABAN,
    URUTAN_TIPE,
    rekomendasikan,
    skor_kecocokan,
)
from web.auth.principal import AuthenticatedPrincipal
from web.use_cases.student_app import StudentApplicationService
from web.views.common import page_header, show_major_details


VIEWS = ("Beranda", "Tes RIASEC", "Hasil Tes", "Katalog Jurusan", "Favorit", "Riwayat Tes")


def _show_scores(scores: dict) -> None:
    columns = st.columns(3)
    for index, code in enumerate(URUTAN_TIPE):
        column = columns[index % len(columns)]
        value = float(scores.get(code, 0))
        with column:
            st.markdown(f"**{code} · {NAMA_TIPE[code]}**")
            st.progress(max(0.0, min(value / 100, 1.0)))
            st.caption(f"{value:.1f} / 100")


def _favorite_button(
    principal: AuthenticatedPrincipal,
    service: StudentApplicationService,
    major: dict,
    saved_names: set[str],
    match: Optional[float],
) -> None:
    already_saved = major["nama"] in saved_names
    label = "Hapus dari favorit" if already_saved else "Simpan ke favorit"
    if st.button(label, key=f"favorite_{major['nama']}"):
        service.toggle_favorite(principal, major, match)
        st.rerun()


def _catalog_view(
    principal: AuthenticatedPrincipal,
    murid,
    service: StudentApplicationService,
    catalog: list[dict],
) -> None:
    st.subheader("Katalog program studi")
    st.caption(
        "Cari dari katalog 100 program studi. Persentase kecocokan merupakan "
        "heuristik untuk eksplorasi, bukan prediksi keberhasilan."
    )
    groups = ["Semua bidang"] + list(dict.fromkeys(item["bidang"] for item in catalog))
    search_col, group_col, sort_col = st.columns([2, 1.5, 1.5])
    query = search_col.text_input("Cari nama program studi", key="catalog_search")
    group = group_col.selectbox("Bidang", groups, key="catalog_group")
    sort_by = sort_col.selectbox(
        "Urutkan", ["Nama A–Z", "Kecocokan tertinggi"], key="catalog_sort"
    )
    matches = []
    for major in catalog:
        if query.casefold() not in major["nama"].casefold():
            continue
        if group != "Semua bidang" and major["bidang"] != group:
            continue
        match = (
            skor_kecocokan(murid.profil_minat, major["riasec"])
            if murid.profil_minat
            else None
        )
        matches.append((major, match))
    if sort_by == "Kecocokan tertinggi" and murid.profil_minat:
        matches.sort(key=lambda result: (-result[1], result[0]["nama"].casefold()))
    else:
        matches.sort(key=lambda result: result[0]["nama"].casefold())
    st.caption(f"{len(matches)} program studi ditemukan")

    favorites = {record["nama"] for record in murid.favorite_majors}
    for major, match in matches:
        title = major["nama"]
        if match is not None:
            title += f" · {match:.1f}% cocok"
        with st.expander(title):
            show_major_details(major, match)
            st.markdown("**Profil RIASEC program studi**")
            _show_scores(major["riasec"])
            if murid.profil_minat:
                nearest = sorted(
                    URUTAN_TIPE,
                    key=lambda code: abs(
                        float(murid.profil_minat.get(code, 0))
                        - float(major["riasec"].get(code, 0))
                    ),
                )[:3]
                st.caption(
                    "Dimensi terdekat: "
                    + ", ".join(f"{code} ({NAMA_TIPE[code]})" for code in nearest)
                )
            else:
                st.caption("Kerjakan Tes RIASEC untuk melihat kecocokan profil pribadimu.")
            _favorite_button(principal, service, major, favorites, match)


def _results_view(murid, catalog: list[dict]) -> None:
    if not murid.riasec_history:
        st.info("Belum ada hasil tes. Jawab 60 pertanyaan untuk mendapatkan profil RIASEC.")
        return
    result = murid.riasec_history[-1]
    st.subheader(f"Hasil tes terakhir · {result['tanggal'][:10]}")
    st.markdown("**Tipe minat teratas:** " + " · ".join(result["tiga_teratas"]))
    _show_scores(result["skor"])
    recommendations = result.get("rekomendasi")
    if not recommendations:
        recommendations = [
            {"nama": major["nama"], "bidang": major["bidang"], "kecocokan": score}
            for major, score in rekomendasikan(result["skor"], catalog, 10)
        ]
    st.subheader("Rekomendasi program studi")
    st.caption(
        "Urutan menggunakan kemiripan enam dimensi RIASEC. Gunakan hasil ini "
        "sebagai bahan refleksi, bukan sebagai keputusan otomatis."
    )
    by_name = {major["nama"]: major for major in catalog}
    for recommendation in recommendations[:10]:
        major = by_name.get(recommendation["nama"])
        if major is None:
            st.markdown(
                f"- **{recommendation['nama']}** · {recommendation['bidang']} · "
                f"{recommendation['kecocokan']:.1f}%"
            )
            continue
        with st.expander(
            f"{recommendation['nama']} · {recommendation['kecocokan']:.1f}%"
        ):
            show_major_details(major, recommendation["kecocokan"])


def _test_view(
    principal: AuthenticatedPrincipal,
    murid,
    service: StudentApplicationService,
) -> None:
    if st.session_state.pop("riasec_clear_widgets", False):
        for index in range(60):
            st.session_state.pop(f"riasec_answer_{index}", None)

    selected_type = st.session_state.setdefault("riasec_test_section", 0)
    last_section = len(URUTAN_TIPE) - 1
    section_code = URUTAN_TIPE[selected_type]
    st.markdown(f"**Bagian {selected_type + 1} dari {len(URUTAN_TIPE)}**")
    st.caption(f"{section_code} · {NAMA_TIPE[section_code]}")

    st.info(KETERANGAN_INSTRUMEN)
    st.write(DESKRIPSI_TIPE[URUTAN_TIPE[selected_type]])
    saved_answers = {
        int(index): int(value) for index, value in murid.riasec_answers.items()
    }
    options = list(range(6))
    current_answers = dict(saved_answers)
    section_indexes = range(selected_type * 10, selected_type * 10 + 10)
    for index in section_indexes:
        key = f"riasec_answer_{index}"
        previous = saved_answers.get(index)
        default = previous or 0
        st.session_state.setdefault(key, default)
        selected = st.radio(
            f"{index % 10 + 1}. {PERTANYAAN_PER_TIPE[URUTAN_TIPE[selected_type]][index % 10]}",
            options,
            key=key,
            horizontal=True,
            format_func=lambda value: "—" if value == 0 else str(value),
        )
        if selected == 0:
            current_answers.pop(index, None)
        else:
            current_answers[index] = selected

    answered_count = len(current_answers)
    st.progress(answered_count / 60)
    st.caption(f"{answered_count} dari 60 pertanyaan terjawab · Jawaban tersimpan otomatis.")
    st.caption(
        "Skala: "
        + " · ".join(f"{value} {label}" for value, label in SKALA_JAWABAN.items())
    )
    if current_answers != saved_answers:
        service.save_riasec_answers(principal, current_answers)

    if selected_type == 0:
        if st.button("Selanjutnya", key="riasec_next_section"):
            st.session_state["riasec_test_section"] = selected_type + 1
            st.rerun()
    elif selected_type == last_section:
        if st.button("Sebelumnya", key="riasec_previous_section"):
            st.session_state["riasec_test_section"] = selected_type - 1
            st.rerun()
    else:
        previous_column, next_column = st.columns(2)
        with previous_column:
            if st.button("Sebelumnya", key="riasec_previous_section"):
                st.session_state["riasec_test_section"] = selected_type - 1
                st.rerun()
        with next_column:
            if st.button("Selanjutnya", key="riasec_next_section"):
                st.session_state["riasec_test_section"] = selected_type + 1
                st.rerun()

    if answered_count == 60 and st.button("Selesaikan Tes RIASEC"):
        try:
            service.finish_riasec(principal)
            st.session_state["riasec_clear_widgets"] = True
            st.session_state["riasec_view_pending"] = "Hasil Tes"
            st.success("Tes selesai. Hasil dan rekomendasimu sudah tersimpan.")
            st.rerun()
        except ValueError as error:
            st.error(str(error))


def render(
    principal: AuthenticatedPrincipal,
    murid,
    service: StudentApplicationService,
) -> None:
    page_header(
        "Eksplorasi Minat RIASEC",
        "Kenali aktivitas yang menarik bagimu dan jelajahi pilihan program studi.",
    )
    catalog = service.load_catalog()
    st.session_state.setdefault("riasec_view", "Beranda")
    pending_view = st.session_state.pop("riasec_view_pending", None)
    if pending_view in VIEWS:
        st.session_state["riasec_view"] = pending_view
    view = st.selectbox(
        "Fitur RIASEC",
        VIEWS,
        key="riasec_view",
    )

    if view == "Beranda":
        st.subheader("Profil minatmu")
        if murid.riasec_history:
            latest = murid.riasec_history[-1]
            st.write("Tipe teratas: " + " · ".join(latest["tiga_teratas"]))
            st.caption(f"Tes terakhir: {latest['tanggal'][:10]}")
            _show_scores(latest["skor"])
            recommendations = latest.get("rekomendasi", [])
            if recommendations:
                st.subheader("Tiga rekomendasi teratas")
                for item in recommendations[:3]:
                    st.write(
                        f"- **{item['nama']}** · {item['bidang']} · "
                        f"{item['kecocokan']:.1f}%"
                    )
        else:
            st.info("Kerjakan tes untuk melihat profil dan rekomendasi program studi.")
        st.subheader("Batas penggunaan tes")
        st.warning(KETERANGAN_INSTRUMEN)
        st.caption(
            "Butir FutureMate disusun mandiri dengan acuan kerangka RIASEC. "
            "Diskusikan hasil dengan guru BK."
        )
        if murid.riasec_history:
            st.caption(
                f"{len(murid.riasec_history)} tes tersimpan · "
                f"{len(murid.favorite_majors)} program studi favorit"
            )

    elif view == "Tes RIASEC":
        _test_view(principal, murid, service)

    elif view == "Hasil Tes":
        _results_view(murid, catalog)

    elif view == "Katalog Jurusan":
        _catalog_view(principal, murid, service, catalog)

    elif view == "Favorit":
        st.subheader("Program studi favorit")
        st.caption("Persentase kecocokan disimpan sebagai snapshot dari saat program studi difavoritkan.")
        catalog_by_name = {major["nama"]: major for major in catalog}
        if not murid.favorite_majors:
            st.info("Belum ada program studi favorit.")
        for saved in murid.favorite_majors:
            major = catalog_by_name.get(saved["nama"])
            with st.expander(saved["nama"]):
                detail = saved.get("bidang") or "Bidang belum tersedia"
                if saved.get("kecocokan") is not None:
                    detail += f" · Snapshot kecocokan {saved['kecocokan']:.1f}%"
                st.caption(f"{detail} · {saved['tanggal'][:10]}")
                if major:
                    show_major_details(major, saved.get("kecocokan"))
                if st.button(
                    "Hapus dari favorit", key=f"remove_favorite_{saved['nama']}"
                ):
                    service.toggle_favorite(principal, saved)
                    st.rerun()

    elif view == "Riwayat Tes":
        st.subheader("Riwayat pengerjaan tes")
        if not murid.riasec_history:
            st.info("Belum ada riwayat tes.")
        else:
            selected = st.selectbox(
                "Pilih hasil",
                options=list(range(len(murid.riasec_history))),
                format_func=lambda index: (
                    f"Tes {index + 1} · "
                    f"{murid.riasec_history[index]['tanggal'][:10]}"
                ),
                index=len(murid.riasec_history) - 1,
                key="riasec_history_index",
            )
            record = murid.riasec_history[selected]
            st.markdown("**Tipe utama:** " + " · ".join(record["tiga_teratas"]))
            _show_scores(record["skor"])
            st.subheader("Rekomendasi pada saat tes")
            for recommendation in record.get("rekomendasi", []):
                st.write(
                    f"- **{recommendation['nama']}** · {recommendation['bidang']} · "
                    f"{recommendation['kecocokan']:.1f}%"
                )
