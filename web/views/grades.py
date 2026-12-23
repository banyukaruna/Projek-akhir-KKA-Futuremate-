"""Academic grades and final-average target."""

from __future__ import annotations

import streamlit as st

from exceptions import NilaiTidakValidError
from web.auth.principal import AuthenticatedPrincipal
from web.use_cases.student_app import StudentApplicationService
from web.views.common import page_header


def _apply_pending_form_state() -> None:
    if st.session_state.pop("grade_reset_pending", False):
        st.session_state["grade_semester"] = 1
        st.session_state["grade_subject"] = ""
        st.session_state["grade_score"] = ""
        st.session_state["grade_edit"] = None
    pending = st.session_state.pop("grade_pending_edit", None)
    if pending:
        st.session_state["grade_semester"] = pending["semester"]
        st.session_state["grade_subject"] = pending["mapel"]
        st.session_state["grade_score"] = str(pending["nilai"])
        st.session_state["grade_edit"] = {
            "semester": pending["semester"],
            "mapel": pending["mapel"],
        }
    st.session_state.setdefault("grade_semester", 1)
    st.session_state.setdefault("grade_subject", "")
    st.session_state.setdefault("grade_score", "")
    st.session_state.setdefault("grade_edit", None)
    st.session_state.setdefault("grade_view_semester", 1)


def render(
    principal: AuthenticatedPrincipal,
    murid,
    service: StudentApplicationService,
) -> None:
    _apply_pending_form_state()
    page_header(
        "Nilai Akademik",
        "Catat nilai rapor semester 1 sampai 5, pantau rerata, dan rencanakan target akhir.",
    )

    edit = st.session_state.get("grade_edit")
    st.subheader("Perbarui nilai rapor" if edit else "Input nilai rapor")
    with st.form("grade_form"):
        semester = st.selectbox(
            "Semester",
            options=list(range(1, 6)),
            format_func=lambda value: f"Semester {value}",
            key="grade_semester",
            disabled=edit is not None,
        )
        subject = st.text_input("Mata pelajaran", key="grade_subject")
        raw_score = st.text_input("Nilai (0–100)", key="grade_score")
        with st.container(
            key="grade_form_actions",
            horizontal=True,
            horizontal_alignment="right",
            gap="small",
        ):
            submitted = st.form_submit_button(
                "Simpan perubahan" if edit else "Simpan nilai rapor",
                width="content",
            )
            if edit:
                cancel = st.form_submit_button("Batal edit", width="content")
            else:
                cancel = False

    if cancel:
        st.session_state["grade_reset_pending"] = True
        st.rerun()
    if submitted:
        try:
            if not subject.strip() or not raw_score.strip():
                raise ValueError("Nama mata pelajaran dan nilai wajib diisi.")
            value = float(raw_score.strip().replace(",", "."))
            service.save_grade(
                principal,
                int(semester),
                subject,
                value,
                old_mapel=edit["mapel"] if edit else None,
            )
            st.session_state["grade_reset_pending"] = True
            st.success("Nilai rapor berhasil disimpan.")
            st.rerun()
        except (ValueError, NilaiTidakValidError) as error:
            st.error(str(error))

    semester_averages = [
        {
            "Semester": f"Semester {number}",
            "Rerata": (
                f"{murid.nilai.rata_semester(number):.2f}"
                if murid.nilai.rata_semester(number) is not None
                else "Belum diisi"
            ),
        }
        for number in range(1, 6)
    ]
    current_average = murid.nilai.rata_akhir()
    filled = murid.nilai.semester_terisi()
    metric_left, metric_right = st.columns(2)
    selected_semester = st.session_state["grade_view_semester"]
    average = murid.nilai.rata_semester(selected_semester)
    metric_left.metric(
        f"Rerata Semester {selected_semester}",
        f"{average:.2f}" if average is not None else "Belum ada",
    )
    metric_right.metric(
        "Rerata sementara",
        f"{current_average:.2f}" if filled else "Belum ada",
    )
    st.subheader("Ringkasan lima semester")
    for start in range(0, len(semester_averages), 3):
        semester_columns = st.columns(3)
        for column, semester in zip(
            semester_columns, semester_averages[start : start + 3]
        ):
            column.metric(semester["Semester"], semester["Rerata"])

    st.subheader("Nilai rapor per mata pelajaran")
    st.selectbox(
        "Tampilkan semester",
        options=list(range(1, 6)),
        format_func=lambda value: f"Semester {value}",
        key="grade_view_semester",
    )
    selected_semester = st.session_state["grade_view_semester"]
    scores = murid.nilai.data_semester(selected_semester)
    if not scores:
        st.info(f"Belum ada nilai rapor untuk Semester {selected_semester}.")
    for subject_name, value in sorted(scores.items()):
        st.write(f"**{subject_name}** · {value:.2f}")
        with st.container(
            key=f"grade_actions_{selected_semester}_{subject_name}",
            horizontal=True,
            horizontal_alignment="right",
            gap="small",
        ):
            if st.button(
                "Edit",
                key=f"edit_grade_{selected_semester}_{subject_name}",
                width="content",
            ):
                st.session_state["grade_pending_edit"] = {
                    "semester": selected_semester,
                    "mapel": subject_name,
                    "nilai": value,
                }
                st.rerun()
            if st.button(
                "Hapus",
                key=f"delete_grade_{selected_semester}_{subject_name}",
                width="content",
            ):
                service.delete_grade(principal, selected_semester, subject_name)
                st.rerun()

    st.divider()
    st.subheader("Target rerata akhir")
    st.caption(
        "Tentukan target rerata rapor sampai semester 5. Perhitungan kebutuhan "
        "semester berikutnya tetap menggunakan model nilai FutureMate."
    )
    with st.form("academic_target_form"):
        target_raw = st.text_input(
            "Target rerata akhir",
            value=(
                str(murid.nilai.target_akhir())
                if murid.nilai.target_akhir() is not None
                else ""
            ),
            key="academic_target_value",
        )
        save_target = st.form_submit_button("Simpan target")
    if save_target:
        try:
            if not target_raw.strip():
                raise ValueError("Masukkan target rerata akhir terlebih dahulu.")
            service.save_academic_target(
                principal, float(target_raw.strip().replace(",", "."))
            )
            st.success("Target rerata akhir berhasil disimpan.")
            st.rerun()
        except ValueError as error:
            st.error(str(error))

    target = murid.nilai.target_akhir()
    required = murid.nilai.kebutuhan_semester_berikutnya()
    if target is None:
        st.info("Kamu belum menetapkan target rerata akhir.")
    elif required is None:
        st.info(
            f"Rerata lima semester saat ini: {current_average:.2f}. "
            f"Target akhir: {target:.2f}."
        )
    elif required > 100:
        st.warning(
            f"Target {target:.2f} membutuhkan rerata sekitar {required:.2f} "
            "pada setiap semester tersisa, di atas batas nilai 100."
        )
    elif required < 0:
        st.success(
            f"Target {target:.2f} sudah tercapai berdasarkan data saat ini. "
            "Tetap jaga nilai pada semester berikutnya."
        )
    else:
        st.info(
            f"Semester terisi: {len(filled)}/5. Untuk mencapai target akhir "
            f"{target:.2f}, kamu perlu meraih rerata sekitar {required:.2f} "
            "pada setiap semester tersisa."
        )
