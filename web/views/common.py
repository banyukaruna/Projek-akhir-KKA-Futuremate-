"""Small presentation helpers shared by Streamlit views."""

from __future__ import annotations

from typing import Optional

import streamlit as st

from services.minat_bakat import NAMA_TIPE


def page_header(title: str, description: str) -> None:
    st.title(title)
    st.caption(description)


def show_major_details(major: dict, match: Optional[float] = None) -> None:
    st.markdown(f"**{major['nama']}** · {major['bidang']}")
    if match is not None:
        st.caption(f"Kecocokan RIASEC heuristik: {match:.1f}%")
    st.write(major.get("deskripsi", "Deskripsi belum tersedia."))
    if major.get("mata_kuliah"):
        st.markdown(f"**Contoh mata kuliah:** {major['mata_kuliah']}")
    careers = major.get("karier", [])
    if careers:
        st.markdown("**Contoh karier:** " + ", ".join(careers))


def riasec_type_label(code: str) -> str:
    return f"{code} · {NAMA_TIPE[code]}"
