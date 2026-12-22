"""Streamlit entry point for FutureMate."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Optional

import streamlit as st

# Streamlit may execute the script with only the web/ directory on sys.path.
project_root = str(Path(__file__).resolve().parents[1])
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from web.auth.session import SessionManager
from web.auth.principal import AuthenticatedPrincipal
from web.components.nav import collapse_sidebar, render_sidebar
from web.components.theme import apply_theme_css
from web.components.login import show_auth_page
from web.config import get_database_kind, is_production
from web.db.base import get_engine
from web.use_cases.student_app import PAGE_DATA_SECTIONS, StudentApplicationService
from web.views import dashboard, exploration, grades, portfolio, tasks


PAGE_VIEWS = {
    "dashboard": dashboard.render,
    "tugas_jadwal": tasks.render,
    "nilai": grades.render,
    "minat_bakat": exploration.render,
    "portofolio": portfolio.render,
}


def main() -> None:
    st.set_page_config(
        page_title="FutureMate",
        page_icon="🎓",
        layout="wide",
        initial_sidebar_state="auto",
    )

    get_engine()
    principal: Optional[AuthenticatedPrincipal] = SessionManager.get_principal()

    if principal is None:
        apply_theme_css(st.session_state.get("theme", "dark"))
        show_auth_page()
        return

    current_page = render_sidebar(principal)
    apply_theme_css(st.session_state.get("theme", "dark"))
    service = StudentApplicationService()
    student = service.load_student(
        principal, sections=PAGE_DATA_SECTIONS.get(current_page)
    )
    render_page = PAGE_VIEWS.get(current_page, dashboard.render)
    render_page(principal, student, service)

    collapse_request = st.session_state.pop(
        "collapse_sidebar_after_navigation", None
    )
    if collapse_request is not None:
        collapse_sidebar(collapse_request)

    # Tampilkan informasi debug di development (tidak untuk produksi)
    if not is_production():
        with st.sidebar:
            st.divider()
            st.caption("Mode: Pengembangan Lokal")
            st.caption(f"Database: {get_database_kind()}")


if __name__ == "__main__":
    main()