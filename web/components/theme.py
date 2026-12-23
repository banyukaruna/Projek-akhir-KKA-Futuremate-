"""Shared FutureMate palettes rendered with Streamlit CSS."""

from __future__ import annotations

from shared.theme_palette import DEFAULT_THEME, THEMES, get_theme


def apply_theme_css(theme_name: str = DEFAULT_THEME) -> None:
    """Apply the selected shared palette to Streamlit components."""
    import streamlit as st

    theme = get_theme(theme_name)
    accent = theme.get("accent", theme["primary"])
    accent_hover = theme.get("accent_hover", theme["primary_hover"])
    light_component_styles = (
        """
        [data-testid="stAlertContainer"] {
            background-color: var(--fm-surface-alt) !important;
            border: 1px solid var(--fm-border);
            color: var(--fm-text) !important;
        }
        [data-testid="stAlertContainer"] [data-testid="stMarkdownContainer"],
        [data-testid="stAlertContainer"] [data-testid="stAlertTitle"] {
            color: var(--fm-text) !important;
        }
        [data-testid="stDataFrame"] [style*="--gdg-bg-cell"] {
            --gdg-accent-color: var(--fm-primary) !important;
            --gdg-accent-fg: var(--fm-primary-text) !important;
            --gdg-accent-light: var(--fm-primary-soft) !important;
            --gdg-text-dark: var(--fm-text) !important;
            --gdg-text-medium: var(--fm-muted) !important;
            --gdg-text-light: var(--fm-muted) !important;
            --gdg-text-bubble: var(--fm-text) !important;
            --gdg-bg-icon-header: var(--fm-surface-alt) !important;
            --gdg-fg-icon-header: var(--fm-muted) !important;
            --gdg-text-header: var(--fm-text) !important;
            --gdg-text-group-header: var(--fm-text) !important;
            --gdg-bg-group-header: var(--fm-surface-alt) !important;
            --gdg-bg-group-header-hovered: var(--fm-primary-soft) !important;
            --gdg-text-header-selected: var(--fm-text) !important;
            --gdg-bg-cell: var(--fm-surface) !important;
            --gdg-bg-cell-medium: var(--fm-surface-alt) !important;
            --gdg-bg-header: var(--fm-surface-alt) !important;
            --gdg-bg-header-has-focus: var(--fm-primary-soft) !important;
            --gdg-bg-header-hovered: var(--fm-primary-soft) !important;
            --gdg-bg-bubble: var(--fm-primary-soft) !important;
            --gdg-bg-bubble-selected: var(--fm-primary-soft) !important;
            --gdg-bg-search-result: var(--fm-primary-soft) !important;
            --gdg-border-color: var(--fm-border) !important;
            --gdg-horizontal-border-color: var(--fm-border) !important;
            --gdg-drilldown-border: var(--fm-border) !important;
            --gdg-link-color: var(--fm-primary) !important;
        }
        [data-testid="stTable"] {
            background-color: var(--fm-surface);
            color: var(--fm-text);
        }
        [data-testid="stTable"] th {
            background-color: var(--fm-surface-alt) !important;
            border-color: var(--fm-border) !important;
            color: var(--fm-text) !important;
        }
        [data-testid="stTable"] td {
            background-color: var(--fm-surface) !important;
            border-color: var(--fm-border) !important;
            color: var(--fm-text) !important;
        }
        [data-testid="stTable"] tbody tr:nth-child(even) td {
            background-color: var(--fm-surface-alt) !important;
        }
        """
        if theme_name == "light"
        else ""
    )
    css = f"""
    <style>
    :root {{
        color-scheme: {"light" if theme_name == "light" else "dark"};
        --fm-background: {theme["background"]};
        --fm-surface: {theme["surface"]};
        --fm-surface-alt: {theme["surface_alt"]};
        --fm-border: {theme["border"]};
        --fm-primary: {theme["primary"]};
        --fm-primary-hover: {theme["primary_hover"]};
        --fm-primary-soft: {theme["primary_soft"]};
        --fm-primary-text: {theme["primary_text"]};
        --fm-accent: {accent};
        --fm-accent-hover: {accent_hover};
        --fm-text: {theme["text"]};
        --fm-muted: {theme["muted"]};
        --fm-success: {theme["success"]};
        --fm-warning: {theme["warning"]};
        --fm-danger: {theme["danger"]};
        --fm-danger-hover: {theme["danger_hover"]};
    }}
    html, body, .stApp,
    [data-testid="stAppViewContainer"],
    [data-testid="stMain"] {{
        background-color: var(--fm-background);
        color: var(--fm-text);
    }}
    [data-testid="stHeader"] {{
        background-color: var(--fm-background);
    }}
    [data-testid="stSidebar"],
    [data-testid="stSidebar"] > div:first-child {{
        background-color: var(--fm-surface);
    }}
    [data-testid="stMarkdownContainer"],
    [data-testid="stWidgetLabel"],
    [data-testid="stMarkdownContainer"] p,
    [data-testid="stMarkdownContainer"] li {{
        color: var(--fm-text);
    }}
    [data-testid="stCaptionContainer"],
    [data-testid="stMetricLabel"] {{
        color: var(--fm-muted);
    }}
    a {{
        color: var(--fm-accent);
    }}
    a:hover {{
        color: var(--fm-accent-hover);
    }}
    hr {{
        border-color: var(--fm-border);
    }}
    .stButton > button,
    [data-testid="stFormSubmitButton"] button {{
        border-radius: 8px;
        border-color: var(--fm-primary);
        background-color: var(--fm-primary);
        color: var(--fm-primary-text);
    }}
    .stButton > button:hover,
    [data-testid="stFormSubmitButton"] button:hover {{
        border-color: var(--fm-primary-hover);
        background-color: var(--fm-primary-hover);
        color: var(--fm-primary-text);
    }}
    .stButton > button:focus,
    [data-testid="stFormSubmitButton"] button:focus {{
        box-shadow: 0 0 0 2px var(--fm-background), 0 0 0 4px var(--fm-accent);
    }}
    .st-key-navigation_items {{
        align-items: stretch !important;
    }}
    .st-key-navigation_items > [data-testid="stElementContainer"] {{
        width: 100% !important;
    }}
    .st-key-navigation_items .stButton {{
        width: 100%;
    }}
    .st-key-navigation_items .stButton > button {{
        width: 100%;
        justify-content: flex-start;
        text-align: left;
        box-sizing: border-box;
        border-color: var(--fm-border);
    }}
    .st-key-navigation_items [data-testid="stBaseButton-secondary"] {{
        background-color: var(--fm-surface-alt) !important;
        color: var(--fm-text) !important;
    }}
    .st-key-navigation_items [data-testid="stBaseButton-primary"] {{
        border-color: var(--fm-primary) !important;
        background-color: var(--fm-primary-soft) !important;
        color: var(--fm-primary) !important;
    }}
    .st-key-navigation_items .stButton > button:hover {{
        border-color: var(--fm-primary) !important;
        background-color: var(--fm-primary-soft) !important;
        color: var(--fm-primary) !important;
    }}
    input, textarea,
    [data-baseweb="select"] > div,
    [data-baseweb="input"] > div,
    [data-baseweb="textarea"] > div {{
        border-color: var(--fm-border) !important;
        background-color: var(--fm-surface-alt) !important;
        color: var(--fm-text) !important;
    }}
    input, textarea {{
        caret-color: var(--fm-accent);
    }}
    input[role="combobox"] {{
        caret-color: transparent !important;
        cursor: pointer;
    }}
    [data-baseweb="select"] *,
    [data-baseweb="input"] *,
    [data-baseweb="textarea"] * {{
        color: var(--fm-text);
    }}
    [data-baseweb="popover"],
    [role="listbox"],
    [role="option"] {{
        background-color: var(--fm-surface-alt);
        color: var(--fm-text);
    }}
    [role="option"]:hover,
    [aria-selected="true"] {{
        background-color: var(--fm-primary-soft);
    }}
    input[type="checkbox"],
    input[type="radio"] {{
        accent-color: var(--fm-primary);
    }}
    [data-testid="stMetric"] {{
        border: 1px solid var(--fm-border);
        border-radius: 10px;
        background-color: var(--fm-surface);
        padding: 0.8rem 1rem;
    }}
    [data-testid="stMetricValue"] {{
        color: var(--fm-text);
    }}
    [data-testid="stExpander"],
    [data-testid="stTabs"] [role="tab"] {{
        border-color: var(--fm-border);
    }}
    {light_component_styles}
    [data-testid="stAlert"] {{
        border-color: var(--fm-border);
    }}
    .block-container {{
        max-width: 1200px;
        width: 100%;
        box-sizing: border-box;
        padding: 1.5rem 1.25rem 2rem;
    }}
    [data-testid="stMarkdownContainer"],
    [data-testid="stCaptionContainer"] {{
        overflow-wrap: anywhere;
    }}
    [data-testid="stHorizontalBlock"] {{
        align-items: stretch;
    }}
    [class*="st-key-task_actions_"][data-testid="stHorizontalBlock"],
    [class*="st-key-task_actions_"] [data-testid="stHorizontalBlock"],
    [class*="st-key-grade_actions_"][data-testid="stHorizontalBlock"],
    [class*="st-key-grade_actions_"] [data-testid="stHorizontalBlock"],
    .st-key-grade_form_actions[data-testid="stHorizontalBlock"],
    .st-key-grade_form_actions [data-testid="stHorizontalBlock"] {{
        flex-direction: row !important;
        flex-wrap: nowrap !important;
        justify-content: flex-end !important;
        gap: 0.375rem !important;
    }}
    .st-key-riasec_section_navigation[data-testid="stHorizontalBlock"],
    .st-key-riasec_section_navigation [data-testid="stHorizontalBlock"] {{
        flex-direction: row !important;
        flex-wrap: nowrap !important;
        justify-content: space-between !important;
        gap: 0.5rem !important;
    }}
    .st-key-riasec_section_navigation [data-testid="stButton"] button {{
        width: max-content !important;
        min-width: max-content !important;
        white-space: nowrap !important;
    }}
    @media (min-width: 641px) and (max-width: 1024px) {{
        [data-testid="stHorizontalBlock"] {{
            flex-wrap: wrap;
            gap: 0.75rem;
        }}
        [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {{
            flex: 1 1 calc(50% - 0.75rem) !important;
            min-width: calc(50% - 0.75rem) !important;
        }}
    }}
    @media (max-width: 640px) {{
        .block-container {{
            padding: 0.875rem 0.75rem 1.5rem;
        }}
        [data-testid="stHorizontalBlock"] {{
            flex-direction: column !important;
            gap: 0.5rem;
        }}
        [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {{
            width: 100% !important;
            min-width: 100% !important;
        }}
        h1 {{
            font-size: clamp(1.7rem, 7vw, 2.1rem);
        }}
        h2 {{
            font-size: clamp(1.35rem, 5vw, 1.7rem);
        }}
        input, textarea {{
            font-size: 16px !important;
            min-height: 2.75rem;
        }}
        .stButton > button {{
            min-height: 2.75rem;
            white-space: normal;
        }}
        [data-testid="stFormSubmitButton"] button {{
            min-height: 2.75rem;
            width: 100%;
            white-space: normal;
        }}
        [data-testid="stRadio"] [role="radiogroup"] {{
            flex-wrap: wrap;
            gap: 0.25rem 0.75rem;
        }}
        [data-testid="stRadio"] [role="radiogroup"] label {{
            min-height: 2.75rem;
        }}
    }}
    </style>
    """
    st.markdown(css, unsafe_allow_html=True)
