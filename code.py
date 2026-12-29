"""Budget Daily — Dark-Forest Sidebar & Warm Cream Canvas Web UI with Feedback & NPS (imports core logic from budget_daily.py)."""

import csv
import html
import io
import json
import os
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
    page_title="budgetdaily — Expense workspace",
    page_icon="💼",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --- Demo Admin & Seed Configuration ---

DEMO_COMPANY_NAME = "Demo Corp"
DEMO_ADMIN_NAME = "Priya Nair"
DEMO_ADMIN_USERNAME = "demo_admin"
DEMO_ADMIN_EMAIL = "admin@budgetdaily.demo"
DEMO_ADMIN_PASSWORD = "Admin@1234"
DEMO_EMPLOYEE_PASSWORD = "User@1234"

FEEDBACK_FILE = os.path.join(bd.BASE_DIR, "feedback.json")

# --- Design Tokens (Deep Pine Sidebar + Warm Cream & Beige Canvas) ---

SIDEBAR_BG = "#051416"
SIDEBAR_CARD = "#0C2124"
SIDEBAR_ACTIVE = "#13373B"
SIDEBAR_BORDER = "#1B3B3F"
MINT = "#6EE7B7"
MINT_DARK = "#064E3B"
HERO_START = "#052E2B"
HERO_END = "#0F766E"

CANVAS_BG = "#F6F1E7"
CARD_BG = "#FAF6EE"
INPUT_BG = "#EFE7D8"
HEADER_BG = "#EAE0CE"
CARD_BORDER = "#D6C7B2"
INPUT_BORDER = "#CBB99F"
TEXT_DARK = "#2B2620"
TEXT_MUTED = "#6B6054"

TEAL_LINE = "#0F766E"
AMBER_BG = "#FEF3C7"
AMBER_INK = "#B45309"
BLUE_BG = "#DBEAFE"
BLUE_INK = "#1D4ED8"
LAVENDER_BG = "#EDE9FE"
LAVENDER_INK = "#6D28D9"
MINT_SOFT = "#D1FAE5"
RED_BG = "#FEE2E2"
RED_INK = "#B91C1C"


