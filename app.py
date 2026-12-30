"""Claim.io — Corporate Travel & Field Expense Workspace Web UI (imports core logic from budget_daily.py)."""

import base64
import csv
import hashlib
import html
import io
import json
import os
import urllib.error
import urllib.request
from datetime import datetime, timedelta

import pandas as pd
import streamlit as st

try:
    import plotly.graph_objects as go
    HAS_PLOTLY = True
except ImportError:
    go = None
    HAS_PLOTLY = False

import budget_daily as bd

st.set_page_config(
    page_title="Claim.io — Travel & Expense Workspace",
    page_icon="💼",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --- Demo Admin & Seed Configuration ---

DEMO_COMPANY_NAME = "Apex Corp"
DEMO_ADMIN_NAME = "Admin"
DEMO_ADMIN_USERNAME = "demo_admin"
DEMO_ADMIN_EMAIL = "admin@claimio.demo"
DEMO_ADMIN_PASSWORD = "Admin@1234"
DEMO_EMPLOYEE_PASSWORD = "User@1234"

EMPLOYEE_MONTHLY_CAP = 5000.0
FEEDBACK_FILE = os.path.join(bd.BASE_DIR, "feedback.json")
FEEDBACK_CSV_FILE = os.path.join(bd.BASE_DIR, "feedback_nps.csv")
REGISTERED_USERS_CSV_FILE = os.path.join(bd.BASE_DIR, "registered_users.csv")
VISITORS_CSV_FILE = os.path.join(bd.BASE_DIR, "visitors.csv")
USER_ACTIVITY_CSV_FILE = os.path.join(bd.BASE_DIR, "user_activity.csv")

# --- Design Tokens (Always-Dark Deep Pine & Slate Theme — Immune to Light/Dark Mode Toggle) ---

SIDEBAR_BG = "#071316"
SIDEBAR_CARD = "#0E2024"
SIDEBAR_ACTIVE = "#16363B"
SIDEBAR_BORDER = "#1E3A40"

CANVAS_BG = "#0B1114"
CARD_BG = "#121C20"
INPUT_BG = "#18252B"
HEADER_BG = "#162228"
CARD_BORDER = "#24363E"
INPUT_BORDER = "#2F4550"

TEXT_DARK = "#F1F5F4"      # Primary light text on dark surfaces
TEXT_MUTED = "#94A7A4"     # Secondary muted text on dark surfaces

MINT = "#5EEAD4"
MINT_DARK = "#064E3B"
HERO_START = "#062E2B"
HERO_END = "#0F766E"
TEAL_LINE = "#2DD4BF"

AMBER_BG = "#2D210B"
AMBER_INK = "#FBBF24"
BLUE_BG = "#10253E"
BLUE_INK = "#60A5FA"
LAVENDER_BG = "#23193B"
LAVENDER_INK = "#A78BFA"
MINT_SOFT = "#0C332B"
RED_BG = "#361418"
RED_INK = "#F87171"

CLAIMIO_LOGO_SVG = (
    '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">'
    '<rect x="3" y="4" width="18" height="16" rx="4" stroke="#071316" stroke-width="2.2"/>'
    '<path d="M8 12.2L10.8 15L16.2 9.4" stroke="#071316" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>'
    '</svg>'
)
WORKSPACE_SVG = (
    '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">'
    '<path d="M4 21V5C4 3.89543 4.89543 3 6 3H14C15.1046 3 16 3.89543 16 5V21" stroke="#5EEAD4" stroke-width="2"/>'
    '<path d="M16 9H19C19.5523 9 20 9.44772 20 10V21" stroke="#5EEAD4" stroke-width="2"/>'
    '<path d="M2 21H22" stroke="#5EEAD4" stroke-width="2" stroke-linecap="round"/>'
    '</svg>'
)


def inject_theme_css():
    st.markdown(f"""
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@500;600&display=swap');

        :root {{
            --bd-canvas: {CANVAS_BG};
            --bd-card: {CARD_BG};
            --bd-input: {INPUT_BG};
            --bd-header: {HEADER_BG};
            --bd-border: {CARD_BORDER};
            --bd-input-border: {INPUT_BORDER};
            --bd-text: {TEXT_DARK};
            --bd-muted: {TEXT_MUTED};
            --bd-accent: {HERO_END};
            --bd-accent-bright: {TEAL_LINE};
            --bd-accent-hover: #14B8A6;
        }}

        html, body, [class*="css"] {{
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
        }}

        /* --- Global Dark Canvas (Locked Dark in Both Light & Dark Browser/Streamlit Modes) --- */
        .stApp,
        [data-testid="stAppViewContainer"],
        [data-testid="stMain"],
        [data-testid="stHeader"] {{
            background-color: var(--bd-canvas) !important;
            color: var(--bd-text) !important;
        }}
        header[data-testid="stHeader"] {{
            height: 0.45rem;
            background: transparent !important;
        }}
        [data-testid="stToolbar"],
        .stDeployButton,
        #MainMenu,
        footer {{
            visibility: hidden !important;
            display: none !important;
        }}
        .block-container {{
            max-width: 1280px;
            padding-top: 1.05rem !important;
            padding-bottom: 4.5rem !important;
            padding-left: 2rem !important;
            padding-right: 2rem !important;
        }}

        /* --- Deep Pine Sidebar --- */
        section[data-testid="stSidebar"] {{
            background-color: {SIDEBAR_BG} !important;
            border-right: 1px solid {SIDEBAR_BORDER} !important;
        }}
        section[data-testid="stSidebar"] > div:first-child {{
            padding-top: 1.15rem;
            padding-left: 0.9rem;
            padding-right: 0.9rem;
        }}
        .sb-brand {{
            display: flex;
            align-items: center;
            gap: 0.7rem;
            padding: 0.25rem 0.2rem 1.05rem 0.2rem;
        }}
        .sb-logo {{
            width: 38px;
            height: 38px;
            border-radius: 10px;
            background: {MINT};
            color: {SIDEBAR_BG} !important;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            font-size: 1.15rem;
            font-weight: 800;
            box-shadow: 0 4px 12px rgba(94, 234, 212, 0.2);
            flex-shrink: 0;
        }}
        .sb-title {{
            font-size: 1.08rem;
            font-weight: 800;
            letter-spacing: -0.02em;
            line-height: 1.15;
            color: #FFFFFF !important;
        }}
        .sb-title span {{
            font-weight: 500;
            color: {MINT} !important;
        }}
        .sb-sub {{
            font-size: 0.74rem;
            color: #8CA6A2 !important;
            margin-top: 1px;
        }}
        .sb-workspace {{
            background: {SIDEBAR_CARD};
            border: 1px solid {SIDEBAR_BORDER};
            border-radius: 12px;
            padding: 0.72rem 0.85rem;
            margin-bottom: 1.15rem;
            display: flex;
            align-items: center;
            gap: 0.65rem;
        }}
        .sb-ws-icon {{
            width: 30px;
            height: 30px;
            border-radius: 8px;
            background: #16363B;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            font-size: 0.9rem;
            flex-shrink: 0;
        }}
        .sb-ws-label {{
            font-size: 0.62rem;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            color: #7D9894 !important;
            font-weight: 600;
        }}
        .sb-ws-name {{
            font-size: 0.88rem;
            font-weight: 700;
            color: #FFFFFF !important;
            line-height: 1.2;
        }}
        .sb-section-lbl {{
            font-size: 0.64rem;
            letter-spacing: 0.09em;
            text-transform: uppercase;
            color: #7D9894 !important;
            font-weight: 700;
            padding: 0 0.35rem;
            margin-bottom: 0.45rem;
        }}

        /* Sidebar Navigation Buttons (Explicitly Bright Text on Dark BG) */
        section[data-testid="stSidebar"] .stButton > button {{
            background-color: transparent !important;
            border: 1px solid transparent !important;
            color: #D1E2DF !important;
            border-radius: 10px !important;
            justify-content: flex-start !important;
            text-align: left !important;
            font-size: 0.86rem !important;
            font-weight: 500 !important;
            padding: 0.56rem 0.8rem !important;
            margin-bottom: 0.15rem !important;
        }}
        section[data-testid="stSidebar"] .stButton > button p,
        section[data-testid="stSidebar"] .stButton > button span,
        section[data-testid="stSidebar"] .stButton > button div {{
            color: #D1E2DF !important;
        }}
        section[data-testid="stSidebar"] .stButton > button:hover {{
            background-color: rgba(255, 255, 255, 0.08) !important;
            border-color: {SIDEBAR_BORDER} !important;
            color: #FFFFFF !important;
        }}
        section[data-testid="stSidebar"] .stButton > button:hover p,
        section[data-testid="stSidebar"] .stButton > button:hover span {{
            color: #FFFFFF !important;
        }}
        section[data-testid="stSidebar"] .stButton > button[kind="primary"] {{
            background-color: {SIDEBAR_ACTIVE} !important;
            border: 1px solid #2A5E63 !important;
            color: #FFFFFF !important;
            font-weight: 600 !important;
        }}
        section[data-testid="stSidebar"] .stButton > button[kind="primary"] p,
        section[data-testid="stSidebar"] .stButton > button[kind="primary"] span {{
            color: #FFFFFF !important;
        }}

        .sb-help-card {{
            background: {SIDEBAR_CARD};
            border: 1px solid {SIDEBAR_BORDER};
            border-radius: 14px;
            padding: 0.95rem;
            margin-top: 1.6rem;
        }}
        .sb-help-title {{
            font-size: 0.84rem;
            font-weight: 700;
            color: #FFFFFF !important;
            margin: 0.35rem 0 0.2rem 0;
        }}
        .sb-help-text {{
            font-size: 0.74rem;
            color: #9BB3AF !important;
            line-height: 1.4;
            margin: 0;
        }}
        .sb-user {{
            display: flex;
            align-items: center;
            gap: 0.65rem;
            border-top: 1px solid {SIDEBAR_BORDER};
            margin-top: 1rem;
            padding-top: 0.85rem;
            margin-bottom: 0.6rem;
        }}
        .sb-avatar {{
            width: 34px;
            height: 34px;
            border-radius: 999px;
            background: #16363B;
            border: 1px solid #2A5E63;
            color: {MINT} !important;
            font-size: 0.76rem;
            font-weight: 700;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            flex-shrink: 0;
        }}
        .sb-user-name {{
            font-size: 0.84rem;
            font-weight: 700;
            color: #FFFFFF !important;
            line-height: 1.15;
        }}
        .sb-user-role {{
            font-size: 0.71rem;
            color: #9BB3AF !important;
        }}

        /* --- Topbar --- */
        .topbar-crumb {{
            font-size: 0.92rem;
            color: var(--bd-muted);
            padding-top: 0.48rem;
        }}
        .topbar-crumb strong {{
            color: var(--bd-text);
            font-weight: 700;
        }}
        .topbar-date {{
            display: inline-flex;
            align-items: center;
            gap: 0.4rem;
            font-size: 0.82rem;
            font-weight: 500;
            color: var(--bd-muted);
            padding-top: 0.5rem;
            white-space: nowrap;
        }}
        .topbar-avatar {{
            width: 32px;
            height: 32px;
            border-radius: 999px;
            background: {SIDEBAR_ACTIVE};
            border: 1px solid #2A5E63;
            color: {MINT};
            font-size: 0.74rem;
            font-weight: 700;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            margin-top: 0.25rem;
        }}
        .topbar-divider {{
            border-top: 1px solid var(--bd-border);
            margin: 0.55rem 0 1.05rem 0;
        }}

        /* --- Status Strip & Hero Banner --- */
        .status-strip {{
            background: var(--bd-card);
            border: 1px solid var(--bd-border);
            border-radius: 12px;
            padding: 0.68rem 1.05rem;
            font-size: 0.84rem;
            color: var(--bd-text);
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-bottom: 1.05rem;
        }}
        .hero-box {{
            background: linear-gradient(125deg, {HERO_START} 0%, {HERO_END} 65%, #0D6B62 100%);
            border: 1px solid #1C5B54;
            border-radius: 18px;
            padding: 1.85rem 2.1rem;
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 1.5rem;
            margin-bottom: 1.15rem;
            box-shadow: 0 10px 26px rgba(0, 0, 0, 0.35);
        }}
        .hero-eyebrow {{
            font-size: 0.7rem;
            font-weight: 700;
            letter-spacing: 0.09em;
            text-transform: uppercase;
            color: {MINT};
            margin-bottom: 0.45rem;
        }}
        .hero-greeting {{
            font-size: 2.05rem;
            font-weight: 800;
            color: #FFFFFF;
            letter-spacing: -0.025em;
            line-height: 1.15;
            margin: 0;
        }}
        .hero-sub {{
            font-size: 0.92rem;
            color: rgba(255, 255, 255, 0.86);
            margin: 0.4rem 0 1.2rem 0;
        }}
        .hero-btn-ghost {{
            display: inline-flex;
            align-items: center;
            gap: 0.5rem;
            background: rgba(7, 19, 22, 0.65);
            border: 1px solid rgba(94, 234, 212, 0.45);
            color: #FFFFFF;
            font-size: 0.84rem;
            font-weight: 700;
            padding: 0.58rem 1.15rem;
            border-radius: 10px;
            text-decoration: none;
        }}
        .hero-glass {{
            min-width: 265px;
            background: rgba(7, 19, 22, 0.38);
            border: 1px solid rgba(255, 255, 255, 0.18);
            border-radius: 14px;
            padding: 1.15rem 1.25rem;
            backdrop-filter: blur(8px);
        }}
        .hg-label {{
            font-size: 0.66rem;
            font-weight: 700;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            color: rgba(255, 255, 255, 0.8);
        }}
        .hg-pct {{
            font-size: 2.15rem;
            font-weight: 800;
            color: #FFFFFF;
            line-height: 1.15;
            margin: 0.25rem 0 0.75rem 0;
        }}
        .hg-pct span {{
            font-size: 1.1rem;
            font-weight: 600;
            opacity: 0.82;
            margin-left: 2px;
        }}
        .hg-track {{
            width: 100%;
            height: 6px;
            background: rgba(255, 255, 255, 0.18);
            border-radius: 999px;
            overflow: hidden;
            margin-bottom: 0.65rem;
        }}
        .hg-fill {{
            height: 100%;
            background: {MINT};
            border-radius: 999px;
        }}
        .hg-meta {{
            font-size: 0.75rem;
            color: rgba(255, 255, 255, 0.85);
        }}

        /* --- KPI Cards & Panels --- */
        .kpi-card {{
            background: var(--bd-card);
            border: 1px solid var(--bd-border);
            border-radius: 14px;
            padding: 1.15rem 1.2rem;
            height: 100%;
        }}
        .kpi-top {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-bottom: 0.75rem;
        }}
        .kpi-label {{ font-size: 0.82rem; font-weight: 500; color: var(--bd-muted); }}
        .kpi-icon {{
            width: 30px;
            height: 30px;
            border-radius: 8px;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            font-size: 0.92rem;
        }}
        .kpi-val {{
            font-size: 1.75rem;
            font-weight: 800;
            letter-spacing: -0.025em;
            color: var(--bd-text);
            line-height: 1.15;
            margin-bottom: 0.3rem;
        }}
        .kpi-sub {{ font-size: 0.75rem; color: var(--bd-muted); }}
        .panel-card {{
            background: var(--bd-card);
            border: 1px solid var(--bd-border);
            border-radius: 16px;
            padding: 1.25rem 1.35rem;
            margin-bottom: 0.85rem;
        }}
        .panel-title {{ font-size: 1.05rem; font-weight: 700; color: var(--bd-text); margin: 0; }}
        .panel-sub {{ font-size: 0.78rem; color: var(--bd-muted); margin: 0.15rem 0 0 0; }}
        .bud-row {{ margin-top: 0.95rem; }}
        .bud-row:first-child {{ margin-top: 0.55rem; }}
        .bud-top {{
            display: flex;
            justify-content: space-between;
            align-items: baseline;
            margin-bottom: 0.34rem;
        }}
        .bud-name {{ font-size: 0.85rem; font-weight: 600; color: var(--bd-text); }}
        .bud-amt {{ font-size: 0.8rem; color: var(--bd-muted); font-family: 'JetBrains Mono', monospace; }}
        .bud-amt strong {{ color: var(--bd-text); font-weight: 700; }}
        .bud-track {{
            width: 100%;
            height: 8px;
            background: #1D2D34;
            border-radius: 999px;
            overflow: hidden;
        }}
        .bud-fill {{ height: 100%; background: {TEAL_LINE}; border-radius: 999px; }}
        .bud-fill.warn {{ background: {AMBER_INK}; }}
        .bud-fill.over {{ background: {RED_INK}; }}
        .bud-foot {{
            display: flex;
            justify-content: space-between;
            font-size: 0.72rem;
            color: var(--bd-muted);
            margin-top: 0.25rem;
        }}

        /* --- Dark Ledger Table --- */
        .tbl-wrap {{
            background: var(--bd-card);
            border: 1px solid var(--bd-border);
            border-radius: 14px;
            overflow-x: auto;
        }}
        table.clean-tbl {{ width: 100%; border-collapse: collapse; font-size: 0.83rem; }}
        table.clean-tbl thead tr {{ background: var(--bd-header); border-bottom: 1px solid var(--bd-border); }}
        table.clean-tbl th {{
            text-align: left;
            font-size: 0.68rem;
            font-weight: 700;
            letter-spacing: 0.05em;
            text-transform: uppercase;
            color: var(--bd-muted);
            padding: 0.75rem 0.95rem;
            white-space: nowrap;
        }}
        table.clean-tbl th.num, table.clean-tbl td.num {{ text-align: right; }}
        table.clean-tbl td {{
            padding: 0.76rem 0.95rem;
            border-bottom: 1px solid #1C2B32;
            color: var(--bd-text);
            vertical-align: middle;
        }}
        table.clean-tbl tbody tr:last-child td {{ border-bottom: none; }}
        table.clean-tbl tbody tr:hover {{ background: #17242A; }}
        .mono {{ font-family: 'JetBrains Mono', monospace; font-size: 0.76rem; }}
        .st-pill {{
            display: inline-block;
            font-size: 0.69rem;
            font-weight: 700;
            padding: 0.22rem 0.6rem;
            border-radius: 999px;
            white-space: nowrap;
        }}
        .st-pending {{ background: {AMBER_BG}; color: {AMBER_INK}; }}
        .st-approved {{ background: {MINT_SOFT}; color: {TEAL_LINE}; }}
        .st-encashed {{ background: {BLUE_BG}; color: {BLUE_INK}; }}
        .st-rejected {{ background: {RED_BG}; color: {RED_INK}; }}

        /* --- Unified Dark Streamlit Widgets (100% Consistent in Light & Dark Mode) --- */
        div[data-testid="stVerticalBlockBorderWrapper"],
        div[data-testid="stForm"] {{
            background-color: var(--bd-card) !important;
            border: 1px solid var(--bd-border) !important;
            border-radius: 14px !important;
        }}
        [data-testid="stVerticalBlockBorderWrapper"] > div {{
            border-color: var(--bd-border) !important;
        }}

        /* Main Area Typography (Scoped to .stMain so Sidebar is untouched) */
        .stMain h1, .stMain h2, .stMain h3, .stMain h4,
        .stMain p, .stMain li {{
            color: var(--bd-text);
        }}
        [data-testid="stWidgetLabel"] label,
        [data-testid="stWidgetLabel"] p {{
            color: var(--bd-text) !important;
            font-weight: 600 !important;
        }}
        [data-testid="stCaptionContainer"],
        [data-testid="stCaptionContainer"] p {{
            color: var(--bd-muted) !important;
        }}

        /* Text, Password, Textarea & Number Inputs */
        [data-testid="stTextInputRootElement"],
        div[data-baseweb="input"],
        div[data-baseweb="base-input"],
        div[data-baseweb="textarea"] {{
            background-color: var(--bd-input) !important;
            border: 1px solid var(--bd-input-border) !important;
            border-radius: 10px !important;
        }}
        [data-testid="stTextInputRootElement"]:focus-within,
        div[data-baseweb="input"]:focus-within,
        div[data-baseweb="textarea"]:focus-within {{
            border-color: var(--bd-accent-bright) !important;
            box-shadow: 0 0 0 2px rgba(45, 212, 191, 0.22) !important;
        }}
        div[data-testid="stTextInput"] input,
        div[data-testid="stTextArea"] textarea,
        div[data-testid="stNumberInput"] input {{
            background-color: var(--bd-input) !important;
            color: var(--bd-text) !important;
            -webkit-text-fill-color: var(--bd-text) !important;
            border: none !important;
            caret-color: var(--bd-accent-bright) !important;
        }}
        div[data-testid="stTextInput"] input::placeholder,
        div[data-testid="stTextArea"] textarea::placeholder {{
            color: var(--bd-muted) !important;
            -webkit-text-fill-color: var(--bd-muted) !important;
            opacity: 0.9 !important;
        }}

        /* Password Eye Icon & Number +/- Buttons */
        [data-testid="stTextInputRootElement"] button,
        div[data-baseweb="input"] button,
        [data-testid="stNumberInput"] button {{
            background-color: var(--bd-input) !important;
            border: none !important;
            color: #CBD5E1 !important;
        }}
        [data-testid="stTextInputRootElement"] button:hover,
        div[data-baseweb="input"] button:hover,
        [data-testid="stNumberInput"] button:hover {{
            background-color: #21323A !important;
            color: #FFFFFF !important;
        }}
        [data-testid="stTextInputRootElement"] button svg,
        div[data-baseweb="input"] button svg,
        [data-testid="stNumberInput"] button svg {{
            fill: #CBD5E1 !important;
            color: #CBD5E1 !important;
        }}

        /* Selectbox & Dropdown Popover Menus */
        div[data-baseweb="select"] > div {{
            background-color: var(--bd-input) !important;
            border: 1px solid var(--bd-input-border) !important;
            border-radius: 10px !important;
            color: var(--bd-text) !important;
        }}
        div[data-baseweb="select"] span,
        div[data-baseweb="select"] div {{
            color: var(--bd-text) !important;
        }}
        div[data-baseweb="select"] svg {{
            fill: #CBD5E1 !important;
        }}
        div[data-baseweb="popover"] ul,
        ul[role="listbox"] {{
            background-color: var(--bd-card) !important;
            border: 1px solid var(--bd-border) !important;
            border-radius: 10px !important;
        }}
        li[role="option"] {{
            background-color: var(--bd-card) !important;
            color: var(--bd-text) !important;
        }}
        li[role="option"]:hover,
        li[role="option"][aria-selected="true"] {{
            background-color: #1E323A !important;
            color: {MINT} !important;
            font-weight: 600 !important;
        }}

        /* File Uploader */
        [data-testid="stFileUploaderDropzone"] {{
            background-color: var(--bd-input) !important;
            border: 1px dashed var(--bd-input-border) !important;
            border-radius: 10px !important;
            color: var(--bd-text) !important;
        }}
        [data-testid="stFileUploaderDropzone"] button {{
            background-color: var(--bd-card) !important;
            color: var(--bd-text) !important;
            border: 1px solid var(--bd-border) !important;
        }}

        /* Tabs (Login / Sign Up / Approvals) */
        [data-baseweb="tab-list"] {{
            border-bottom: 1px solid var(--bd-border) !important;
        }}
        [data-baseweb="tab-list"] button,
        [data-baseweb="tab-list"] button * {{
            color: var(--bd-muted) !important;
            background-color: transparent !important;
            font-weight: 600 !important;
        }}
        [data-baseweb="tab-list"] button[aria-selected="true"],
        [data-baseweb="tab-list"] button[aria-selected="true"] * {{
            color: {MINT} !important;
        }}
        [data-baseweb="tab-list"] button[aria-selected="true"] {{
            border-bottom: 2px solid {MINT} !important;
        }}
        [data-baseweb="tab-highlight"] {{
            background-color: {MINT} !important;
            height: 2px !important;
        }}
        [data-baseweb="tab-border"] {{
            background-color: var(--bd-border) !important;
        }}

        /* Expander ("Try Dummy Admin / Demo Logins") */
        div[data-testid="stExpander"] {{
            background-color: var(--bd-card) !important;
            border: 1px solid var(--bd-border) !important;
            border-radius: 12px !important;
            overflow: hidden !important;
        }}
        div[data-testid="stExpander"] details {{
            border-color: var(--bd-border) !important;
        }}
        div[data-testid="stExpander"] summary {{
            background-color: var(--bd-header) !important;
            color: var(--bd-text) !important;
            font-weight: 600 !important;
        }}
        div[data-testid="stExpander"] summary:hover {{
            background-color: #1D2D35 !important;
        }}
        div[data-testid="stExpander"] summary p,
        div[data-testid="stExpander"] summary span,
        div[data-testid="stExpander"] summary svg {{
            color: var(--bd-text) !important;
            fill: var(--bd-text) !important;
        }}
        div[data-testid="stExpanderDetails"] {{
            background-color: var(--bd-card) !important;
            color: var(--bd-text) !important;
        }}

        /* Inline Code Pills */
        code {{
            background-color: #1B2B32 !important;
            color: {MINT} !important;
            border: 1px solid #2A424D !important;
            border-radius: 6px !important;
            padding: 2px 6px !important;
            font-family: 'JetBrains Mono', monospace !important;
            font-size: 0.82rem !important;
        }}

        /* Alerts */
        div[data-testid="stAlert"] {{
            border-radius: 12px !important;
            border: 1px solid var(--bd-border) !important;
        }}

        /* Secondary & Download Buttons in Main Area */
        .stMain .stButton > button,
        .stMain .stDownloadButton > button {{
            border-radius: 10px !important;
            font-weight: 600 !important;
            font-size: 0.83rem !important;
            border: 1px solid var(--bd-border) !important;
            background-color: var(--bd-input) !important;
            color: var(--bd-text) !important;
        }}
        .stMain .stButton > button p,
        .stMain .stDownloadButton > button p {{
            color: var(--bd-text) !important;
        }}
        .stMain .stButton > button:hover,
        .stMain .stDownloadButton > button:hover {{
            border-color: {MINT} !important;
            background-color: #1E323A !important;
            color: #FFFFFF !important;
        }}

        /* Primary Action Buttons */
        div[data-testid="stFormSubmitButton"] > button,
        .stMain button[kind="primary"],
        .stMain button[data-testid="stBaseButton-primary"],
        .stMain button[data-testid="stBaseButton-primaryFormSubmit"] {{
            background-color: var(--bd-accent) !important;
            color: #FFFFFF !important;
            border: 1px solid {MINT} !important;
            border-radius: 10px !important;
            font-weight: 700 !important;
        }}
        div[data-testid="stFormSubmitButton"] > button *,
        .stMain button[kind="primary"] *,
        .stMain button[data-testid="stBaseButton-primary"] *,
        .stMain button[data-testid="stBaseButton-primaryFormSubmit"] * {{
            color: #FFFFFF !important;
        }}
        div[data-testid="stFormSubmitButton"] > button:hover,
        .stMain button[kind="primary"]:hover,
        .stMain button[data-testid="stBaseButton-primary"]:hover,
        .stMain button[data-testid="stBaseButton-primaryFormSubmit"]:hover {{
            background-color: var(--bd-accent-hover) !important;
            color: #051416 !important;
        }}
        div[data-testid="stFormSubmitButton"] > button:hover *,
        .stMain button[kind="primary"]:hover *,
        .stMain button[data-testid="stBaseButton-primary"]:hover *,
        .stMain button[data-testid="stBaseButton-primaryFormSubmit"]:hover * {{
            color: #051416 !important;
        }}

        /* --- Floating Bottom-Right Feedback & NPS Popover --- */
        div[data-testid="stPopover"] {{
            display: flex;
            justify-content: flex-end;
        }}
        .stApp div[data-testid="stPopover"] > button,
        .stApp div[data-testid="stPopover"] > button:focus,
        .stApp div[data-testid="stPopover"] > button:active,
        .stApp [data-testid="stPopoverButton"] {{
            position: fixed !important;
            bottom: 1.25rem !important;
            right: 1.5rem !important;
            z-index: 999 !important;
            background-color: {HERO_END} !important;
            color: #FFFFFF !important;
            border: 1.5px solid {MINT} !important;
            border-radius: 999px !important;
            padding: 0.58rem 1.15rem !important;
            box-shadow: 0 10px 26px rgba(0, 0, 0, 0.45) !important;
            font-size: 0.84rem !important;
            font-weight: 600 !important;
        }}
        div[data-testid="stPopover"] > button span,
        div[data-testid="stPopover"] > button p,
        div[data-testid="stPopover"] > button div,
        div[data-testid="stPopover"] > button svg {{
            color: #FFFFFF !important;
            fill: #FFFFFF !important;
        }}
        div[data-testid="stPopover"] > button:hover {{
            background-color: var(--bd-accent-hover) !important;
            color: #051416 !important;
        }}
        div[data-testid="stPopover"] > button:hover span,
        div[data-testid="stPopover"] > button:hover p,
        div[data-testid="stPopover"] > button:hover div,
        div[data-testid="stPopover"] > button:hover svg {{
            color: #051416 !important;
            fill: #051416 !important;
        }}
        div[data-testid="stPopoverBody"] {{
            background-color: var(--bd-card) !important;
            border: 1px solid var(--bd-border) !important;
            color: var(--bd-text) !important;
        }}
        div[data-testid="stPopoverBody"] h4,
        div[data-testid="stPopoverBody"] p,
        div[data-testid="stPopoverBody"] span,
        div[data-testid="stPopoverBody"] label {{
            color: var(--bd-text) !important;
        }}
    </style>
    """, unsafe_allow_html=True)


# --- Private Feedback & NPS Storage (Backend-Only — Hidden from App Users) ---

def load_feedback_entries():
    return bd.load_json_file(FEEDBACK_FILE, list, [])


def sync_file_to_github(local_path, repo_path, commit_message):
    """Optionally push a backend file to GitHub if GITHUB_TOKEN and GITHUB_REPO are set in st.secrets."""
    try:
        token = st.secrets.get("GITHUB_TOKEN", "")
        repo = st.secrets.get("GITHUB_REPO", "")
        branch = st.secrets.get("GITHUB_BRANCH", "main")
    except Exception:
        return False
    if not token or not repo or not os.path.exists(local_path):
        return False

    api_url = f"https://api.github.com/repos/{repo}/contents/{repo_path}"
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "User-Agent": "claimio-app",
    }
    sha = None
    try:
        req = urllib.request.Request(f"{api_url}?ref={branch}", headers=headers, method="GET")
        with urllib.request.urlopen(req, timeout=8) as resp:
            sha = json.loads(resp.read().decode("utf-8")).get("sha")
    except urllib.error.HTTPError as err:
        if err.code != 404:
            return False
    except Exception:
        return False

    with open(local_path, "rb") as f:
        b64_content = base64.b64encode(f.read()).decode("utf-8")

    payload = {"message": commit_message, "content": b64_content, "branch": branch}
    if sha:
        payload["sha"] = sha

    try:
        put_req = urllib.request.Request(
            api_url,
            data=json.dumps(payload).encode("utf-8"),
            headers={**headers, "Content-Type": "application/json"},
            method="PUT",
        )
        with urllib.request.urlopen(put_req, timeout=8):
            return True
    except Exception:
        return False


