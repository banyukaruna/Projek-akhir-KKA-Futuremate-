"""Navigasi sidebar untuk FutureMate Streamlit."""

from __future__ import annotations

import streamlit as st

from shared.theme_palette import DEFAULT_THEME, THEMES
from web.auth.principal import AuthenticatedPrincipal


NAV_ITEMS = [
    ("🏠", "Dashboard", "dashboard"),
    ("📚", "Tugas & Jadwal", "tugas_jadwal"),
    ("📊", "Nilai Akademik", "nilai"),
    ("🎯", "Tes Minat RIASEC", "minat_bakat"),
    ("📁", "Portofolio", "portofolio"),
]


def collapse_sidebar(request_id: int) -> None:
    """Collapse Streamlit's sidebar after a page navigation."""
    st.html(
        f"""
        <script>
        (() => {{
            const requestId = {request_id};
            const collapseButton = document.querySelector(
                'button[aria-label="Collapse sidebar"], button[title="Collapse sidebar"]'
            );
            if (
                collapseButton
                && collapseButton.dataset.futuremateCollapseRequest !== String(requestId)
            ) {{
                collapseButton.dataset.futuremateCollapseRequest = String(requestId);
                collapseButton.click();
            }}
        }})();
        </script>
        """,
        width="content",
        unsafe_allow_javascript=True,
    )


def render_sidebar(
    principal: AuthenticatedPrincipal,
) -> str:
    """Render sidebar navigasi dan mengembalikan halaman yang dipilih."""
    with st.sidebar:
        st.markdown("## FutureMate")
        st.markdown("*Belajar hari ini, persiapkan masa depan*")
        st.divider()

        st.markdown("### Menu Utama")
        current_page = st.session_state.get("current_page", "dashboard")
        with st.container(key="navigation_items"):
            for icon, label, page_key in NAV_ITEMS:
                selected = current_page == page_key
                if st.button(
                    f"{icon}  {label}",
                    key=f"nav_{page_key}",
                    type="primary" if selected else "secondary",
                ):
                    st.session_state["current_page"] = page_key
                    request_id = (
                        st.session_state.get("sidebar_collapse_request_id", 0) + 1
                    )
                    st.session_state["sidebar_collapse_request_id"] = request_id
                    st.session_state["collapse_sidebar_after_navigation"] = request_id
                    st.rerun()

        st.divider()
        st.markdown("### Tampilan")
        theme_labels = [theme["label"] for theme in THEMES.values()]
        theme_keys_by_label = {
            theme["label"]: key for key, theme in THEMES.items()
        }
        if "theme_label" not in st.session_state:
            current_theme = st.session_state.get("theme", DEFAULT_THEME)
            st.session_state["theme_label"] = THEMES.get(
                current_theme, THEMES[DEFAULT_THEME]
            )["label"]
        theme_label = st.selectbox(
            "Tema",
            theme_labels,
            key="theme_label",
            label_visibility="collapsed",
        )
        st.session_state["theme"] = theme_keys_by_label[theme_label]

        st.divider()
        st.markdown(f"**Login sebagai:** {principal.username}")
        from web.components.login import show_logout_button

        show_logout_button()

    current_page = st.session_state.get("current_page", "dashboard")
    allowed_pages = {"dashboard", *(page_key for _, _, page_key in NAV_ITEMS)}
    if current_page not in allowed_pages:
        current_page = "dashboard"
        st.session_state["current_page"] = current_page
    return current_page