"""Authenticated smoke tests for every primary Streamlit feature view."""

from __future__ import annotations

import unittest
from datetime import date, timedelta
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool
from streamlit.testing.v1 import AppTest

from models.portofolio import PrestasiAkademik
from shared.theme_palette import THEMES
from web.auth.manager import AuthManager
from web.db.base import Base, configure_engine
from web.use_cases.student_app import StudentApplicationService


def _contrast_ratio(foreground: str, background: str) -> float:
    def luminance(color: str) -> float:
        channels = [int(color[index : index + 2], 16) / 255 for index in (1, 3, 5)]
        linear = [
            channel / 12.92
            if channel <= 0.04045
            else ((channel + 0.055) / 1.055) ** 2.4
            for channel in channels
        ]
        return sum(
            channel * weight
            for channel, weight in zip(linear, (0.2126, 0.7152, 0.0722))
        )

    lighter, darker = sorted(
        (luminance(foreground), luminance(background)), reverse=True
    )
    return (lighter + 0.05) / (darker + 0.05)


class StreamlitViewSmokeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        configure_engine(self.engine)
        Base.metadata.create_all(self.engine)
        registration = AuthManager().register_student(
            "view-smoke-student", "password-a1", "Siswa", "XI-1"
        )
        self.principal = registration["principal"]
        app_path = Path(__file__).resolve().parents[1] / "web" / "app.py"
        self.app = AppTest.from_file(str(app_path), default_timeout=30)
        self.app.session_state["session_token"] = registration["session_token"]

    def tearDown(self) -> None:
        configure_engine(None)

    def test_logged_out_user_sees_login_without_app_navigation(self):
        app_path = Path(__file__).resolve().parents[1] / "web" / "app.py"
        app = AppTest.from_file(str(app_path), default_timeout=30).run()

        self.assertEqual([], list(app.exception))
        self.assertEqual("Masuk ke FutureMate", app.title[0].value)
        self.assertEqual([], list(app.sidebar.button))
        self.assertEqual(
            ["Masuk", "Buat akun baru"], [button.label for button in app.button]
        )

        app.button[1].click().run()
        self.assertEqual([], list(app.exception))
        self.assertEqual("Daftar Akun FutureMate", app.title[0].value)
        self.assertEqual([], list(app.sidebar.button))
        self.assertEqual(["Daftar", "Kembali ke masuk"], [button.label for button in app.button])

        for field, value in zip(
            app.text_input,
            (
                "registration-flow-user",
                "password-a1",
                "password-a1",
                "Siswa Uji",
                "XI-1",
            ),
        ):
            field.set_value(value)
        app.button[0].click().run()

        self.assertEqual([], list(app.exception))
        self.assertTrue(app.session_state["session_token"])
        self.assertEqual(
            5,
            sum(
                button.label.startswith(("🏠", "📚", "📊", "🎯", "📁", "🎓"))
                for button in app.sidebar.button
            ),
        )

    def test_all_primary_pages_render_for_an_authenticated_student(self):
        for page in (
            "dashboard",
            "tugas_jadwal",
            "nilai",
            "minat_bakat",
            "portofolio",
        ):
            with self.subTest(page=page):
                self.app.session_state["current_page"] = page
                self.app.run()
                self.assertEqual([], list(self.app.exception))
                self.assertTrue(
                    any(
                        "Belajar hari ini, persiapkan masa depan" in element.value
                        for element in self.app.markdown
                    )
                )
                navigation = [
                    button.label
                    for button in self.app.sidebar.button
                    if button.label.startswith(("🏠", "📚", "📊", "🎯", "📁", "🎓"))
                ]
                self.assertEqual(5, len(navigation))
                self.assertFalse(any("Target Masa Depan" in label for label in navigation))

    def test_finishing_riasec_navigates_to_results_without_widget_state_error(self):
        service = StudentApplicationService()
        service.save_riasec_answers(
            self.principal, {index: 4 for index in range(60)}
        )
        self.app.session_state["current_page"] = "minat_bakat"
        self.app.session_state["riasec_view"] = "Tes RIASEC"
        self.app.run()

        finish_button = next(
            button
            for button in self.app.button
            if button.label == "Selesaikan Tes RIASEC"
        )
        finish_button.click().run()

        self.assertEqual([], list(self.app.exception))
        self.assertEqual("Hasil Tes", self.app.session_state["riasec_view"])

    def test_riasec_test_uses_previous_and_next_section_buttons(self):
        self.app.session_state["current_page"] = "minat_bakat"
        self.app.session_state["riasec_view"] = "Tes RIASEC"
        self.app.run()

        self.assertEqual([], list(self.app.exception))
        self.assertEqual(0, self.app.session_state["riasec_test_section"])
        self.assertFalse(any(box.label == "Bagian tes" for box in self.app.selectbox))
        button_labels = [button.label for button in self.app.button]
        self.assertIn("Selanjutnya", button_labels)
        self.assertNotIn("Sebelumnya", button_labels)
        self.assertIn(
            ".st-key-riasec_section_navigation[data-testid=\"stHorizontalBlock\"]",
            "\n".join(element.value for element in self.app.markdown),
        )
        self.assertIn(
            "justify-content: space-between !important;",
            "\n".join(element.value for element in self.app.markdown),
        )
        self.assertIn(
            "width: max-content !important;",
            "\n".join(element.value for element in self.app.markdown),
        )

        next_button = next(
            button for button in self.app.button if button.label == "Selanjutnya"
        )
        next_button.click().run()
        self.assertEqual([], list(self.app.exception))
        self.assertEqual(1, self.app.session_state["riasec_test_section"])
        button_labels = [button.label for button in self.app.button]
        self.assertIn("Sebelumnya", button_labels)
        self.assertIn("Selanjutnya", button_labels)

        previous_button = next(
            button for button in self.app.button if button.label == "Sebelumnya"
        )
        previous_button.click().run()
        self.assertEqual([], list(self.app.exception))
        self.assertEqual(0, self.app.session_state["riasec_test_section"])
        button_labels = [button.label for button in self.app.button]
        self.assertIn("Selanjutnya", button_labels)
        self.assertNotIn("Sebelumnya", button_labels)

        self.app.session_state["riasec_test_section"] = 5
        self.app.run()
        self.assertEqual([], list(self.app.exception))
        button_labels = [button.label for button in self.app.button]
        self.assertIn("Sebelumnya", button_labels)
        self.assertNotIn("Selanjutnya", button_labels)

    def test_task_and_schedule_titles_are_clean_and_status_is_pending(self):
        service = StudentApplicationService()
        service.add_item(
            self.principal,
            "Tugas",
            "**Push up",
            "PJOK **",
            date.today() + timedelta(days=1),
            60,
            "Sedang",
        )
        service.generate_schedule(
            self.principal,
            {
                "hari": list(range(7)),
                "mulai": "16:00",
                "selesai": "18:00",
            },
        )
        self.app.session_state["current_page"] = "tugas_jadwal"
        self.app.run()

        self.assertEqual([], list(self.app.exception))
        rendered_markdown = "\n".join(
            element.value for element in self.app.markdown
        )
        rendered_captions = "\n".join(
            element.value for element in self.app.caption
        )
        self.assertGreaterEqual(rendered_markdown.count("**Push up · PJOK**"), 2)
        self.assertNotIn("**Push up · PJOK **", rendered_markdown)
        self.assertIn("Belum selesai", rendered_captions)
        self.assertIn(
            '[class*="st-key-task_actions_"] [data-testid="stHorizontalBlock"]',
            rendered_markdown,
        )
        button_labels = [button.label for button in self.app.button]
        self.assertIn("Selesai", button_labels)
        self.assertIn("Hapus", button_labels)

    def test_task_schedule_has_one_combined_save_and_generate_button(self):
        self.app.session_state["current_page"] = "tugas_jadwal"
        self.app.run()

        self.assertEqual([], list(self.app.exception))
        button_labels = [button.label for button in self.app.button]
        self.assertIn("Simpan & buat jadwal", button_labels)
        self.assertNotIn("Simpan preferensi", button_labels)
        self.assertNotIn("Simpan preferensi & buat jadwal", button_labels)

    def test_grade_edit_and_delete_actions_render_in_a_responsive_row(self):
        service = StudentApplicationService()
        service.save_grade(self.principal, 1, "Matematika", 95)
        self.app.session_state["current_page"] = "nilai"
        self.app.run()

        self.assertEqual([], list(self.app.exception))
        button_labels = [button.label for button in self.app.button]
        self.assertIn("Edit", button_labels)
        self.assertIn("Hapus", button_labels)
        rendered_markdown = "\n".join(
            element.value for element in self.app.markdown
        )
        self.assertIn(
            '[class*="st-key-grade_actions_"] [data-testid="stHorizontalBlock"]',
            rendered_markdown,
        )
        self.assertIn("justify-content: flex-end !important;", rendered_markdown)

    def test_grade_form_actions_render_as_a_right_aligned_pair_when_editing(self):
        service = StudentApplicationService()
        service.save_grade(self.principal, 1, "Matematika", 95)
        self.app.session_state["current_page"] = "nilai"
        self.app.session_state["grade_pending_edit"] = {
            "semester": 1,
            "mapel": "Matematika",
            "nilai": 95,
        }
        self.app.run()

        self.assertEqual([], list(self.app.exception))
        button_labels = [button.label for button in self.app.button]
        self.assertIn("Simpan perubahan", button_labels)
        self.assertIn("Batal edit", button_labels)
        rendered_markdown = "\n".join(
            element.value for element in self.app.markdown
        )
        self.assertIn(
            '.st-key-grade_form_actions[data-testid="stHorizontalBlock"]',
            rendered_markdown,
        )
        self.assertIn("justify-content: flex-end !important;", rendered_markdown)

    def test_dashboard_matches_desktop_agenda_completion_flow(self):
        service = StudentApplicationService()
        service.add_item(
            self.principal,
            "Tugas",
            "Latihan aljabar",
            "Matematika",
            date.today() + timedelta(days=2),
            60,
            "Sedang",
        )
        service.add_achievement(
            self.principal,
            PrestasiAkademik(
                "Olimpiade Matematika",
                "Nasional",
                "Juara 1",
            ),
        )

        self.app.run()

        self.assertEqual([], list(self.app.exception))
        self.assertEqual(1, len(self.app.checkbox))
        self.app.checkbox[0].set_value(True).run()
        self.assertEqual([], list(self.app.exception))
        self.assertTrue(service.load_student(self.principal).items[0].selesai)

    def test_dashboard_progress_matches_percentage_and_agenda_title_is_clean(self):
        service = StudentApplicationService()
        item_ids = [
            service.add_item(
                self.principal,
                "Tugas",
                title,
                "Biologi",
                date.today() + timedelta(days=index + 1),
                60,
                "Sedang",
            )
            for index, title in enumerate(
                ("Tugas pertama", "Tugas kedua", "**Review materi **")
            )
        ]
        service.complete_item(self.principal, item_ids[0])
        service.complete_item(self.principal, item_ids[1])

        self.app.run()

        self.assertEqual([], list(self.app.exception))
        self.assertEqual(1, len(self.app.progress))
        self.assertEqual(67, self.app.progress[0].value)
        self.assertIn("67%", "\n".join(element.value for element in self.app.metric))
        rendered_markdown = "\n".join(
            element.value for element in self.app.markdown
        )
        self.assertIn("**Review materi**", rendered_markdown)
        self.assertNotIn("**Review materi **", rendered_markdown)
        self.assertNotIn(
            '[data-testid="stProgress"] > div > div',
            rendered_markdown,
        )

    def test_sidebar_theme_selector_matches_shared_gui_palettes(self):
        self.app.run()

        self.assertIn(
            "### Tema",
            "\n".join(element.value for element in self.app.markdown),
        )
        theme_selector = next(
            widget for widget in self.app.selectbox if widget.label == "Tema"
        )
        expected_labels = [theme["label"] for theme in THEMES.values()]
        self.assertEqual(expected_labels, theme_selector.options)

        theme_selector.select("Malam Kosmik").run()

        self.assertEqual("midnight", self.app.session_state["theme"])

    def test_bright_theme_colors_meet_contrast_and_tables_use_light_surfaces(self):
        light_theme = THEMES["light"]
        text_colors = ("text", "muted", "primary", "success", "warning", "danger")
        surfaces = ("background", "surface", "surface_alt", "primary_soft")
        for foreground in text_colors:
            for background in surfaces:
                with self.subTest(foreground=foreground, background=background):
                    self.assertGreaterEqual(
                        _contrast_ratio(
                            light_theme[foreground], light_theme[background]
                        ),
                        4.5,
                    )

        for background in ("background", "surface", "surface_alt"):
            with self.subTest(border_background=background):
                self.assertGreaterEqual(
                    _contrast_ratio(light_theme["border"], light_theme[background]),
                    3.0,
                )
        self.assertGreaterEqual(
            _contrast_ratio(light_theme["primary_text"], light_theme["primary"]),
            4.5,
        )
        self.assertGreaterEqual(
            _contrast_ratio(
                light_theme["primary_text"], light_theme["primary_hover"]
            ),
            4.5,
        )
        self.app.run()
        dark_theme_markdown = "\n".join(
            element.value for element in self.app.markdown
        )
        self.assertNotIn("--gdg-bg-cell: var(--fm-surface)", dark_theme_markdown)
        theme_selector = next(
            widget for widget in self.app.selectbox if widget.label == "Tema"
        )
        theme_selector.select(light_theme["label"]).run()
        rendered_markdown = "\n".join(element.value for element in self.app.markdown)
        self.assertIn('[data-testid="stAlertContainer"]', rendered_markdown)
        self.assertIn(
            "background-color: var(--fm-surface-alt) !important;",
            rendered_markdown,
        )
        self.assertIn("--gdg-bg-cell: var(--fm-surface)", rendered_markdown)
        self.assertIn(
            '[data-testid="stTable"] tbody tr:nth-child(even) td',
            rendered_markdown,
        )

    def test_sidebar_navigation_reissues_collapse_request_after_each_page_choice(self):
        self.app.run()

        for label, page_key, expected_request_id in (
            ("📚  Tugas & Jadwal", "tugas_jadwal", 1),
            ("📊  Nilai Akademik", "nilai", 2),
        ):
            navigation_button = next(
                button
                for button in self.app.sidebar.button
                if button.label == label
            )
            navigation_button.click().run()

            self.assertEqual([], list(self.app.exception))
            self.assertEqual(page_key, self.app.session_state["current_page"])
            self.assertEqual(
                expected_request_id,
                self.app.session_state["sidebar_collapse_request_id"],
            )
            self.assertNotIn(
                "collapse_sidebar_after_navigation", self.app.session_state
            )


if __name__ == "__main__":
    unittest.main()