def pull_file_from_github(repo_path, local_path):
    """Download a persisted data file from GitHub if GITHUB_TOKEN and GITHUB_REPO are set."""
    try:
        token = st.secrets.get("GITHUB_TOKEN", "")
        repo = st.secrets.get("GITHUB_REPO", "")
        branch = st.secrets.get("GITHUB_BRANCH", "main")
    except Exception:
        return False
    if not token or not repo:
        return False

    api_url = f"https://api.github.com/repos/{repo}/contents/{repo_path}?ref={branch}"
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "User-Agent": "claimio-app",
    }
    try:
        req = urllib.request.Request(api_url, headers=headers, method="GET")
        with urllib.request.urlopen(req, timeout=8) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            content_b64 = data.get("content", "")
            if not content_b64:
                return False
            raw_bytes = base64.b64decode(content_b64)
            os.makedirs(os.path.dirname(local_path), exist_ok=True)
            with open(local_path, "wb") as out_f:
                out_f.write(raw_bytes)
            return True
    except Exception:
        return False


def hydrate_from_github_once():
    """Restore persisted JSON/CSV files from GitHub once after a cold start or reboot."""
    if st.session_state.get("_github_hydrated"):
        return
    st.session_state["_github_hydrated"] = True
    file_map = [
        ("data/users.json", os.path.join(bd.BASE_DIR, "users.json")),
        ("data/expenses.json", os.path.join(bd.BASE_DIR, "expenses.json")),
        ("data/budgets.json", os.path.join(bd.BASE_DIR, "budgets.json")),
        ("data/categories.json", os.path.join(bd.BASE_DIR, "categories.json")),
        ("data/settings.json", os.path.join(bd.BASE_DIR, "settings.json")),
        ("data/feedback.json", FEEDBACK_FILE),
        ("data/feedback_nps.csv", FEEDBACK_CSV_FILE),
        ("data/registered_users.csv", REGISTERED_USERS_CSV_FILE),
        ("data/visitors.csv", VISITORS_CSV_FILE),
        ("data/user_activity.csv", USER_ACTIVITY_CSV_FILE),
    ]
    for repo_path, local_path in file_map:
        if not os.path.exists(local_path):
            pull_file_from_github(repo_path, local_path)


