"""Wrapper notifikasi untuk Streamlit (toast, success, error, info)."""

from __future__ import annotations

try:
    import streamlit as st

    _HAS_STREAMLIT = True
except ImportError:  # pragma: no cover
    _HAS_STREAMLIT = False

    class _FakeSt:
        def toast(self, *args, **kwargs):  # type: ignore[no-untyped-def]
            pass

        def success(self, *args, **kwargs):  # type: ignore[no-untyped-def]
            pass

        def error(self, *args, **kwargs):  # type: ignore[no-untyped-def]
            pass

        def info(self, *args, **kwargs):  # type: ignore[no-untyped-def]
            pass

        def warning(self, *args, **kwargs):  # type: ignore[no-untyped-def]
            pass

    st = _FakeSt()  # type: ignore[assignment, misc]


def toast_success(message: str) -> None:
    if _HAS_STREAMLIT:
        st.toast(message, icon="✅")


def toast_error(message: str) -> None:
    if _HAS_STREAMLIT:
        st.toast(message, icon="❌")


def show_error(message: str) -> None:
    if _HAS_STREAMLIT:
        st.error(message)


def show_success(message: str) -> None:
    if _HAS_STREAMLIT:
        st.success(message)


def show_info(message: str) -> None:
    if _HAS_STREAMLIT:
        st.info(message)


def show_warning(message: str) -> None:
    if _HAS_STREAMLIT:
        st.warning(message)