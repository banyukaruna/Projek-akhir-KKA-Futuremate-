"""Login and student account registration views."""

from __future__ import annotations

import streamlit as st

from web.auth.manager import AuthManager, AuthenticationError
from web.auth.session import SessionManager

MIN_PASSWORD_LENGTH = 8


def _start_session(result: dict) -> None:
    SessionManager.set_session(result["session_token"])
    st.session_state["current_page"] = "dashboard"
    st.session_state.pop("auth_page", None)
    st.rerun()


def _show_login_page() -> None:
    st.title("Masuk ke FutureMate")
    st.markdown("Selamat datang kembali. Silakan masuk ke akun Anda.")

    with st.form("login_form"):
        username = st.text_input("Username", key="login_username")
        password = st.text_input("Password", type="password", key="login_password")
        submitted = st.form_submit_button("Masuk")

    if submitted:
        if not username or not password:
            st.error("Username dan password wajib diisi.")
        else:
            result = AuthManager().authenticate(username, password)
            if result is None:
                st.error("Username atau password salah.")
            else:
                _start_session(result)

    st.caption("Belum memiliki akun?")
    if st.button("Buat akun baru", key="show_register_page"):
        st.session_state["auth_page"] = "register"
        st.rerun()


def _show_registration_page() -> None:
    st.title("Daftar Akun FutureMate")
    st.markdown("Buat akun untuk mulai menggunakan FutureMate.")

    with st.form("registration_form"):
        username = st.text_input("Username", key="daftar_username")
        password = st.text_input("Password", type="password", key="daftar_password")
        confirm_password = st.text_input(
            "Konfirmasi Password", type="password", key="daftar_confirm"
        )
        nama = st.text_input("Nama Lengkap", key="daftar_nama")
        kelas = st.text_input("Kelas", key="daftar_kelas")
        submitted = st.form_submit_button("Daftar")

    if submitted:
        if not username or not password:
            st.error("Username dan password wajib diisi.")
        elif password != confirm_password:
            st.error("Konfirmasi password tidak cocok.")
        elif len(password) < MIN_PASSWORD_LENGTH:
            st.error(f"Password minimal {MIN_PASSWORD_LENGTH} karakter.")
        elif not nama or not kelas:
            st.error("Nama dan kelas wajib diisi.")
        else:
            try:
                result = AuthManager().register_student(
                    username, password, nama, kelas
                )
                _start_session(result)
            except (AuthenticationError, ValueError) as error:
                st.error(str(error))

    st.caption("Sudah memiliki akun?")
    if st.button("Kembali ke masuk", key="show_login_page"):
        st.session_state["auth_page"] = "login"
        st.rerun()


def show_auth_page() -> None:
    """Render a single public authentication page before app navigation."""
    if st.session_state.get("auth_page") == "register":
        _show_registration_page()
    else:
        st.session_state["auth_page"] = "login"
        _show_login_page()


def show_logout_button() -> None:
    """Tampilkan tombol logout di sidebar."""
    if st.sidebar.button("Keluar", key="logout_button"):
        SessionManager.clear_session()
        st.session_state["auth_page"] = "login"
        st.session_state["current_page"] = "dashboard"
        st.rerun()