def persist_users(users, msg="Update users"):
    bd.save_users(users)
    sync_file_to_github(os.path.join(bd.BASE_DIR, "users.json"), "data/users.json", msg)


def persist_expenses(expenses, msg="Update expenses"):
    bd.save_expenses(expenses)
    sync_file_to_github(os.path.join(bd.BASE_DIR, "expenses.json"), "data/expenses.json", msg)


def persist_budgets(budgets, msg="Update budgets"):
    bd.save_budgets(budgets)
    sync_file_to_github(os.path.join(bd.BASE_DIR, "budgets.json"), "data/budgets.json", msg)


def persist_categories(categories, msg="Update categories"):
    bd.save_categories(categories)
    sync_file_to_github(os.path.join(bd.BASE_DIR, "categories.json"), "data/categories.json", msg)


def write_feedback_csv(entries):
    """Write all feedback & NPS entries to a backend CSV file (Excel-compatible)."""
    fieldnames = [
        "feedback_id", "submitted_at", "stars", "nps_score",
        "nps_category", "comment", "page",
        "submitted_by_user_id", "submitted_by_role",
    ]
    with open(FEEDBACK_CSV_FILE, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in entries:
            writer.writerow({k: row.get(k, "") for k in fieldnames})


def save_registered_user_record(user_obj):
    """Append newly registered user details (no password) to registered_users.csv and sync to GitHub."""
    fieldnames = ["user_id", "name", "username", "email", "role", "company", "registered_on"]
    file_exists = os.path.exists(REGISTERED_USERS_CSV_FILE)
    with open(REGISTERED_USERS_CSV_FILE, "a", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        if not file_exists:
            writer.writeheader()
        writer.writerow({k: user_obj.get(k, "") for k in fieldnames})
    sync_file_to_github(
        REGISTERED_USERS_CSV_FILE,
        "data/registered_users.csv",
        f"Log registered user {user_obj.get('user_id', '')}",
    )


def mask_ip_address(ip_str):
    """Mask the last segment of an IPv4/IPv6 address for privacy-safe logging."""
    if not ip_str:
        return "unknown"
    if "." in ip_str:
        parts = ip_str.split(".")
        if len(parts) == 4:
            return f"{parts[0]}.{parts[1]}.{parts[2]}.xxx"
    if ":" in ip_str:
        parts = ip_str.split(":")
        return ":".join(parts[:3]) + ":xxxx"
    return "masked"


def log_visitor_once():
    """Log one privacy-safe row per browser session to data/visitors.csv (hidden from app UI)."""
    if st.session_state.get("_visit_logged"):
        return
    st.session_state["_visit_logged"] = True

    raw_ip = ""
    user_agent = ""
    tz_str = ""
    locale_str = ""
    try:
        raw_ip = str(getattr(st.context, "ip_address", "") or "")
        headers = getattr(st.context, "headers", None) or {}
        user_agent = str(headers.get("User-Agent", "") or "")[:180]
        tz_str = str(getattr(st.context, "timezone", "") or "")
        locale_str = str(getattr(st.context, "locale", "") or "")
    except Exception:
        pass

    visitor_hash = (
        "vis_" + hashlib.sha256(raw_ip.encode("utf-8")).hexdigest()[:12]
        if raw_ip
        else "vis_local"
    )
    now_dt = datetime.now(bd.IST)
    row = {
        "visit_date": now_dt.strftime("%Y-%m-%d"),
        "visit_time": now_dt.strftime("%H:%M:%S"),
        "visitor_id_hash": visitor_hash,
        "ip_address": raw_ip or "unknown",
        "timezone": tz_str,
        "locale": locale_str,
        "user_agent": user_agent,
    }
    fieldnames = ["visit_date", "visit_time", "visitor_id_hash", "ip_address", "timezone", "locale", "user_agent"]
    file_exists = os.path.exists(VISITORS_CSV_FILE)
    try:
        with open(VISITORS_CSV_FILE, "a", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            if not file_exists:
                writer.writeheader()
            writer.writerow(row)
        sync_file_to_github(
            VISITORS_CSV_FILE,
            "data/visitors.csv",
            f"Log visit {visitor_hash}",
        )
    except Exception:
        pass


def split_date_time(ts_str):
    """Split a timestamp string into (YYYY-MM-DD, HH:MM:SS) for clean Excel/CSV tracking."""
    if not ts_str:
        return "—", "—"
    try:
        dt = datetime.strptime(str(ts_str).strip(), bd.TIMESTAMP_FORMAT)
        return dt.strftime("%Y-%m-%d"), dt.strftime("%H:%M:%S")
    except Exception:
        parts = str(ts_str).strip().split()
        if len(parts) >= 2:
            return parts[0], parts[1]
        return str(ts_str), "—"


def build_user_activity_rows(users, all_expenses, active_days=7):
    """Build structured user activity rows with separate Date/Time columns and Active/Inactive status."""
    now = datetime.now(bd.IST).replace(tzinfo=None)
    cutoff = now - timedelta(days=active_days)
    employees = sorted(
        [u for u in users if u.get("role") == bd.ROLE_EMPLOYEE],
        key=lambda u: u["name"].lower(),
    )
    rows = []
    for u in employees:
        utxns = bd.get_user_expenses(all_expenses, u["user_id"])
        reg_d, reg_t = split_date_time(u.get("registered_on"))
        last_login_str = u.get("last_login") or ""
        ll_d, ll_t = split_date_time(last_login_str)

        # Determine most recent activity (last login or latest claim)
        latest_dt = None
        if last_login_str:
            try:
                latest_dt = datetime.strptime(last_login_str.strip(), bd.TIMESTAMP_FORMAT)
            except Exception:
                pass
        for item in utxns:
            dt = bd.parse_expense_date(item)
            if dt is not None:
                dt_naive = dt.replace(tzinfo=None)
                if latest_dt is None or dt_naive > latest_dt:
                    latest_dt = dt_naive

        is_active = latest_dt is not None and latest_dt >= cutoff
        rows.append({
            "User ID": u.get("user_id", ""),
            "Name": u.get("name", ""),
            "Email": u.get("email", ""),
            "Registered Date": reg_d,
            "Registered Time": reg_t,
            "Last Login Date": ll_d,
            "Last Login Time": ll_t,
            "Logins": int(u.get("login_count", 0)),
            "Claims": len(utxns),
            "Status": "Active" if is_active else "Inactive",
        })
    return rows


def sync_user_activity_csv(users, all_expenses):
    """Write user_activity.csv with Date, Time, and Active/Inactive status and push to GitHub."""
    rows = build_user_activity_rows(users, all_expenses)
    fieldnames = [
        "User ID", "Name", "Email",
        "Registered Date", "Registered Time",
        "Last Login Date", "Last Login Time",
        "Logins", "Claims", "Status",
    ]
    try:
        with open(USER_ACTIVITY_CSV_FILE, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            for r in rows:
                writer.writerow(r)
        sync_file_to_github(
            USER_ACTIVITY_CSV_FILE,
            "data/user_activity.csv",
            "Update user activity report",
        )
    except Exception:
        pass


def load_visitors_df():
    """Load visitors.csv into a DataFrame for admin analytics and export."""
    if not os.path.exists(VISITORS_CSV_FILE):
        return pd.DataFrame(columns=["visit_date", "visit_time", "visitor_id_hash", "ip_address", "timezone", "locale", "user_agent"])
    try:
        return pd.read_csv(VISITORS_CSV_FILE)
    except Exception:
        return pd.DataFrame(columns=["visit_date", "visit_time", "visitor_id_hash", "ip_address", "timezone", "locale", "user_agent"])


def save_feedback_entry(stars, nps_score, comment, page_name, current_user=None):
    """Save feedback & NPS strictly to backend storage (JSON + CSV, never rendered in the UI)."""
    entries = load_feedback_entries()
    now = datetime.now(bd.IST)
    entry = {
        "feedback_id": f"FB-{now.strftime('%Y%m%d')}-{len(entries) + 1:03d}",
        "submitted_at": now.strftime(bd.TIMESTAMP_FORMAT),
        "stars": int(stars),
        "nps_score": int(nps_score),
        "nps_category": (
            "Promoter" if nps_score >= 9 else ("Passive" if nps_score >= 7 else "Detractor")
        ),
        "comment": comment.strip(),
        "page": page_name,
        "submitted_by_user_id": current_user["user_id"] if current_user else "anonymous",
        "submitted_by_role": current_user["role"] if current_user else "visitor",
    }
    entries.append(entry)
    bd.save_json_file(FEEDBACK_FILE, entries)
    write_feedback_csv(entries)
    sync_file_to_github(
        FEEDBACK_FILE,
        "data/feedback.json",
        f"Add feedback JSON {entry['feedback_id']}",
    )
    sync_file_to_github(
        FEEDBACK_CSV_FILE,
        "data/feedback_nps.csv",
        f"Add feedback {entry['feedback_id']}",
    )
    return entry


def render_feedback_popover(page_name="Auth", current_user=None):
    """Floating bottom-right Feedback & NPS pop-up. Scores are stored privately on the backend only."""
    _, pop_col = st.columns([4, 1])
    with pop_col:
        with st.popover("⭐ Feedback & NPS", width="content"):
            st.markdown("#### Project Feedback & NPS")
            st.caption(
                "Help improve **Claim.io**. Your rating, NPS score, and suggestions "
                "are saved privately for the project owner and are not shown to other users."
            )
            with st.form("feedback_nps_form", clear_on_submit=True):
                st.write("**Overall Site Rating**")
                selected_star_idx = st.feedback("stars", key="fb_stars")
                nps_score = st.slider(
                    "How likely are you to recommend this project? (0–10)",
                    min_value=0,
                    max_value=10,
                    value=8,
                    key="fb_nps",
                )
                comment = st.text_area(
                    "Feedback or suggestions for improvement",
                    placeholder="What did you like? What should I improve next?",
                    height=95,
                    key="fb_comment",
                )
                sent = st.form_submit_button("Submit Feedback", type="primary", width="stretch")

            if sent:
                if selected_star_idx is None:
                    st.warning("Please select a star rating before submitting.")
                else:
                    stars_val = int(selected_star_idx) + 1  # st.feedback returns 0..4
                    save_feedback_entry(
                        stars=stars_val,
                        nps_score=nps_score,
                        comment=comment,
                        page_name=page_name,
                        current_user=current_user,
                    )
                    st.success("Thank you for your feedback! It has been recorded privately.")


# --- Data & Auto-Seeded Demo Workspace ---

def seed_demo_workspace(users, settings, budgets, categories, expenses):
    now = datetime.now(bd.IST)
    reg_time = now.strftime(bd.TIMESTAMP_FORMAT)

    demo_admin = {
        "user_id": f"ADM-{now.strftime('%Y%m%d')}-001",
        "name": DEMO_ADMIN_NAME,
        "username": DEMO_ADMIN_USERNAME,
        "email": DEMO_ADMIN_EMAIL,
        "password_hash": bd.hash_password(DEMO_ADMIN_PASSWORD),
        "role": bd.ROLE_ADMIN,
        "company": DEMO_COMPANY_NAME,
        "registered_on": reg_time,
    }

    employee_specs = [
        ("001", "Rohan Verma", "rohan", "rohan@claimio.demo"),
        ("002", "Ananya Sharma", "ananya", "ananya@claimio.demo"),
        ("003", "Kabir Mehta", "kabir", "kabir@claimio.demo"),
        ("004", "Meera Iyer", "meera", "meera@claimio.demo"),
        ("005", "Vikram Rao", "vikram", "vikram@claimio.demo"),
        ("006", "Sneha Desai", "sneha", "sneha@claimio.demo"),
    ]
    employees = []
    emp_pw_hash = bd.hash_password(DEMO_EMPLOYEE_PASSWORD)
    for seq, name, username, email in employee_specs:
        employees.append({
            "user_id": f"USR-{now.strftime('%Y%m%d')}-{seq}",
            "name": name,
            "username": username,
            "email": email,
            "password_hash": emp_pw_hash,
            "role": bd.ROLE_EMPLOYEE,
            "company": DEMO_COMPANY_NAME,
            "registered_on": reg_time,
        })

    users.extend([demo_admin] + employees)
    bd.save_users(users)

    settings["company_name"] = DEMO_COMPANY_NAME
    bd.save_settings(settings)

    budgets.update({"overall": 65000.0, "Food": 15000.0, "Software": 15000.0, "Travel": 25000.0})
    persist_budgets(budgets)

    categories[:] = bd.sort_categories(["Food", "Software", "Travel", bd.LAST_CATEGORY])
    persist_categories(categories)

    emp_by_user = {u["username"]: u for u in employees}
    sample_entries = [
        (emp_by_user["rohan"], now - timedelta(days=7), 1450.0, "Food", "UPI", "Client team lunch", bd.STATUS_ENCASHED, "UTR-994201"),
        (emp_by_user["rohan"], now - timedelta(days=7), 3200.0, "Travel", "Card", "Airport cab & metro pass", bd.STATUS_APPROVED, "Approved for payout"),
        (emp_by_user["rohan"], now - timedelta(days=1), 890.0, "Food", "Cash", "Late evening snacks", bd.STATUS_PENDING, ""),
        (emp_by_user["ananya"], now - timedelta(days=5), 6500.0, "Software", "Card", "Analytics tool license", bd.STATUS_APPROVED, "Verified invoice"),
        (emp_by_user["ananya"], now - timedelta(days=3), 2100.0, "Travel", "UPI", "Intercity train ticket", bd.STATUS_ENCASHED, "UTR-994388"),
        (emp_by_user["ananya"], now, 750.0, bd.LAST_CATEGORY, "Cash", "Office stationery", bd.STATUS_REJECTED, "Please attach clearer bill"),
        (emp_by_user["kabir"], now - timedelta(days=5), 4800.0, "Travel", "Card", "Client site visit cab", bd.STATUS_ENCASHED, "UTR-994155"),
        (emp_by_user["kabir"], now - timedelta(days=4), 1120.0, "Food", "UPI", "Working dinner", bd.STATUS_PENDING, ""),
        (emp_by_user["meera"], now - timedelta(days=3), 2950.0, "Software", "Card", "Design app subscription", bd.STATUS_ENCASHED, "UTR-994302"),
        (emp_by_user["meera"], now - timedelta(days=1), 1350.0, bd.LAST_CATEGORY, "UPI", "Event printing material", bd.STATUS_PENDING, ""),
        (emp_by_user["vikram"], now - timedelta(days=2), 5400.0, "Travel", "Card", "Regional hotel stay", bd.STATUS_APPROVED, "Within travel cap"),
        (emp_by_user["vikram"], now - timedelta(days=6), 980.0, "Food", "Cash", "Team coffee meetup", bd.STATUS_ENCASHED, "UTR-994410"),
        (emp_by_user["sneha"], now - timedelta(days=4), 1600.0, "Food", "UPI", "Workshop refreshments", bd.STATUS_APPROVED, "Approved"),
        (emp_by_user["sneha"], now, 2400.0, "Software", "Card", "Cloud storage add-on", bd.STATUS_PENDING, ""),
    ]
    for owner, dt, amount, category, payment, desc, status, note in sample_entries:
        ts = dt.strftime(bd.TIMESTAMP_FORMAT)
        txn_id = bd.generate_transaction_id(expenses, dt)
        expenses.append({
            "id": txn_id,
            "user_id": owner["user_id"],
            "owner_name": owner["name"],
            "owner_username": owner["username"],
            "timestamp": ts,
            "amount": amount,
            "category": category,
            "payment_method": payment,
            "description": desc,
            "receipt_path": None,
            "status": status,
            "approved_on": ts if status in (bd.STATUS_APPROVED, bd.STATUS_ENCASHED) else None,
            "encashed_on": ts if status == bd.STATUS_ENCASHED else None,
            "reviewed_by": demo_admin["username"] if status != bd.STATUS_PENDING else None,
            "admin_note": note,
        })
    bd.save_expenses(expenses)


def load_state():
    hydrate_from_github_once()
    expenses = bd.load_expenses()
    budgets = bd.load_budgets()
    categories = bd.load_categories()
    users = bd.load_users()
    settings = bd.load_settings()

    admin_user = next((u for u in users if u.get("role") == bd.ROLE_ADMIN), None)
    if admin_user is None:
        seed_demo_workspace(users, settings, budgets, categories, expenses)
        admin_user = next((u for u in users if u.get("role") == bd.ROLE_ADMIN), None)

    if admin_user is not None:
        bd.migrate_legacy_data(expenses, budgets, admin_user)
        bd.sync_categories_from_expenses(expenses, categories)

    return expenses, budgets, categories, users, settings, admin_user


def save_uploaded_receipt(uploaded_file, txn_id):
    if uploaded_file is None:
        return None, None
    _, ext = os.path.splitext(uploaded_file.name)
    ext = ext.lower()
    if ext not in bd.ALLOWED_RECEIPT_EXTS:
        allowed = ", ".join(sorted(bd.ALLOWED_RECEIPT_EXTS))
        return None, f"Unsupported file type '{ext}'. Allowed: {allowed}."
    os.makedirs(bd.RECEIPTS_DIR, exist_ok=True)
    dest_path = os.path.join(bd.RECEIPTS_DIR, f"{txn_id}{ext}")
    with open(dest_path, "wb") as out_file:
        out_file.write(uploaded_file.getvalue())
    return dest_path, None


def remove_file_safely(path):
    if path and os.path.exists(path):
        try:
            os.remove(path)
        except OSError:
            pass


def get_employee_month_budget_stats(all_expenses, user_id, ref_dt=None):
    """Return current-month cleared, pending, remaining, and over-budget stats for an employee."""
    now = ref_dt or datetime.now(bd.IST)
    cleared = 0.0
    pending = 0.0
    for item in all_expenses:
        if item.get("user_id") != user_id:
            continue
        dt = bd.parse_expense_date(item)
        if dt is None or dt.year != now.year or dt.month != now.month:
            continue
        st_val = bd.normalize_status(item)
        if st_val in (bd.STATUS_APPROVED, bd.STATUS_ENCASHED):
            cleared += float(item["amount"])
        elif st_val == bd.STATUS_PENDING:
            pending += float(item["amount"])
    remaining = max(0.0, EMPLOYEE_MONTHLY_CAP - cleared)
    projected = cleared + pending
    over_by = max(0.0, projected - EMPLOYEE_MONTHLY_CAP)
    return {
        "cap": EMPLOYEE_MONTHLY_CAP,
        "cleared": cleared,
        "pending": pending,
        "projected": projected,
        "remaining": remaining,
        "over_by": over_by,
    }


def format_inr(amount):
    return f"₹{amount:,.0f}"


def format_inr_exact(amount):
    return f"₹{amount:,.2f}"


def greeting_for_now():
    hour = datetime.now(bd.IST).hour
    if hour < 12:
        return "Good morning"
    if hour < 17:
        return "Good afternoon"
    return "Good evening"


def build_csv_bytes(expense_list, categories, is_admin=False):
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    headers = ["Transaction ID", "Date & Time"]
    if is_admin:
        headers.extend(["Employee Name", "Username"])
    headers.extend([
        "Category", "Payment Method", "Status", "Description",
        "Amount (INR)", "Receipt File", "Reviewed By",
        "Approved On", "Encashed On", "Admin Note",
    ])
    writer.writerow(headers)
    for item in expense_list:
        row = [item.get("id", ""), item.get("timestamp", "No date")]
        if is_admin:
            row.extend([item.get("owner_name", ""), item.get("owner_username", "")])
        row.extend([
            bd.normalize_category(item, categories),
            item.get("payment_method", "N/A"),
            bd.normalize_status(item),
            item.get("description", "No description"),
            f"{item['amount']:.2f}",
            item.get("receipt_path") or "",
            item.get("reviewed_by") or "",
            item.get("approved_on") or "",
            item.get("encashed_on") or "",
            item.get("admin_note") or "",
        ])
        writer.writerow(row)
    return buffer.getvalue().encode("utf-8-sig")


def build_category_donut_figure(expense_list, categories):
    if not HAS_PLOTLY or not expense_list:
        return None
    totals = {}
    for item in expense_list:
        cat = bd.normalize_category(item, categories)
        totals[cat] = totals.get(cat, 0.0) + float(item["amount"])
    labels = list(totals.keys())
    values = list(totals.values())
    palette = [TEAL_LINE, BLUE_INK, AMBER_INK, LAVENDER_INK, "#34D399", "#F472B6"]
    fig = go.Figure(
        data=[
            go.Pie(
                labels=labels,
                values=values,
                hole=0.62,
                marker=dict(colors=palette[: len(labels)], line=dict(color=CARD_BG, width=2)),
                textinfo="label+percent",
                textfont=dict(color=TEXT_DARK, size=12),
                hovertemplate="<b>%{label}</b><br>₹%{value:,.0f} (%{percent})<extra></extra>",
            )
        ]
    )
    fig.update_layout(
        margin=dict(t=12, l=12, r=12, b=12),
        height=260,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        showlegend=True,
        legend=dict(font=dict(color=TEXT_MUTED, size=11), orientation="v", y=0.5),
    )
    return fig


def build_daily_spline_figure(expense_list):
    now = datetime.now(bd.IST).date()
    days = [now - timedelta(days=i) for i in range(7, -1, -1)]
    totals_by_day = {d: 0.0 for d in days}
    for item in expense_list:
        dt = bd.parse_expense_date(item)
        if dt is not None and dt.date() in totals_by_day:
            totals_by_day[dt.date()] += float(item["amount"])

    x_labels = [d.strftime("%d %b") for d in days]
    y_vals = [totals_by_day[d] for d in days]
    range_label = f"{days[0].strftime('%d %b')} — {days[-1].strftime('%d %b %Y')}"

    if not HAS_PLOTLY:
        return None, range_label, x_labels, y_vals

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=x_labels,
            y=y_vals,
            mode="lines",
            line=dict(color=TEAL_LINE, width=2.8, shape="spline", smoothing=1.15),
            fill="tozeroy",
            fillcolor="rgba(15, 118, 110, 0.14)",
            hovertemplate="<b>%{x}</b><br>Claimed: ₹%{y:,.0f}<extra></extra>",
            name="Submitted claims",
        )
    )
    max_y = max(y_vals) if y_vals else 1000
    tick_step = max(3000, int((max_y / 3.0) // 1000) * 1000)
    fig.update_layout(
        margin=dict(t=14, l=6, r=8, b=8),
        height=245,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        showlegend=False,
        hovermode="x unified",
        xaxis=dict(
            showgrid=False,
            zeroline=False,
            tickfont=dict(color=TEXT_MUTED, size=11),
        ),
        yaxis=dict(
            showgrid=True,
            gridcolor="rgba(148, 167, 164, 0.16)",
            zeroline=False,
            dtick=tick_step,
            tickprefix="₹",
            tickformat=",.0f",
            tickfont=dict(color=TEXT_MUTED, size=11),
            range=[0, max(max_y * 1.18, tick_step)],
        ),
    )
    return fig, range_label, x_labels, y_vals


def render_clean_table(expense_list, categories, show_user=False):
    if not expense_list:
        st.info("No matching expense entries found.")
        return

    ordered = sorted(
        expense_list,
        key=lambda x: bd.parse_expense_date(x) or datetime(2000, 1, 1),
        reverse=True,
    )
    th_user = "<th>Employee</th>" if show_user else ""
    rows = []
    for item in ordered:
        txn_id = html.escape(str(item.get("id", "N/A")))
        dt = bd.parse_expense_date(item)
        date_str = dt.strftime("%d %b %Y") if dt else html.escape(str(item.get("timestamp", "")))
        cat = html.escape(bd.normalize_category(item, categories))
        desc = html.escape(str(item.get("description", "No description")))
        pay = html.escape(str(item.get("payment_method", "N/A")))
        amt = format_inr_exact(item["amount"])
        status = bd.normalize_status(item)
        st_cls = {
            bd.STATUS_PENDING: "st-pending",
            bd.STATUS_APPROVED: "st-approved",
            bd.STATUS_ENCASHED: "st-encashed",
            bd.STATUS_REJECTED: "st-rejected",
        }.get(status, "st-pending")
        note_raw = str(item.get("admin_note", "") or "")
        note_html = html.escape(note_raw) if note_raw else "—"
        td_user = f"<td>{html.escape(str(item.get('owner_name', 'N/A')))}</td>" if show_user else ""

        rows.append(
            f"<tr>"
            f'<td class="mono">{txn_id}</td>'
            f'<td class="mono">{date_str}</td>'
            f"{td_user}"
            f"<td>{cat}</td>"
            f"<td>{desc}</td>"
            f"<td>{pay}</td>"
            f'<td class="num mono" style="font-weight:700;">{amt}</td>'
            f'<td><span class="st-pill {st_cls}">{status}</span></td>'
            f'<td style="color:{TEXT_MUTED};font-size:0.77rem;">{note_html}</td>'
            f"</tr>"
        )

    table_html = (
        '<div class="tbl-wrap"><table class="clean-tbl">'
        f"<thead><tr><th>Log ID</th><th>Date</th>{th_user}<th>Category</th><th>Description</th>"
        '<th>Pay</th><th class="num">Amount</th><th>Status</th><th>Admin Note</th></tr></thead>'
        f"<tbody>{''.join(rows)}</tbody></table></div>"
    )
    st.markdown(table_html, unsafe_allow_html=True)


# --- Sidebar & Topbar ---

def render_sidebar(current_user, company_name, is_admin, pending_count):
    initials = "".join(part[0] for part in current_user["name"].split()[:2]).upper() or "U"
    role_text = "Workspace admin" if is_admin else "Team member"

    with st.sidebar:
        st.markdown(
            f'<div class="sb-brand">'
            f'<span class="sb-logo">{CLAIMIO_LOGO_SVG}</span>'
            f'<div><div class="sb-title">claim<span>.io</span></div>'
            f'<div class="sb-sub">Travel &amp; expense workspace</div></div></div>'
            f'<div class="sb-workspace">'
            f'<span class="sb-ws-icon">{WORKSPACE_SVG}</span>'
            f'<div><div class="sb-ws-label">WORKSPACE</div>'
            f'<div class="sb-ws-name">{html.escape(company_name)}</div></div></div>'
            f'<div class="sb-section-lbl">WORKSPACE</div>',
            unsafe_allow_html=True,
        )

        if is_admin:
            nav_items = [
                ("overview", ":material/dashboard:  Overview"),
                ("approvals", f":material/receipt_long:  Approvals ({pending_count})" if pending_count > 0 else ":material/receipt_long:  Approvals"),
                ("team", ":material/groups:  Team"),
                ("budgets", ":material/account_balance_wallet:  Budgets"),
                ("reports", ":material/analytics:  Reports"),
                ("categories", ":material/sell:  Categories"),
            ]
        else:
            nav_items = [
                ("overview", ":material/dashboard:  Overview"),
                ("submit", ":material/add_circle:  Submit Claim"),
                ("logs", f":material/receipt_long:  My Claims ({pending_count})" if pending_count > 0 else ":material/receipt_long:  My Claims"),
                ("reports", ":material/analytics:  Reports"),
                ("categories", ":material/sell:  Categories"),
            ]

        valid_keys = [k for k, _ in nav_items] + ["about"]
        if "nav_page" not in st.session_state or st.session_state["nav_page"] not in valid_keys:
            st.session_state["nav_page"] = "overview"

        for key, label in nav_items:
            if st.button(
                label,
                key=f"sb_nav_{key}",
                type="primary" if st.session_state["nav_page"] == key else "secondary",
                width="stretch",
            ):
                st.session_state["nav_page"] = key
                st.rerun()

        st.markdown(
            '<div class="sb-help-card">'
            '<div style="color:#6EE7B7;font-size:1.05rem;">ⓘ</div>'
            '<div class="sb-help-title">Need a hand?</div>'
            '<p class="sb-help-text">Explore the demo workspace and see how expense reviews flow.</p>'
            '</div>',
            unsafe_allow_html=True,
        )
        if st.button("About Claim.io →", key="sb_about", width="stretch"):
            st.session_state["nav_page"] = "about"
            st.rerun()

        st.markdown(
            f'<div class="sb-user">'
            f'<span class="sb-avatar">{html.escape(initials)}</span>'
            f'<div><div class="sb-user-name">{html.escape(current_user["name"])}</div>'
            f'<div class="sb-user-role">{role_text}</div></div></div>',
            unsafe_allow_html=True,
        )
        if st.button("Sign out", key="sb_signout", width="stretch"):
            st.session_state.pop("user_id", None)
            st.session_state.pop("nav_page", None)
            st.rerun()

    return st.session_state["nav_page"]


def render_topbar(company_name, page_label, current_user):
    initials = "".join(part[0] for part in current_user["name"].split()[:2]).upper() or "U"
    today_str = datetime.now(bd.IST).strftime("%d %b %Y")

    c_crumb, c_search, c_date, c_av = st.columns([3.2, 2.5, 1.35, 0.45])
    with c_crumb:
        st.markdown(
            f'<div class="topbar-crumb">{html.escape(company_name)}  /  <strong>{html.escape(page_label)}</strong></div>',
            unsafe_allow_html=True,
        )
    with c_search:
        search_q = st.text_input(
            "Search",
            placeholder="Search expenses...",
            label_visibility="collapsed",
            key="topbar_search",
        ).strip().lower()
    with c_date:
        st.markdown(f'<div class="topbar-date">📅 {today_str}</div>', unsafe_allow_html=True)
    with c_av:
        st.markdown(f'<div class="topbar-avatar">{html.escape(initials)}</div>', unsafe_allow_html=True)

    st.markdown('<div class="topbar-divider"></div>', unsafe_allow_html=True)
    return search_q


# --- Main Overview Dashboard ---

def render_overview(visible_expenses, users, budgets, categories, current_user, is_admin, search_q):
    first_name = current_user["name"].split()[0]
    now = datetime.now(bd.IST)
    month_label = now.strftime("%B").upper()

    pending_list = [x for x in visible_expenses if bd.normalize_status(x) == bd.STATUS_PENDING]
    cleared_list = [x for x in visible_expenses if bd.normalize_status(x) in (bd.STATUS_APPROVED, bd.STATUS_ENCASHED)]
    total_claimed = sum(x["amount"] for x in visible_expenses)
    pending_total = sum(x["amount"] for x in pending_list)
    cleared_total = sum(x["amount"] for x in cleared_list)
    employees = [u for u in users if u.get("role") == bd.ROLE_EMPLOYEE]
    submitted_ids = {x.get("user_id") for x in visible_expenses}
    submitted_emp_count = sum(1 for u in employees if u["user_id"] in submitted_ids)

    overall_cap = float(budgets.get("overall", 65000.0)) if is_admin else EMPLOYEE_MONTHLY_CAP
    budget_used_pct = int(round(min(999.0, (cleared_total / overall_cap * 100.0)))) if overall_cap > 0 else 0
    budget_avail = max(0.0, overall_cap - cleared_total)

    if is_admin:
        over_budget_pending = [
            x for x in pending_list
            if x.get("exceeds_budget") or get_employee_month_budget_stats(visible_expenses, x.get("user_id"))["over_by"] > 0
        ]
        if over_budget_pending:
            names = sorted({x.get("owner_name", "Employee") for x in over_budget_pending})
            st.warning(
                f"🔔 **Travel Admin Alert:** {len(over_budget_pending)} pending claim(s) from "
                f"**{', '.join(names)}** exceed the ₹{EMPLOYEE_MONTHLY_CAP:,.0f} monthly employee budget. "
                f"Review in **Approvals** to approve an eligible partial amount or reject."
            )

    preview_text = "Admin preview is active." if is_admin else "Employee workspace view is active."
    st.markdown(
        f'<div class="status-strip">'
        f'<span>✅ &nbsp;{preview_text}</span>'
        f'<span style="font-size:0.74rem;color:{TEXT_MUTED};">Demo Workspace · Dummy Data</span>'
        f'</div>',
        unsafe_allow_html=True,
    )

    cta_text = f"Review {len(pending_list)} pending claims →" if (is_admin and pending_list) else ("View approvals →" if is_admin else "+ Submit new claim →")
    hero_sub = (
        "Here's what's happening across your team's expenses this month."
        if is_admin
        else "Track your submitted claims, pending reviews, and cleared payouts."
    )
    cap_display_label = "MONTHLY COMPANY BUDGET USED" if is_admin else "MY MONTHLY BUDGET USED (₹5,000 CAP)"
    fill_w = min(100, max(0, budget_used_pct))

    st.markdown(
        f'<div class="hero-box">'
        f'<div>'
        f'<div class="hero-eyebrow">✦ YOUR {month_label} PULSE</div>'
        f'<div class="hero-greeting">{greeting_for_now()}, {html.escape(first_name)}</div>'
        f'<div class="hero-sub">{hero_sub}</div>'
        f'</div>'
        f'<div class="hero-glass">'
        f'<div class="hg-label">{cap_display_label}</div>'
        f'<div class="hg-pct">{budget_used_pct}<span>%</span></div>'
        f'<div class="hg-track"><div class="hg-fill" style="width:{fill_w}%;"></div></div>'
        f'<div class="hg-meta">{format_inr(budget_avail)} available of {format_inr(overall_cap)}</div>'
        f'</div></div>',
        unsafe_allow_html=True,
    )

    cta_col, _ = st.columns([1.4, 3.6])
    with cta_col:
        target_page = "approvals" if is_admin else "submit"
        if st.button(cta_text, key="hero_cta_btn", type="primary", width="stretch"):
            st.session_state["nav_page"] = target_page
            st.rerun()
    st.markdown('<div style="height:0.35rem;"></div>', unsafe_allow_html=True)

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        st.markdown(
            f'<div class="kpi-card">'
            f'<div class="kpi-top"><span class="kpi-label">Total claimed</span>'
            f'<span class="kpi-icon" style="background:{MINT_SOFT};color:{TEAL_LINE};">🧾</span></div>'
            f'<div class="kpi-val">{format_inr(total_claimed)}</div>'
            f'<div class="kpi-sub">{len(visible_expenses)} submissions this month</div></div>',
            unsafe_allow_html=True,
        )
    with k2:
        st.markdown(
            f'<div class="kpi-card">'
            f'<div class="kpi-top"><span class="kpi-label">Needs your review</span>'
            f'<span class="kpi-icon" style="background:{AMBER_BG};color:{AMBER_INK};">◷</span></div>'
            f'<div class="kpi-val">{format_inr(pending_total)}</div>'
            f'<div class="kpi-sub">{len(pending_list)} claims awaiting a decision</div></div>',
            unsafe_allow_html=True,
        )
    with k3:
        st.markdown(
            f'<div class="kpi-card">'
            f'<div class="kpi-top"><span class="kpi-label">Approved & paid</span>'
            f'<span class="kpi-icon" style="background:{BLUE_BG};color:{BLUE_INK};">✓</span></div>'
            f'<div class="kpi-val">{format_inr(cleared_total)}</div>'
            f'<div class="kpi-sub">{len(cleared_list)} claims cleared</div></div>',
            unsafe_allow_html=True,
        )
    with k4:
        if is_admin:
            st.markdown(
                f'<div class="kpi-card">'
                f'<div class="kpi-top"><span class="kpi-label">Team members</span>'
                f'<span class="kpi-icon" style="background:{LAVENDER_BG};color:{LAVENDER_INK};">👥</span></div>'
                f'<div class="kpi-val">{len(employees)}</div>'
                f'<div class="kpi-sub">{submitted_emp_count} of {len(employees)} submitted a claim</div></div>',
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                f'<div class="kpi-card">'
                f'<div class="kpi-top"><span class="kpi-label">Bills attached</span>'
                f'<span class="kpi-icon" style="background:{LAVENDER_BG};color:{LAVENDER_INK};">📎</span></div>'
                f'<div class="kpi-val">{sum(1 for x in visible_expenses if x.get("receipt_path"))}</div>'
                f'<div class="kpi-sub">out of {len(visible_expenses)} total claims</div></div>',
                unsafe_allow_html=True,
            )

    st.markdown('<div style="height:1.1rem;"></div>', unsafe_allow_html=True)

    col_chart, col_bud = st.columns([1.48, 1.0])

    with col_chart:
        with st.container(border=True):
            ch_l, ch_r = st.columns([3, 1.1])
            with ch_l:
                st.markdown(
                    f'<div class="panel-title">Spending activity</div>'
                    f'<div class="panel-sub">Daily claim volume · {now.strftime("%B %Y")}</div>',
                    unsafe_allow_html=True,
                )
            with ch_r:
                if st.button("Full report →", key="ov_full_rep", width="stretch"):
                    st.session_state["nav_page"] = "reports"
                    st.rerun()

            fig, range_label, x_labels, y_vals = build_daily_spline_figure(visible_expenses)
            st.markdown(
                f'<div style="display:flex;justify-content:space-between;font-size:0.78rem;margin:0.55rem 0 0.15rem 0;">'
                f'<span style="color:{TEXT_MUTED};"><span style="color:{TEAL_LINE};font-weight:700;">●</span> Submitted claims</span>'
                f'<span style="font-weight:700;color:{TEXT_DARK};">{format_inr(total_claimed)} total</span></div>',
                unsafe_allow_html=True,
            )
            if fig is not None:
                st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
            else:
                st.line_chart(pd.DataFrame({"Day": x_labels, "Claimed": y_vals}).set_index("Day"), height=220)

            st.markdown(
                f'<div style="display:flex;justify-content:space-between;font-size:0.74rem;color:{TEXT_MUTED};margin-top:0.2rem;">'
                f'<span>📅 {range_label}</span><span>INR · Indian rupee</span></div>',
                unsafe_allow_html=True,
            )

    with col_bud:
        bud_rows_html = []
        ov_pct = min(100.0, (cleared_total / overall_cap * 100.0)) if overall_cap > 0 else 0.0
        ov_cls = "over" if cleared_total > overall_cap else ("warn" if ov_pct >= 80 else "")
        top_budget_label = "Company budget" if is_admin else "My monthly budget"
        bud_rows_html.append(
            f'<div class="bud-row">'
            f'<div class="bud-top"><span class="bud-name">{top_budget_label}</span>'
            f'<span class="bud-amt"><strong>{format_inr(cleared_total)}</strong> of {format_inr(overall_cap)}</span></div>'
            f'<div class="bud-track"><div class="bud-fill {ov_cls}" style="width:{ov_pct:.1f}%;"></div></div>'
            f'<div class="bud-foot"><span>{int(round(ov_pct))}% utilized</span>'
            f'<span>{format_inr(pending_total)} awaiting review</span></div></div>'
        )

        if is_admin:
            for cat in bd.sort_categories(categories):
                if cat == bd.LAST_CATEGORY and cat not in budgets:
                    continue
                c_cleared = sum(
                    x["amount"] for x in visible_expenses
                    if bd.normalize_category(x, categories) == cat
                    and bd.normalize_status(x) in (bd.STATUS_APPROVED, bd.STATUS_ENCASHED)
                )
                c_pending = sum(
                    x["amount"] for x in visible_expenses
                    if bd.normalize_category(x, categories) == cat
                    and bd.normalize_status(x) == bd.STATUS_PENDING
                )
                c_cap = float(budgets.get(cat, max(10000.0, (c_cleared + c_pending) * 1.4)))
                c_pct = min(100.0, (c_cleared / c_cap * 100.0)) if c_cap > 0 else 0.0
                c_cls = "over" if c_cleared > c_cap else ("warn" if c_pct >= 80 else "")
                right_meta = f"{format_inr(c_pending)} pending review" if c_pending > 0 else f"{format_inr(max(0.0, c_cap - c_cleared))} remaining"
                bud_rows_html.append(
                    f'<div class="bud-row">'
                    f'<div class="bud-top"><span class="bud-name">{html.escape(cat)}</span>'
                    f'<span class="bud-amt"><strong>{format_inr(c_cleared)}</strong> / {format_inr(c_cap)}</span></div>'
                    f'<div class="bud-track"><div class="bud-fill {c_cls}" style="width:{c_pct:.1f}%;"></div></div>'
                    f'<div class="bud-foot"><span>{int(round(c_pct))}% used</span><span>{right_meta}</span></div></div>'
                )
        else:
            for cat in bd.sort_categories(categories):
                c_cleared = sum(
                    x["amount"] for x in visible_expenses
                    if bd.normalize_category(x, categories) == cat
                    and bd.normalize_status(x) in (bd.STATUS_APPROVED, bd.STATUS_ENCASHED)
                )
                c_pending = sum(
                    x["amount"] for x in visible_expenses
                    if bd.normalize_category(x, categories) == cat
                    and bd.normalize_status(x) == bd.STATUS_PENDING
                )
                if c_cleared == 0 and c_pending == 0:
                    continue
                c_pct = min(100.0, (c_cleared / EMPLOYEE_MONTHLY_CAP * 100.0))
                right_meta = f"{format_inr(c_pending)} pending" if c_pending > 0 else "Cleared"
                bud_rows_html.append(
                    f'<div class="bud-row">'
                    f'<div class="bud-top"><span class="bud-name">{html.escape(cat)}</span>'
                    f'<span class="bud-amt"><strong>{format_inr(c_cleared)}</strong></span></div>'
                    f'<div class="bud-track"><div class="bud-fill" style="width:{c_pct:.1f}%;"></div></div>'
                    f'<div class="bud-foot"><span>{int(round(c_pct))}% of ₹5,000 cap</span><span>{right_meta}</span></div></div>'
                )

        panel_sub_text = (
            "Approved and paid against monthly company limits"
            if is_admin
            else "Your personal ₹5,000 monthly allowance"
        )
        st.markdown(
            f'<div class="panel-card">'
            f'<div class="panel-title">Budget overview</div>'
            f'<div class="panel-sub">{panel_sub_text}</div>'
            f'<div style="height:0.35rem;"></div>'
            f'{"".join(bud_rows_html)}'
            f'</div>',
            unsafe_allow_html=True,
        )

    if search_q:
        matched = [
            x for x in visible_expenses
            if search_q in str(x.get("id", "")).lower()
            or search_q in str(x.get("description", "")).lower()
            or search_q in bd.normalize_category(x, categories).lower()
            or search_q in str(x.get("owner_name", "")).lower()
        ]
        st.subheader(f"Search results for '{search_q}'")
        render_clean_table(matched, categories, show_user=is_admin)


# --- Secondary Pages ---

def render_submit_page(all_expenses, current_user, categories):
    st.subheader("Submit Expense Claim")
    emp_stats = get_employee_month_budget_stats(all_expenses, current_user["user_id"])
    st.info(
        f"**Your Monthly Budget:** {format_inr(emp_stats['cap'])} · "
        f"**Spent (Cleared):** {format_inr(emp_stats['cleared'])} · "
        f"**Pending:** {format_inr(emp_stats['pending'])} · "
        f"**Remaining Eligible:** {format_inr(emp_stats['remaining'])}"
    )

    with st.container(border=True):
        with st.form("submit_claim_form", clear_on_submit=True):
            c1, c2 = st.columns(2)
            amount = c1.number_input("Amount (₹)", min_value=0.0, value=0.0, step=50.0)
            sel_cat = c2.selectbox("Category", bd.sort_categories(categories))
            new_cat_raw = st.text_input("Or add a new category (optional)", placeholder="Leave blank to use selected category")
            c3, c4 = st.columns(2)
            pay_method = c3.selectbox("Payment Method", sorted(bd.PAYMENT_METHODS.values(), key=str.lower))
            description = c4.text_input("Description", placeholder="Client dinner, cab ride, software tool...")
            uploaded_bill = st.file_uploader("Attach bill photo (optional)", type=["jpg", "jpeg", "png", "webp", "heic", "pdf"])
            submitted = st.form_submit_button("Submit Claim", type="primary", width="stretch")

        if submitted:
            if amount <= 0:
                st.error("Amount must be greater than zero.")
            else:
                chosen_cat = sel_cat
                cat_err = None
                if new_cat_raw.strip():
                    formatted = bd.format_category_name(new_cat_raw)
                    if not formatted or formatted.isdigit() or len(formatted) > 30:
                        cat_err = "Enter a valid category name (1-30 characters)."
                    else:
                        existing = next((c for c in categories if c.lower() == formatted.lower()), None)
                        if existing:
                            chosen_cat = existing
                        else:
                            categories.append(formatted)
                            persist_categories(categories)
                            chosen_cat = formatted
                if cat_err:
                    st.error(cat_err)
                else:
                    now = datetime.now(bd.IST)
                    txn_id = bd.generate_transaction_id(all_expenses, now)
                    receipt_path, receipt_err = save_uploaded_receipt(uploaded_bill, txn_id)
                    if receipt_err:
                        st.error(receipt_err)
                    else:
                        projected_total = emp_stats["projected"] + float(amount)
                        exceeds_cap = projected_total > EMPLOYEE_MONTHLY_CAP
                        over_by = max(0.0, projected_total - EMPLOYEE_MONTHLY_CAP)
                        all_expenses.append({
                            "id": txn_id,
                            "user_id": current_user["user_id"],
                            "owner_name": current_user["name"],
                            "owner_username": current_user["username"],
                            "timestamp": now.strftime(bd.TIMESTAMP_FORMAT),
                            "amount": float(amount),
                            "original_claimed_amount": float(amount),
                            "category": chosen_cat,
                            "payment_method": pay_method,
                            "description": description.strip() or "No description",
                            "receipt_path": receipt_path,
                            "status": bd.STATUS_PENDING,
                            "exceeds_budget": exceeds_cap,
                            "over_budget_by": over_by,
                            "approved_on": None,
                            "encashed_on": None,
                            "reviewed_by": None,
                            "admin_note": "",
                        })
                        persist_expenses(all_expenses)
                        if exceeds_cap:
                            st.warning(
                                f"⚠️ **Monthly Budget Exceeded!** This claim (`{txn_id}` — {format_inr_exact(amount)}) "
                                f"exceeds your monthly budget of {format_inr(EMPLOYEE_MONTHLY_CAP)} by {format_inr_exact(over_by)}. "
                                f"Whatever you put in will exceed your monthly budget. Kindly reach out to your travel admin for the same. "
                                f"Your travel admin has been notified for review."
                            )
                        else:
                            st.success(f"Submitted `{txn_id}` — {format_inr_exact(amount)} under {chosen_cat}.")
                            st.session_state["nav_page"] = "overview"
                            st.rerun()


def render_approvals_page(all_expenses, current_user, categories, search_q):
    st.subheader("Approvals & Encashment")
    pending_list = [x for x in all_expenses if bd.normalize_status(x) == bd.STATUS_PENDING]
    approved_list = [x for x in all_expenses if bd.normalize_status(x) == bd.STATUS_APPROVED]

    if search_q:
        pending_list = [x for x in pending_list if search_q in str(x.get("description", "")).lower() or search_q in str(x.get("id", "")).lower() or search_q in str(x.get("owner_name", "")).lower()]
        approved_list = [x for x in approved_list if search_q in str(x.get("description", "")).lower() or search_q in str(x.get("id", "")).lower() or search_q in str(x.get("owner_name", "")).lower()]

    tab_p, tab_e, tab_a = st.tabs([
        f"Pending ({len(pending_list)})",
        f"Approved / Ready to Pay ({len(approved_list)})",
        f"All Claims ({len(all_expenses)})",
    ])
    with tab_p:
        if not pending_list:
            st.success("All caught up — no pending claims awaiting review.")
        else:
            render_clean_table(pending_list, categories, show_user=True)
            st.markdown('<div style="height:0.7rem;"></div>', unsafe_allow_html=True)
            p_map = {
                f"{x['id']} | {x.get('owner_name', 'N/A')} | {format_inr_exact(x['amount'])}"
                + (" ⚠️ OVER BUDGET" if x.get("exceeds_budget") else ""): x
                for x in pending_list
            }
            target = p_map[st.selectbox("Select Pending Claim", list(p_map.keys()))]
            emp_stats = get_employee_month_budget_stats(all_expenses, target.get("user_id"))
            claimed_amt = float(target.get("original_claimed_amount", target["amount"]))
            eligible_amt = min(claimed_amt, emp_stats["remaining"])
            is_over = target.get("exceeds_budget") or (claimed_amt > emp_stats["remaining"])

            with st.container(border=True):
                if is_over:
                    st.warning(
                        f"⚠️ **Over Monthly Cap:** {target.get('owner_name', 'Employee')} claimed "
                        f"**{format_inr_exact(claimed_amt)}**, but their remaining monthly eligibility is "
                        f"**{format_inr_exact(emp_stats['remaining'])}** (Cap: {format_inr(EMPLOYEE_MONTHLY_CAP)}, "
                        f"Already Cleared: {format_inr_exact(emp_stats['cleared'])})."
                    )
                else:
                    st.caption(
                        f"Claimed: **{format_inr_exact(claimed_amt)}** · "
                        f"Employee's Remaining Monthly Eligibility: **{format_inr_exact(emp_stats['remaining'])}**"
                    )

                receipt_path = target.get("receipt_path")
                if receipt_path and os.path.exists(receipt_path):
                    with st.expander("📎 View Attached Bill / Receipt"):
                        if receipt_path.lower().endswith(".pdf"):
                            with open(receipt_path, "rb") as pdf_f:
                                st.download_button(
                                    "Download Attached PDF Receipt",
                                    data=pdf_f.read(),
                                    file_name=os.path.basename(receipt_path),
                                    mime="application/pdf",
                                )
                        else:
                            st.image(receipt_path, caption=f"Receipt for {target['id']}", width=420)

                c_amt, c_note = st.columns([1, 2])
                approved_amt = c_amt.number_input(
                    "Approved Amount (₹) — Full or Partial",
                    min_value=1.0,
                    max_value=claimed_amt,
                    value=float(eligible_amt if eligible_amt >= 1.0 else claimed_amt),
                    step=50.0,
                    key=f"app_amt_{target['id']}",
                )
                admin_note = c_note.text_input(
                    "Manager / Travel Admin Approval Comment (Required for partial or over-budget approval)",
                    placeholder="e.g. Approved ₹4,500 as per monthly eligibility — Manager approval",
                    key=f"note_{target['id']}",
                )
                is_partial = abs(approved_amt - claimed_amt) > 0.01

                b1, b2, b3 = st.columns(3)
                now_str = datetime.now(bd.IST).strftime(bd.TIMESTAMP_FORMAT)

                if b1.button("Approve", type="primary", width="stretch", key=f"ap_{target['id']}"):
                    if (is_partial or is_over) and not admin_note.strip():
                        st.error("Please add a Manager / Travel Admin comment for partial or over-budget approval.")
                    else:
                        target["original_claimed_amount"] = claimed_amt
                        target["amount"] = float(approved_amt)
                        target["status"] = bd.STATUS_APPROVED
                        target["approved_on"] = now_str
                        target["reviewed_by"] = current_user["username"]
                        note_prefix = f"[Partial: {format_inr_exact(approved_amt)} of {format_inr_exact(claimed_amt)}] " if is_partial else ""
                        target["admin_note"] = (note_prefix + admin_note.strip()).strip()
                        persist_expenses(all_expenses)
                        st.success(f"Approved {target['id']} for {format_inr_exact(approved_amt)}.")
                        st.rerun()

                if b2.button("Approve & Encash", width="stretch", key=f"ae_{target['id']}"):
                    if (is_partial or is_over) and not admin_note.strip():
                        st.error("Please add a Manager / Travel Admin comment for partial or over-budget approval.")
                    else:
                        target["original_claimed_amount"] = claimed_amt
                        target["amount"] = float(approved_amt)
                        target["status"] = bd.STATUS_ENCASHED
                        target["approved_on"] = now_str
                        target["encashed_on"] = now_str
                        target["reviewed_by"] = current_user["username"]
                        note_prefix = f"[Partial: {format_inr_exact(approved_amt)} of {format_inr_exact(claimed_amt)}] " if is_partial else ""
                        target["admin_note"] = (note_prefix + admin_note.strip()).strip()
                        persist_expenses(all_expenses)
                        st.success(f"Approved and encashed {target['id']} for {format_inr_exact(approved_amt)}.")
                        st.rerun()

                if b3.button("Reject", width="stretch", key=f"rj_{target['id']}"):
                    target["status"] = bd.STATUS_REJECTED
                    target["reviewed_by"] = current_user["username"]
                    target["admin_note"] = admin_note.strip()
                    persist_expenses(all_expenses)
                    st.warning(f"Rejected {target['id']}.")
                    st.rerun()

    with tab_e:
        if not approved_list:
            st.info("No approved claims waiting for encashment.")
        else:
            render_clean_table(approved_list, categories, show_user=True)
            a_map = {f"{x['id']} | {x.get('owner_name', 'N/A')} | {format_inr_exact(x['amount'])}": x for x in approved_list}
            target = a_map[st.selectbox("Select Approved Claim", list(a_map.keys()))]
            with st.container(border=True):
                ref = st.text_input("Payout reference / UTR", key=f"utr_{target['id']}")
                if st.button("Mark as Encashed", type="primary", key=f"mk_{target['id']}"):
                    target["status"] = bd.STATUS_ENCASHED
                    target["encashed_on"] = datetime.now(bd.IST).strftime(bd.TIMESTAMP_FORMAT)
                    target["reviewed_by"] = current_user["username"]
                    if ref.strip():
                        existing = target.get("admin_note", "").strip()
                        target["admin_note"] = f"{existing} | {ref.strip()}" if existing else ref.strip()
                    persist_expenses(all_expenses)
                    st.success(f"Marked {target['id']} as Encashed.")
                    st.rerun()

    with tab_a:
        render_clean_table(all_expenses, categories, show_user=True)


def render_team_page(users, all_expenses, categories):
    now = datetime.now(bd.IST)
    st.subheader(f"Team & User Analytics — {now.strftime('%B %Y')}")

    tab_budgets, tab_activity = st.tabs(["Monthly Budgets", "User Activity & Visitors"])

    employees = sorted(
        [u for u in users if u.get("role") == bd.ROLE_EMPLOYEE],
        key=lambda u: u["name"].lower(),
    )

    with tab_budgets:
        st.caption(
            f"Tracking all employees against their {format_inr(EMPLOYEE_MONTHLY_CAP)} monthly allowance "
            f"(spent, pending/projected spend, and remaining funding)."
        )
        if not employees:
            st.info("No registered employees yet.")
        else:
            rows = []
            for u in employees:
                stats = get_employee_month_budget_stats(all_expenses, u["user_id"], now)
                status_flag = (
                    "⚠️ Over Budget"
                    if stats["over_by"] > 0
                    else ("⚡ Near Limit" if stats["projected"] >= EMPLOYEE_MONTHLY_CAP * 0.8 else "✅ Within Cap")
                )
                rows.append({
                    "Employee": u["name"],
                    "Email": u["email"],
                    "Monthly Cap (₹)": stats["cap"],
                    "Spent / Cleared (₹)": round(stats["cleared"], 2),
                    "Going to Spend / Pending (₹)": round(stats["pending"], 2),
                    "Total Projected (₹)": round(stats["projected"], 2),
                    "Remaining Funding (₹)": round(stats["remaining"], 2),
                    "Status": status_flag,
                })

            st.dataframe(
                pd.DataFrame(rows),
                hide_index=True,
                width="stretch",
                column_config={
                    "Monthly Cap (₹)": st.column_config.NumberColumn("Monthly Cap (₹)", format="₹%.2f"),
                    "Spent / Cleared (₹)": st.column_config.NumberColumn("Spent / Cleared (₹)", format="₹%.2f"),
                    "Going to Spend / Pending (₹)": st.column_config.NumberColumn("Going to Spend / Pending (₹)", format="₹%.2f"),
                    "Total Projected (₹)": st.column_config.NumberColumn("Total Projected (₹)", format="₹%.2f"),
                    "Remaining Funding (₹)": st.column_config.NumberColumn("Remaining Funding (₹)", format="₹%.2f"),
                },
            )
            u_map = {f"{u['name']} ({u['email']})": u for u in employees}
            sel_u = u_map[st.selectbox("Inspect Employee Claims", list(u_map.keys()))]
            render_clean_table(bd.get_user_expenses(all_expenses, sel_u["user_id"]), categories, show_user=False)

    with tab_activity:
        activity_rows = build_user_activity_rows(users, all_expenses, active_days=7)
        active_count = sum(1 for r in activity_rows if r["Status"] == "Active")
        inactive_count = sum(1 for r in activity_rows if r["Status"] == "Inactive")
        visitors_df = load_visitors_df()
        total_visits = len(visitors_df)
        unique_visitors = int(visitors_df["visitor_id_hash"].nunique()) if "visitor_id_hash" in visitors_df.columns and not visitors_df.empty else 0

        m1, m2, m3, m4 = st.columns(4)
        with m1:
            st.markdown(
                f'<div class="kpi-card"><div class="kpi-top"><span class="kpi-label">Total Users</span>'
                f'<span class="kpi-icon" style="background:{LAVENDER_BG};color:{LAVENDER_INK};">👥</span></div>'
                f'<div class="kpi-val">{len(activity_rows)}</div>'
                f'<div class="kpi-sub">Registered employees</div></div>',
                unsafe_allow_html=True,
            )
        with m2:
            st.markdown(
                f'<div class="kpi-card"><div class="kpi-top"><span class="kpi-label">Active Users</span>'
                f'<span class="kpi-icon" style="background:{MINT_SOFT};color:{TEAL_LINE};">●</span></div>'
                f'<div class="kpi-val">{active_count}</div>'
                f'<div class="kpi-sub">Active in last 7 days</div></div>',
                unsafe_allow_html=True,
            )
        with m3:
            st.markdown(
                f'<div class="kpi-card"><div class="kpi-top"><span class="kpi-label">Inactive Users</span>'
                f'<span class="kpi-icon" style="background:{AMBER_BG};color:{AMBER_INK};">○</span></div>'
                f'<div class="kpi-val">{inactive_count}</div>'
                f'<div class="kpi-sub">No activity in 7+ days</div></div>',
                unsafe_allow_html=True,
            )
        with m4:
            st.markdown(
                f'<div class="kpi-card"><div class="kpi-top"><span class="kpi-label">Site Visits</span>'
                f'<span class="kpi-icon" style="background:{BLUE_BG};color:{BLUE_INK};">🌐</span></div>'
                f'<div class="kpi-val">{total_visits}</div>'
                f'<div class="kpi-sub">{unique_visitors} unique visitor(s)</div></div>',
                unsafe_allow_html=True,
            )

        st.markdown('<div style="height:0.9rem;"></div>', unsafe_allow_html=True)

        f_col, dl1, dl2 = st.columns([1.4, 1.3, 1.3])
        status_filter = f_col.selectbox("Filter Users", ["All", "Active", "Inactive"], key="ua_status_filter")
        filtered_rows = (
            activity_rows if status_filter == "All"
            else [r for r in activity_rows if r["Status"] == status_filter]
        )
        activity_df = pd.DataFrame(filtered_rows)
        with dl1:
            st.markdown('<div style="height:1.65rem;"></div>', unsafe_allow_html=True)
            st.download_button(
                "Download User Activity CSV",
                data=pd.DataFrame(activity_rows).to_csv(index=False).encode("utf-8-sig"),
                file_name="claimio_user_activity.csv",
                mime="text/csv",
                width="stretch",
            )
        with dl2:
            st.markdown('<div style="height:1.65rem;"></div>', unsafe_allow_html=True)
            st.download_button(
                "Download Visitors CSV",
                data=visitors_df.to_csv(index=False).encode("utf-8-sig"),
                file_name="claimio_visitors.csv",
                mime="text/csv",
                width="stretch",
            )

        if activity_df.empty:
            st.info("No users match this filter.")
        else:
            st.dataframe(activity_df, hide_index=True, width="stretch")


def render_budgets_page(budgets, categories):
    st.subheader("Monthly Budgets")
    c1, c2 = st.columns(2)
    with c1.container(border=True):
        st.write("**Company Monthly Cap**")
        with st.form("ov_cap_form"):
            new_ov = st.number_input("Overall Cap (₹)", min_value=100.0, value=float(budgets.get("overall", 65000.0)), step=1000.0)
            if st.form_submit_button("Save Company Budget", type="primary", width="stretch"):
                budgets["overall"] = float(new_ov)
                persist_budgets(budgets)
                st.success(f"Updated company budget to {format_inr(new_ov)}.")
                st.rerun()
    with c2.container(border=True):
        st.write("**Category Monthly Cap**")
        with st.form("cat_cap_form"):
            cat = st.selectbox("Category", bd.sort_categories(categories))
            new_c = st.number_input("Category Cap (₹)", min_value=100.0, value=float(budgets.get(cat, 15000.0)), step=500.0)
            if st.form_submit_button("Save Category Budget", type="primary", width="stretch"):
                budgets[cat] = float(new_c)
                persist_budgets(budgets)
                st.success(f"Updated {cat} budget to {format_inr(new_c)}.")
                st.rerun()


def render_reports_page(visible_expenses, categories, is_admin, search_q):
    st.subheader("Reports & Export")
    filtered = list(visible_expenses)
    c1, c2 = st.columns([2, 1])
    status_pick = c1.selectbox("Filter by Status", ["All"] + bd.ALL_STATUSES)
    if status_pick != "All":
        filtered = [x for x in filtered if bd.normalize_status(x) == status_pick]
    if search_q:
        filtered = [x for x in filtered if search_q in str(x.get("description", "")).lower() or search_q in str(x.get("id", "")).lower()]
    with c2:
        st.markdown('<div style="height:1.65rem;"></div>', unsafe_allow_html=True)
        st.download_button(
            "Download CSV Report",
            data=build_csv_bytes(filtered, categories, is_admin=is_admin),
            file_name="claimio_expense_report.csv",
            mime="text/csv",
            width="stretch",
        )

    donut_fig = build_category_donut_figure(filtered, categories)
    if donut_fig is not None:
        with st.container(border=True):
            st.markdown(
                '<div class="panel-title">Spend by Category</div>'
                '<div class="panel-sub">Distribution of filtered claims across expense categories</div>',
                unsafe_allow_html=True,
            )
            st.plotly_chart(donut_fig, width="stretch", config={"displayModeBar": False})

    render_clean_table(filtered, categories, show_user=is_admin)


def render_categories_page(visible_expenses, all_expenses, budgets, categories, is_admin):
    st.subheader("Categories")
    sorted_cats = bd.sort_categories(categories)
    rows = []
    for cat in sorted_cats:
        cat_items = [x for x in visible_expenses if bd.normalize_category(x, categories) == cat]
        rows.append({
            "Category": cat,
            "Type": "Default" if cat in bd.DEFAULT_CATEGORIES else "Custom",
            "Claims": len(cat_items),
            "Total (₹)": round(sum(x["amount"] for x in cat_items), 2),
        })
    st.dataframe(
        pd.DataFrame(rows),
        hide_index=True,
        width="stretch",
        column_config={"Total (₹)": st.column_config.NumberColumn("Total (₹)", format="₹%.2f")},
    )
    with st.container(border=True):
        with st.form("add_cat_form", clear_on_submit=True):
            raw = st.text_input("New Category Name", placeholder="e.g. Cloud Hosting, Hardware")
            if st.form_submit_button("Add Category", type="primary"):
                name = bd.format_category_name(raw)
                if not name or name.isdigit() or len(name) > 30:
                    st.error("Enter a valid category name (1-30 characters).")
                elif any(c.lower() == name.lower() for c in categories):
                    st.warning(f"'{name}' already exists.")
                else:
                    categories.append(name)
                    persist_categories(categories)
                    st.success(f"Added '{name}' (sorted A–Z above Others).")
                    st.rerun()


def render_employee_logs_page(all_expenses, current_user, categories, search_q):
    st.subheader("My Claims")
    my_expenses = bd.get_user_expenses(all_expenses, current_user["user_id"])
    if search_q:
        my_expenses = [x for x in my_expenses if search_q in str(x.get("description", "")).lower() or search_q in str(x.get("id", "")).lower()]
    render_clean_table(my_expenses, categories, show_user=False)
    editable = [x for x in my_expenses if bd.normalize_status(x) in (bd.STATUS_PENDING, bd.STATUS_REJECTED)]
    if editable:
        with st.container(border=True):
            e_map = {f"{x['id']} | {format_inr_exact(x['amount'])} | {bd.normalize_category(x, categories)}": x for x in editable}
            target = e_map[st.selectbox("Delete a Pending / Rejected Claim", list(e_map.keys()))]
            if st.button("Delete Claim", key=f"del_{target['id']}"):
                remove_file_safely(target.get("receipt_path"))
                all_expenses.remove(target)
                persist_expenses(all_expenses)
                st.success(f"Deleted {target['id']}.")
                st.rerun()


def render_about_page():
    st.subheader("About Claim.io")
    with st.container(border=True):
        st.markdown(
            "**Claim.io** is a corporate travel and field-expense management workspace built to simplify "
            "how companies track, review, and reimburse monthly employee expenses.\n\n"
            "When employees travel or work in the field, logging bills and chasing approvals often turns "
            "into messy spreadsheets and lost receipts. Claim.io brings the entire reimbursement cycle "
            "into one structured workspace:"
        )
        st.markdown(
            "- **For Employees:** Submit travel and field expenses in seconds, attach bill photos or PDFs, "
            "track your personal ₹5,000 monthly allowance, and follow every claim from submission to payout.\n"
            "- **For Travel & Finance Admins:** Monitor monthly spend across every team member, receive "
            "automatic alerts when a claim exceeds an employee's monthly cap, preview attached receipts, "
            "approve full or partial eligible amounts with manager comments, and export clean CSV reports.\n"
            "- **Built With:** Python, Streamlit, Plotly, salted PBKDF2-SHA256 authentication, and automated GitHub persistence.\n"
            "- **Currency & Timezone:** INR (`₹`) and IST (`UTC+05:30`).\n"
            "- **Demo Notice:** Built for educational and demonstration purposes. Please use a random demo password when registering."
        )


# --- Clean Unified Login / Sign Up Screen ---

def render_auth_screen(users, settings, all_expenses):
    company_name = bd.get_company_name(settings, users)
    _, center, _ = st.columns([0.85, 2.2, 0.85])
    with center:
        st.markdown(
            f'<div style="text-align:center;margin:1.3rem 0 0.9rem 0;">'
            f'<div style="display:inline-flex;align-items:center;gap:0.65rem;">'
            f'<span class="sb-logo">{CLAIMIO_LOGO_SVG}</span>'
            f'<span style="font-size:1.65rem;font-weight:800;color:{TEXT_DARK};letter-spacing:-0.025em;">'
            f'claim<span style="color:{MINT};font-weight:600;">.io</span></span>'
            f'</div>'
            f'<div style="font-size:0.78rem;color:{TEXT_MUTED};margin-top:0.25rem;">{html.escape(company_name)} · Travel &amp; expense workspace</div>'
            f'</div>',
            unsafe_allow_html=True,
        )

        st.markdown(
            '<div style="'
            'background-color:#261F0D;'
            'border:1px solid #7A5B14;'
            'border-left:4px solid #FBBF24;'
            'border-radius:12px;'
            'padding:1rem 1.2rem;'
            'margin-bottom:1.05rem;'
            'color:#FEF3C7;'
            'font-size:0.86rem;'
            'line-height:1.55;'
            '">'
            '<div style="font-weight:700;color:#FDE68A;margin-bottom:0.45rem;">'
            '⚠️ Educational Demo – Important Notice</div>'
            '<p style="margin:0 0 0.45rem 0;color:#FEF3C7;">'
            'This application has been developed strictly for educational and demonstration purposes.</p>'
            '<p style="margin:0 0 0.45rem 0;color:#FEF3C7;">'
            'You may enter your real name and personal email address while using the application. '
            'However, please do not use your actual personal or work passwords. '
            'Create a random password specifically for this demo.</p>'
            '<p style="margin:0;color:#FEF3C7;">'
            'Please be aware that your employee ID and submitted information may be connected to the '
            'application\'s backend, and the Admin Dashboard may be accessible to others for '
            'educational and demonstration purposes. Basic anonymous visit metrics (timestamp, '
            'device type, and IP address) are also recorded for demo analytics.</p>'
            '</div>',
            unsafe_allow_html=True,
        )

        with st.container(border=True):
            tab_login, tab_signup = st.tabs(["Login", "Sign Up"])

            with tab_login:
                with st.form("login_form"):
                    email = st.text_input("Email ID", placeholder="name@claimio.demo")
                    password = st.text_input("Password", type="password")
                    login_clicked = st.form_submit_button("Login", type="primary", width="stretch")
                if login_clicked:
                    cleaned = email.strip().lower()
                    matched = next(
                        (
                            u for u in users
                            if u.get("email", "").lower() == cleaned
                            and bd.verify_password(password, u.get("password_hash", ""))
                        ),
                        None,
                    )
                    if not matched:
                        st.error("Invalid email ID or password.")
                    else:
                        matched["last_login"] = datetime.now(bd.IST).strftime(bd.TIMESTAMP_FORMAT)
                        matched["login_count"] = int(matched.get("login_count", 0)) + 1
                        persist_users(users, f"Login {matched['user_id']}")
                        sync_user_activity_csv(users, all_expenses)
                        st.session_state["user_id"] = matched["user_id"]
                        st.session_state["nav_page"] = "overview"
                        st.rerun()

            with tab_signup:
                st.caption("Create a dummy employee account to submit expenses and track approvals.")
                with st.form("signup_form"):
                    full_name = st.text_input("Full Name", placeholder="e.g. Aarav Patel")
                    c1, c2 = st.columns(2)
                    email_raw = c1.text_input("Email ID", placeholder="aarav@example.demo")
                    username_raw = c2.text_input("Username", placeholder="3-20 chars, no spaces or '@'")
                    st.caption("Password rules: 8+ chars, uppercase, lowercase, number, special char (e.g. @), no spaces.")
                    p1, p2 = st.columns(2)
                    password = p1.text_input("Create Password", type="password")
                    confirm_pwd = p2.text_input("Confirm Password", type="password")
                    signup_clicked = st.form_submit_button("Sign Up", type="primary", width="stretch")
                if signup_clicked:
                    errors = []
                    if not full_name.strip():
                        errors.append("Full name cannot be empty.")
                    ok_e, email_res = bd.validate_email(email_raw)
                    if not ok_e:
                        errors.append(email_res)
                    elif bd.email_exists(users, email_res):
                        errors.append("An account with this email ID already exists.")
                    ok_u, user_res = bd.validate_username(username_raw)
                    if not ok_u:
                        errors.append(user_res)
                    elif bd.username_exists(users, user_res):
                        errors.append("That username is already taken.")
                    issues = bd.validate_password(password)
                    if issues:
                        errors.append("Password needs: " + ", ".join(issues) + ".")
                    elif password != confirm_pwd:
                        errors.append("Passwords do not match.")
                    if errors:
                        for err in errors:
                            st.error(err)
                    else:
                        new_user = {
                            "user_id": bd.generate_user_id(users, bd.ROLE_EMPLOYEE),
                            "name": full_name.strip(),
                            "username": user_res,
                            "email": email_res,
                            "password_hash": bd.hash_password(password),
                            "role": bd.ROLE_EMPLOYEE,
                            "company": company_name,
                            "registered_on": datetime.now(bd.IST).strftime(bd.TIMESTAMP_FORMAT),
                            "last_login": datetime.now(bd.IST).strftime(bd.TIMESTAMP_FORMAT),
                            "login_count": 1,
                        }
                        users.append(new_user)
                        persist_users(users, f"Register user {new_user['user_id']}")
                        save_registered_user_record(new_user)
                        sync_user_activity_csv(users, all_expenses)
                        st.session_state["user_id"] = new_user["user_id"]
                        st.session_state["nav_page"] = "overview"
                        st.rerun()

        with st.expander("Try Dummy Admin Login"):
            st.markdown(
                f"- **Dummy Admin (approvals & workspace overview):** `{DEMO_ADMIN_EMAIL}` · `{DEMO_ADMIN_PASSWORD}`\n"
                f"- **Employee Access:** Please register a new account in the **Sign Up** tab above."
            )


# --- Entry Point ---

def main():
    inject_theme_css()
    expenses, budgets, categories, users, settings, _ = load_state()
    log_visitor_once()
    company_name = bd.get_company_name(settings, users)

    active_user_id = st.session_state.get("user_id")
    current_user = next((u for u in users if u.get("user_id") == active_user_id), None)

    if current_user is None:
        st.session_state.pop("user_id", None)
        render_auth_screen(users, settings, expenses)
        render_feedback_popover(page_name="Login / Sign Up", current_user=None)
        return

    is_admin = current_user.get("role") == bd.ROLE_ADMIN
    visible_expenses = expenses if is_admin else bd.get_user_expenses(expenses, current_user["user_id"])
    pending_count = sum(1 for x in visible_expenses if bd.normalize_status(x) == bd.STATUS_PENDING)

    page = render_sidebar(current_user, company_name, is_admin, pending_count)
    page_titles = {
        "overview": "Overview",
        "approvals": "Approvals",
        "team": "Team",
        "budgets": "Budgets",
        "reports": "Reports",
        "categories": "Categories",
        "submit": "Submit Claim",
        "logs": "My Claims",
        "about": "About",
    }
    search_q = render_topbar(company_name, page_titles.get(page, "Overview"), current_user)

    if page == "overview":
        render_overview(visible_expenses, users, budgets, categories, current_user, is_admin, search_q)
    elif page == "submit":
        render_submit_page(expenses, current_user, categories)
    elif page == "approvals" and is_admin:
        render_approvals_page(expenses, current_user, categories, search_q)
    elif page == "team" and is_admin:
        render_team_page(users, expenses, categories)
    elif page == "budgets" and is_admin:
        render_budgets_page(budgets, categories)
    elif page == "reports":
        render_reports_page(visible_expenses, categories, is_admin, search_q)
    elif page == "categories":
        render_categories_page(visible_expenses, expenses, budgets, categories, is_admin)
    elif page == "logs" and not is_admin:
        render_employee_logs_page(expenses, current_user, categories, search_q)
    elif page == "about":
        render_about_page()

    render_feedback_popover(page_name=page_titles.get(page, "Overview"), current_user=current_user)


if __name__ == "__main__":
    main()