def inject_theme_css():
    st.markdown(f"""
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@500;600&display=swap');

        html, body, [class*="css"] {{
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
        }}
        .stApp,
        [data-testid="stAppViewContainer"],
        [data-testid="stMain"] {{
            background-color: {CANVAS_BG} !important;
            color: {TEXT_DARK} !important;
        }}
        header[data-testid="stHeader"] {{
            background: {CANVAS_BG} !important;
            height: 0.45rem;
        }}
        .block-container {{
            max-width: 1280px;
            padding-top: 1.05rem !important;
            padding-bottom: 4.5rem !important;
            padding-left: 2rem !important;
            padding-right: 2rem !important;
        }}

        /* --- Sidebar --- */
        section[data-testid="stSidebar"] {{
            background-color: {SIDEBAR_BG} !important;
            border-right: 1px solid {SIDEBAR_BORDER};
        }}
        section[data-testid="stSidebar"] > div:first-child {{
            padding-top: 1.15rem;
            padding-left: 0.9rem;
            padding-right: 0.9rem;
        }}
        section[data-testid="stSidebar"] * {{
            color: #E6EFEC;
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
            box-shadow: 0 4px 12px rgba(15, 118, 110, 0.2);
            flex-shrink: 0;
        }}
        .sb-title {{
            font-size: 1.08rem;
            font-weight: 800;
            letter-spacing: -0.02em;
            line-height: 1.15;
            color: #FAF6EE !important;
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
            background: #143D3B;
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
            color: #FAF6EE !important;
            line-height: 1.2;
        }}
        .sb-section-lbl {{
            font-size: 0.64rem;
            letter-spacing: 0.09em;
            text-transform: uppercase;
            color: #6B8883 !important;
            font-weight: 700;
            padding: 0 0.35rem;
            margin-bottom: 0.45rem;
        }}

        /* Sidebar nav buttons */
        section[data-testid="stSidebar"] .stButton > button {{
            background: transparent !important;
            border: 1px solid transparent !important;
            color: #B4C9C5 !important;
            border-radius: 10px !important;
            justify-content: flex-start !important;
            text-align: left !important;
            font-size: 0.86rem !important;
            font-weight: 500 !important;
            padding: 0.56rem 0.8rem !important;
            margin-bottom: 0.15rem !important;
        }}
        section[data-testid="stSidebar"] .stButton > button:hover {{
            background: rgba(255, 255, 255, 0.06) !important;
            color: #FAF6EE !important;
        }}
        section[data-testid="stSidebar"] .stButton > button[kind="primary"] {{
            background: {SIDEBAR_ACTIVE} !important;
            border: 1px solid #235854 !important;
            color: #FAF6EE !important;
            font-weight: 600 !important;
        }}

        .sb-help-card {{
            background: {SIDEBAR_CARD};
            border: 1px solid {SIDEBAR_BORDER};
            border-radius: 14px;
            padding: 0.95rem 0.95rem;
            margin-top: 1.6rem;
        }}
        .sb-help-title {{
            font-size: 0.84rem;
            font-weight: 700;
            color: #FAF6EE !important;
            margin: 0.35rem 0 0.2rem 0;
        }}
        .sb-help-text {{
            font-size: 0.74rem;
            color: #8CA6A2 !important;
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
            background: #174542;
            border: 1px solid #2A635F;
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
            color: #FAF6EE !important;
            line-height: 1.15;
        }}
        .sb-user-role {{
            font-size: 0.71rem;
            color: #8CA6A2 !important;
        }}

        /* --- Topbar --- */
        .topbar-crumb {{
            font-size: 0.92rem;
            color: {TEXT_MUTED};
            padding-top: 0.48rem;
        }}
        .topbar-crumb strong {{
            color: {TEXT_DARK};
            font-weight: 700;
        }}
        .topbar-date {{
            display: inline-flex;
            align-items: center;
            gap: 0.4rem;
            font-size: 0.82rem;
            font-weight: 500;
            color: {TEXT_MUTED};
            padding-top: 0.5rem;
            white-space: nowrap;
        }}
        .topbar-avatar {{
            width: 32px;
            height: 32px;
            border-radius: 999px;
            background: {SIDEBAR_BG};
            color: #FAF6EE;
            font-size: 0.74rem;
            font-weight: 700;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            margin-top: 0.25rem;
        }}
        .topbar-divider {{
            border-top: 1px solid {CARD_BORDER};
            margin: 0.55rem 0 1.05rem 0;
        }}

        /* Status Strip */
        .status-strip {{
            background: {HEADER_BG};
            border: 1px solid {CARD_BORDER};
            border-radius: 12px;
            padding: 0.68rem 1.05rem;
            font-size: 0.84rem;
            color: {TEXT_DARK};
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-bottom: 1.05rem;
        }}

        /* Hero Banner */
        .hero-box {{
            background: linear-gradient(125deg, {HERO_START} 0%, {HERO_END} 60%, #0A6E60 100%);
            border-radius: 18px;
            padding: 1.85rem 2.1rem;
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 1.5rem;
            margin-bottom: 1.15rem;
            box-shadow: 0 10px 26px rgba(3, 59, 52, 0.14);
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
            color: #FAF6EE;
            letter-spacing: -0.025em;
            line-height: 1.15;
            margin: 0;
        }}
        .hero-sub {{
            font-size: 0.92rem;
            color: rgba(250, 246, 238, 0.86);
            margin: 0.4rem 0 1.2rem 0;
        }}
        .hero-btn-ghost {{
            display: inline-flex;
            align-items: center;
            gap: 0.5rem;
            background: {CARD_BG};
            color: {HERO_START};
            font-size: 0.84rem;
            font-weight: 700;
            padding: 0.58rem 1.15rem;
            border-radius: 10px;
            text-decoration: none;
        }}
        .hero-glass {{
            min-width: 265px;
            background: rgba(250, 246, 238, 0.11);
            border: 1px solid rgba(250, 246, 238, 0.22);
            border-radius: 14px;
            padding: 1.15rem 1.25rem;
            backdrop-filter: blur(8px);
        }}
        .hg-label {{
            font-size: 0.66rem;
            font-weight: 700;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            color: rgba(250, 246, 238, 0.8);
        }}
        .hg-pct {{
            font-size: 2.15rem;
            font-weight: 800;
            color: #FAF6EE;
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
            background: rgba(250, 246, 238, 0.22);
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
            color: rgba(250, 246, 238, 0.86);
        }}

        /* KPI Cards */
        .kpi-card {{
            background: {CARD_BG};
            border: 1px solid {CARD_BORDER};
            border-radius: 14px;
            padding: 1.15rem 1.2rem;
            box-shadow: 0 2px 6px rgba(43, 38, 32, 0.04);
            height: 100%;
        }}
        .kpi-top {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-bottom: 0.75rem;
        }}
        .kpi-label {{
            font-size: 0.82rem;
            font-weight: 500;
            color: {TEXT_MUTED};
        }}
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
            color: {TEXT_DARK};
            line-height: 1.15;
            margin-bottom: 0.3rem;
        }}
        .kpi-sub {{
            font-size: 0.75rem;
            color: {TEXT_MUTED};
        }}

        /* Content Panels */
        .panel-card {{
            background: {CARD_BG};
            border: 1px solid {CARD_BORDER};
            border-radius: 16px;
            padding: 1.25rem 1.35rem;
            box-shadow: 0 2px 6px rgba(43, 38, 32, 0.04);
            margin-bottom: 0.85rem;
        }}
        .panel-title {{
            font-size: 1.05rem;
            font-weight: 700;
            color: {TEXT_DARK};
            margin: 0;
        }}
        .panel-sub {{
            font-size: 0.78rem;
            color: {TEXT_MUTED};
            margin: 0.15rem 0 0 0;
        }}
        .bud-row {{
            margin-top: 0.95rem;
        }}
        .bud-row:first-child {{
            margin-top: 0.55rem;
        }}
        .bud-top {{
            display: flex;
            justify-content: space-between;
            align-items: baseline;
            margin-bottom: 0.34rem;
        }}
        .bud-name {{
            font-size: 0.85rem;
            font-weight: 600;
            color: {TEXT_DARK};
        }}
        .bud-amt {{
            font-size: 0.8rem;
            color: {TEXT_MUTED};
            font-family: 'JetBrains Mono', monospace;
        }}
        .bud-amt strong {{
            color: {TEXT_DARK};
            font-weight: 700;
        }}
        .bud-track {{
            width: 100%;
            height: 8px;
            background: {HEADER_BG};
            border-radius: 999px;
            overflow: hidden;
        }}
        .bud-fill {{
            height: 100%;
            background: {TEAL_LINE};
            border-radius: 999px;
        }}
        .bud-fill.warn {{
            background: {AMBER_INK};
        }}
        .bud-fill.over {{
            background: {RED_INK};
        }}
        .bud-foot {{
            display: flex;
            justify-content: space-between;
            font-size: 0.72rem;
            color: {TEXT_MUTED};
            margin-top: 0.25rem;
        }}

        /* Clean Ledger Table */
        .tbl-wrap {{
            background: {CARD_BG};
            border: 1px solid {CARD_BORDER};
            border-radius: 14px;
            overflow-x: auto;
        }}
        table.clean-tbl {{
            width: 100%;
            border-collapse: collapse;
            font-size: 0.83rem;
        }}
        table.clean-tbl thead tr {{
            background: {HEADER_BG};
            border-bottom: 1px solid {CARD_BORDER};
        }}
        table.clean-tbl th {{
            text-align: left;
            font-size: 0.68rem;
            font-weight: 700;
            letter-spacing: 0.05em;
            text-transform: uppercase;
            color: {TEXT_MUTED};
            padding: 0.75rem 0.95rem;
            white-space: nowrap;
        }}
        table.clean-tbl th.num, table.clean-tbl td.num {{
            text-align: right;
        }}
        table.clean-tbl td {{
            padding: 0.76rem 0.95rem;
            border-bottom: 1px solid #E6DCCB;
            color: {TEXT_DARK};
            vertical-align: middle;
        }}
        table.clean-tbl tbody tr:last-child td {{
            border-bottom: none;
        }}
        table.clean-tbl tbody tr:hover {{
            background: #F3ECE0;
        }}
        .mono {{
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.76rem;
        }}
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

        /* --- Warm Cream & Beige Container / Form / Widget Overrides (Zero harsh white) --- */
        div[data-testid="stVerticalBlockBorderWrapper"],
        div[data-testid="stForm"] {{
            background-color: {CARD_BG} !important;
            border: 1px solid {CARD_BORDER} !important;
            border-radius: 14px !important;
            box-shadow: 0 2px 8px rgba(43, 38, 32, 0.04) !important;
        }}

        /* Labels, captions, markdown text */
        .stApp p, .stApp li, .stApp span {{
            color: {TEXT_DARK};
        }}
        div[data-testid="stWidgetLabel"] label,
        div[data-testid="stWidgetLabel"] p,
        div[data-testid="stTextInput"] label,
        div[data-testid="stTextInput"] label p,
        div[data-testid="stTextArea"] label,
        div[data-testid="stTextArea"] label p,
        div[data-testid="stNumberInput"] label,
        div[data-testid="stNumberInput"] label p,
        div[data-testid="stSelectbox"] label,
        div[data-testid="stSelectbox"] label p,
        div[data-testid="stSlider"] label,
        div[data-testid="stSlider"] label p {{
            color: {TEXT_DARK} !important;
            font-weight: 600 !important;
        }}
        div[data-testid="stCaptionContainer"],
        div[data-testid="stCaptionContainer"] p {{
            color: {TEXT_MUTED} !important;
        }}

        /* Text, password, textarea & number inputs — single clean beige box */
        div[data-baseweb="input"],
        div[data-baseweb="textarea"] {{
            background-color: {INPUT_BG} !important;
            border: 1px solid {INPUT_BORDER} !important;
            border-radius: 10px !important;
            overflow: hidden !important;
        }}
        div[data-baseweb="input"]:focus-within,
        div[data-baseweb="textarea"]:focus-within {{
            border-color: {HERO_END} !important;
            box-shadow: 0 0 0 2
