from __future__ import annotations

"""Kartu informasi yang dapat digunakan ulang untuk halaman FutureMate."""

from typing import Optional

try:
    import streamlit as st

    _HAS_STREAMLIT = True
except ImportError:  # pragma: no cover
    _HAS_STREAMLIT = False

    class _FakeSt:
        def __getattr__(self, name):  # type: ignore[no-untyped-def]
            return lambda *args, **kwargs: None

    st = _FakeSt()  # type: ignore[assignment, misc]


def info_card(title: str, value: str, note: str = "") -> None:
    """Tampilkan kartu informasi sederhana."""
    st.markdown(f"### {title}")
    st.markdown(f"**{value}**")
    if note:
        st.caption(note)
    st.divider()


def metric_card(title: str, value: str, delta: Optional[str] = None) -> None:
    """Tampilkan kartu metrik dengan nilai utama dan opsional delta."""
    st.metric(label=title, value=value, delta=delta)