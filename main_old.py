import streamlit as st
import pandas as pd
from datetime import datetime
import base64
import requests
from streamlit_autorefresh import st_autorefresh
import json
import altair as alt
import numpy as np
from data_analysis_page import render_data_analysis
from dashboard_page import render_dashboard
from realtime_page import render_realtime
import firebase_admin
from firebase_admin import credentials, db as firebase_db

data_soure = "local"  # local | remote | firebase
admin_usr = "admin"
admin_pwd = "1234"

FIREBASE_URL = "https://waterdata-9022c-default-rtdb.firebaseio.com"  # Firebase Realtime DB URL

# Init Firebase only once (skip if using local mode)
if data_soure == "firebase" and not firebase_admin._apps:
    cred = credentials.Certificate("./lib/firebase-key.json")
    firebase_admin.initialize_app(cred, {"databaseURL": FIREBASE_URL})

if "show_notifications" not in st.session_state:
    st.session_state.show_notifications = False

st_autorefresh(interval=10_000, key="data_refresh") 


@st.cache_data(ttl=10)
def load_dataV2():
    try:
        if data_soure == "local":
            # ── Arduino UNO mode: read offline-dataset.json filled by arduino_bridge.py ──
            with open("offline-dataset.json", "r", errors="ignore") as f:
                data = json.load(f)
            feeds = data.get("feeds", [])

        elif data_soure == "firebase":
            # ── Firebase mode: reads from Realtime DB ──
            snapshot = firebase_db.reference("/sensors/history").get()
            feeds = list(snapshot.values()) if snapshot else []

        else:
            # ── Remote ThingSpeak mode ──
            url = "https://api.thingspeak.com/channels/3058451/feeds.json"
            response = requests.get(url, timeout=30)
            feeds = response.json().get("feeds", [])

        if not feeds:
            st.warning("No data yet. Make sure arduino_bridge.py is running.")
            return pd.DataFrame()

        df = pd.DataFrame(feeds)

        # Ensure all expected columns exist
        for col in ["Temperature", "TDS", "pH", "Conductivity", "Turbidity", "DO"]:
            if col not in df.columns:
                df[col] = 0

        df["Temperature"]  = pd.to_numeric(df["Temperature"],  errors="coerce")
        df["TDS"]          = pd.to_numeric(df["TDS"],          errors="coerce")
        df["pH"]           = pd.to_numeric(df["pH"],           errors="coerce")
        df["Conductivity"] = pd.to_numeric(df["Conductivity"], errors="coerce")
        df["Turbidity"]    = pd.to_numeric(df["Turbidity"],    errors="coerce")
        df["DO"]           = pd.to_numeric(df["DO"],           errors="coerce")
        df["created_at"]   = pd.to_datetime(df["created_at"],  errors="coerce")
        df = df.sort_values("created_at").reset_index(drop=True)
        return df

    except FileNotFoundError:
        st.error("offline-dataset.json not found. Start arduino_bridge.py first.")
        return pd.DataFrame()
    except Exception as e:
        st.error(f"Data Error: {e}")
        return pd.DataFrame()


class waterDash:
    def __init__(self):
        pass

    def run(self):
        if "logged_in" not in st.session_state:
            st.session_state.logged_in = False
        self.auth()

    def auth(self):
        if st.session_state.logged_in:
            self.dash_page()
        else:
            self.login_page()

    def set_bg(self, local_img):
        with open(local_img, "rb") as f:
            data = f.read()
        encoded = base64.b64encode(data).decode()
        st.markdown(
            f"""
            <style>
            .stApp {{
                background-image: url("data:image/png;base64,{encoded}");
                background-size: cover;
                background-position: center;
                background-attachment: fixed;
            }}
            </style>
            """,
            unsafe_allow_html=True,
        )

    def getLocalImg(self, local_img):
        with open(local_img, "rb") as f:
            data = f.read()
        encoded = base64.b64encode(data).decode()
        return f"data:image/png;base64,{encoded}"

    def set_css(self, theme="dark"):
        is_dark = theme == "dark"

        # ── Palette ──────────────────────────────────────────────
        if is_dark:
            app_bg          = "#0a0f1e"
            sidebar_from    = "rgba(10,20,50,0.55)"
            sidebar_to      = "rgba(5,12,35,0.70)"
            glass_border    = "rgba(100,180,255,0.18)"
            glass_shine     = "rgba(255,255,255,0.06)"
            text_color      = "#e8f0ff"
            text_secondary  = "#7090b8"
            card_bg         = "rgba(15,25,60,0.60)"
            input_bg        = "rgba(20,35,80,0.70)"
            border_color    = "rgba(80,140,255,0.20)"
            accent          = "#38bdf8"
            accent2         = "#818cf8"
            glow            = "rgba(56,189,248,0.25)"
            nav_active_bg   = "rgba(56,189,248,0.18)"
            nav_active_text = "#38bdf8"
            nav_hover_bg    = "rgba(255,255,255,0.07)"
            orb1            = "rgba(56,189,248,0.18)"
            orb2            = "rgba(129,140,248,0.15)"
            orb3            = "rgba(34,211,238,0.12)"
            toggle_bg       = "rgba(56,189,248,0.15)"
            toggle_border   = "#38bdf8"
            toggle_text     = "#38bdf8"
            status_ok_bg    = "rgba(16,185,129,0.15)"
            status_ok_text  = "#34d399"
            status_ok_bdr   = "rgba(52,211,153,0.30)"
            status_err_bg   = "rgba(239,68,68,0.12)"
            status_err_text = "#f87171"
            status_err_bdr  = "rgba(248,113,113,0.30)"
        else:
            app_bg          = "#e8f4fd"
            sidebar_from    = "rgba(255,255,255,0.70)"
            sidebar_to      = "rgba(220,240,255,0.85)"
            glass_border    = "rgba(0,120,220,0.18)"
            glass_shine     = "rgba(255,255,255,0.60)"
            text_color      = "#1a2a4a"
            text_secondary  = "#5070a0"
            card_bg         = "rgba(255,255,255,0.75)"
            input_bg        = "rgba(230,242,255,0.80)"
            border_color    = "rgba(0,100,200,0.15)"
            accent          = "#0077cc"
            accent2         = "#6366f1"
            glow            = "rgba(0,119,204,0.20)"
            nav_active_bg   = "rgba(0,119,204,0.12)"
            nav_active_text = "#0077cc"
            nav_hover_bg    = "rgba(0,80,160,0.07)"
            orb1            = "rgba(0,119,204,0.12)"
            orb2            = "rgba(99,102,241,0.10)"
            orb3            = "rgba(6,182,212,0.10)"
            toggle_bg       = "rgba(0,119,204,0.10)"
            toggle_border   = "#0077cc"
            toggle_text     = "#0077cc"
            status_ok_bg    = "rgba(16,185,129,0.10)"
            status_ok_text  = "#059669"
            status_ok_bdr   = "rgba(5,150,105,0.25)"
            status_err_bg   = "rgba(239,68,68,0.08)"
            status_err_text = "#dc2626"
            status_err_bdr  = "rgba(220,38,38,0.25)"

        st.markdown(f"""
        <style>
        /* ═══════════════════════════════════════════════
           BASE RESETS
        ═══════════════════════════════════════════════ */
        html {{ color-scheme: normal; }}

        .stApp {{
            background: {app_bg} !important;
        }}
        div > button > span > span {{
            color: {text_color}!important;
        }}
        .stMain, .stMainBlockContainer {{
            background-color: transparent !important;
            padding-left: 20px;
            padding-right: 15px;
            padding-top: 5px;
            padding-bottom: 5px;
        }}
        .stAppDeployButton, #MainMenu {{ display: none; }}
        .stAppHeader {{ width: 0px; }}

        body, .stMarkdown, .stText, p, h1, h2, h3, h4, h5, h6,
        label, .stRadio label, .stSelectbox label {{
            color: {text_color} !important;
        }}

        /* ═══════════════════════════════════════════════
           ANIMATED BACKGROUND ORBS  (main area)
        ═══════════════════════════════════════════════ */
        .stApp::before {{
            content: "";
            position: fixed;
            inset: 0;
            pointer-events: none;
            background:
                radial-gradient(ellipse 600px 500px at 15% 20%, {orb1}, transparent 70%),
                radial-gradient(ellipse 500px 400px at 80% 70%, {orb2}, transparent 70%),
                radial-gradient(ellipse 400px 350px at 55% 45%, {orb3}, transparent 70%);
            animation: orbDrift 18s ease-in-out infinite alternate;
            z-index: 0;
        }}
        @keyframes orbDrift {{
            0%   {{ transform: translate(0,0) scale(1); }}
            50%  {{ transform: translate(30px,-20px) scale(1.05); }}
            100% {{ transform: translate(-20px,15px) scale(0.97); }}
        }}

        /* ═══════════════════════════════════════════════
           GLASSMORPHISM SIDEBAR
        ═══════════════════════════════════════════════ */
        [data-testid="stSidebar"] {{
            background: linear-gradient(160deg, {sidebar_from}, {sidebar_to}) !important;
            backdrop-filter: blur(28px) saturate(180%) !important;
            -webkit-backdrop-filter: blur(28px) saturate(180%) !important;
            border-right: 1px solid {glass_border} !important;
            box-shadow: 4px 0 40px rgba(0,0,0,0.18), inset -1px 0 0 {glass_shine} !important;
            position: relative;
            overflow: hidden;
        }}

        /* Sidebar inner glow strip */
        [data-testid="stSidebar"]::before {{
            content: "";
            position: absolute;
            top: 0; left: 0; right: 0;
            height: 3px;
            background: linear-gradient(90deg, transparent, {accent}, {accent2}, transparent);
            opacity: 0.8;
        }}

        /* Sidebar shimmer orb */
        [data-testid="stSidebar"]::after {{
            content: "";
            position: absolute;
            width: 280px;
            height: 280px;
            border-radius: 50%;
            background: radial-gradient(circle, {orb1} 0%, transparent 70%);
            bottom: -80px;
            right: -80px;
            pointer-events: none;
            animation: sideOrb 10s ease-in-out infinite alternate;
        }}
        @keyframes sideOrb {{
            0%   {{ transform: translate(0,0) scale(1); opacity:0.6; }}
            100% {{ transform: translate(-20px,-20px) scale(1.2); opacity:1; }}
        }}

        [data-testid="stSidebarHeader"] {{
            margin-top: 17px;
            height: 0px;
            margin-bottom: 0px;
        }}

        .stSidebar .stMarkdown, .stSidebar p,
        .stSidebar h3, .stSidebar label {{
            color: {text_color} !important;
        }}

        /* ── Logo banner inside sidebar ── */
        .sidebar-logo {{
            display: flex;
            align-items: center;
            gap: 10px;
            padding: 18px 16px 14px;
            border-bottom: 1px solid {glass_border};
            margin-bottom: 12px;
        }}
        .sidebar-logo .logo-icon {{
            font-size: 28px;
            filter: drop-shadow(0 0 8px {glow});
        }}
        .sidebar-logo .logo-text {{
            font-size: 15px;
            font-weight: 700;
            color: {text_color} !important;
            line-height: 1.2;
        }}
        .sidebar-logo .logo-sub {{
            font-size: 10px;
            color: {text_secondary} !important;
            letter-spacing: 1px;
            text-transform: uppercase;
        }}

        /* ── Section headers ── */
        .sidebar-section-title {{
            font-size: 10px;
            font-weight: 700;
            letter-spacing: 2px;
            text-transform: uppercase;
            color: {text_secondary} !important;
            padding: 10px 4px 4px;
            margin-bottom: 2px;
        }}

        /* ── Nav radio pills ── */
        [data-testid="stSidebar"] .stRadio > div {{
            gap: 4px;
        }}
        [data-testid="stSidebar"] .stRadio label {{
            display: flex !important;
            align-items: center !important;
            padding: 9px 14px !important;
            border-radius: 10px !important;
            cursor: pointer !important;
            transition: all 0.2s ease !important;
            font-size: 13.5px !important;
            font-weight: 500 !important;
            color: {text_color} !important;
            border: 1px solid transparent !important;
        }}
        [data-testid="stSidebar"] .stRadio label:hover {{
            background: {nav_hover_bg} !important;
            border-color: {glass_border} !important;
        }}
        [data-testid="stSidebar"] .stRadio label[data-checked="true"],
        [data-testid="stSidebar"] .stRadio label[aria-checked="true"] {{
            background: {nav_active_bg} !important;
            border-color: {accent} !important;
            color: {nav_active_text} !important;
            box-shadow: 0 0 12px {glow} !important;
        }}
        /* hide default radio dot */
        [data-testid="stSidebar"] .stRadio input[type="radio"] {{
            display: none !important;
        }}

        /* ── Sidebar selectbox ── */
        [data-testid="stSidebar"] div[data-baseweb="select"] > div {{
            background: {input_bg} !important;
            border: 1px solid {glass_border} !important;
            border-radius: 10px !important;
            color: {text_color} !important;
            backdrop-filter: blur(10px);
        }}

        /* ── Status badges ── */
        .status-badge {{
            display: flex;
            align-items: center;
            gap: 8px;
            padding: 8px 12px;
            border-radius: 10px;
            font-size: 12.5px;
            font-weight: 600;
            margin-bottom: 6px;
            border: 1px solid;
            backdrop-filter: blur(10px);
        }}
        .status-ok {{
            background: {status_ok_bg};
            color: {status_ok_text};
            border-color: {status_ok_bdr};
        }}
        .status-err {{
            background: {status_err_bg};
            color: {status_err_text};
            border-color: {status_err_bdr};
        }}

        /* ── Divider ── */
        .glass-divider {{
            height: 1px;
            background: linear-gradient(90deg, transparent, {glass_border}, transparent);
            margin: 10px 0;
            border: none;
        }}

        /* ── Sidebar buttons (notifications / logout / theme) ── */
        [data-testid="stSidebar"] .stButton > button {{
            width: 100% !important;
            background: {input_bg} !important;
            border: 1px solid {glass_border} !important;
            color: {text_color} !important;
            border-radius: 10px !important;
            font-size: 13px !important;
            font-weight: 500 !important;
            padding: 8px 14px !important;
            transition: all 0.2s ease !important;
            backdrop-filter: blur(10px);
        }}
        [data-testid="stSidebar"] .stButton > button:hover {{
            background: {nav_hover_bg} !important;
            border-color: {accent} !important;
            box-shadow: 0 0 12px {glow} !important;
            transform: translateY(-1px);
        }}

        /* ── Dark/Light TOGGLE button (special accent) ── */
        [data-testid="stSidebar"] .stButton > button[kind="secondary"],
        .theme-toggle-btn button {{
            background: {toggle_bg} !important;
            border: 1px solid {toggle_border} !important;
            color: {toggle_text} !important;
            font-weight: 700 !important;
            letter-spacing: 0.5px;
            box-shadow: 0 0 14px {glow} !important;
        }}

        /* ═══════════════════════════════════════════════
           GLASSMORPHISM CARDS  (main content)
        ═══════════════════════════════════════════════ */
        .v-card {{
            border-radius: 20px;
            background: {card_bg} !important;
            backdrop-filter: blur(35px) saturate(150%);
            -webkit-backdrop-filter: blur(35px) saturate(150%);
            border: 1px solid {glass_border};
            box-shadow: 0 8px 40px rgba(0,0,0,0.18), inset 0 1px 0 {glass_shine};
            overflow: hidden;
            transition: transform 0.25s ease, box-shadow 0.25s ease;
        }}
        .v-card:hover {{
            transform: translateY(-2px);
            box-shadow: 0 14px 50px rgba(0,0,0,0.25), 0 0 0 1px {accent} 22, inset 0 1px 0 {glass_shine};
        }}

        div[data-testid="metric-container"] {{
            background: {card_bg} !important;
            border-radius: 14px;
            padding: 14px 18px;
            border: 1px solid {glass_border};
            backdrop-filter: blur(20px);
            box-shadow: 0 4px 24px rgba(0,0,0,0.12);
            transition: transform 0.2s;
        }}
        div[data-testid="metric-container"]:hover {{
            transform: translateY(-2px);
        }}

        /* ═══════════════════════════════════════════════
           INPUT FIELDS
        ═══════════════════════════════════════════════ */
        .stTextInput input, div[data-baseweb="select"] > div {{
            background-color: {input_bg} !important;
            color: {text_color} !important;
            border-color: {border_color} !important;
            border-radius: 10px !important;
        }}

        /* ═══════════════════════════════════════════════
           DATAFRAME
        ═══════════════════════════════════════════════ */
        .stDataFrame, .stDataFrame table, [data-testid="stDataFrame"] {{
            background-color: {card_bg} !important;
            color: {text_color} !important;
            border-radius: 12px;
        }}

        /* ═══════════════════════════════════════════════
           MISC LAYOUT
        ═══════════════════════════════════════════════ */
        .blur-card-container {{
            margin-top: 10px;
            display: flex;
            padding: 10px;
            flex-wrap: wrap;
            justify-content: center;
            position: relative;
        }}
        .v-row {{ justify-content: center; }}
        .ltitle {{
            display: flex;
            justify-content: center;
        }}
        .ltitle p {{ font-size: 15px; }}
        .card-title {{
            vertical-align: inherit;
            font-size: 45px;
        }}
        .text-caption {{
            justify-self: center;
            font-family: cursive;
            font-size: 18px !important;
        }}
        .cardIcon {{
            position: absolute;
            right: 11px;
            width: 70px;
        }}

        /* ═══════════════════════════════════════════════
           FLOATING ORBS (login / global decoration)
        ═══════════════════════════════════════════════ */
        .circle {{
            position: absolute;
            border-radius: 50%;
        }}
        .circles {{
            position: absolute;
            height: 270px;
            width: 450px;
            top: 50%;
            left: 50%;
            transform: translate(-50%, -50%);
            z-index: 0;
        }}
        @keyframes float {{
            0%   {{ transform: rotateX(0deg) translateY(0px); }}
            50%  {{ transform: rotateX(0deg) translateY(10px) translateX(5px); }}
            100% {{ transform: rotateX(0deg) translateY(0px) translateX(1px); }}
        }}
        .circle-1 {{
            height:300px; width:300px;
            top:100px; left:-50px; opacity:0.8;
            animation: float 6s cubic-bezier(.54,.085,.5,.92) 3.5s infinite alternate;
            background: rgba(0,119,182,0.25);
        }}
        .circle-2 {{
            height:240px; width:240px;
            bottom:40px; right:-100px; opacity:0.8;
            animation: float 6s cubic-bezier(.54,.085,.5,.92) 2s infinite alternate;
            background: rgba(0,180,216,0.25);
        }}
        .circle-3 {{
            height:540px; width:540px;
            top:10px; right:-500px; opacity:0.8;
            animation: float 6s cubic-bezier(.54,.085,.5,.92) 2s infinite alternate;
            background: rgba(72,202,228,0.25);
        }}
        .circle-4 {{
            height:440px; width:440px;
            bottom:-150px; right:500px; opacity:0.8;
            animation: float 6s cubic-bezier(.54,.085,.5,.92) 2s infinite alternate;
            background: rgba(144,224,239,0.20);
        }}

        .st-emotion-cache-r7ut5z h4 {{ padding: 0 !important; }}
        .st-emotion-cache-8ezv7j {{ margin-left: 0 !important; }}
        </style>
        """, unsafe_allow_html=True)

    # ────────────────────────────────────────────────────────────
    #  NOTIFICATION MODAL
    # ────────────────────────────────────────────────────────────
    def dialog_closed():
        st.session_state.show_notifications = False

    @st.dialog("🔔 Water Quality Alerts", on_dismiss=dialog_closed)
    def notification_modal(self):
        st.markdown("### Real-Time System Notifications")
        for n in st.session_state.notifications[-15:]:
            if n["type"] == "info":
                st.info(f"ℹ️ {n['msg']}  \n🕒 {n['time']}")
            elif n["type"] == "warning":
                st.warning(f"⚠️ {n['msg']}  \n🕒 {n['time']}")
            elif n["type"] == "error":
                st.error(f"🚨 {n['msg']}  \n🕒 {n['time']}")
            elif n["type"] == "system":
                st.success(f"⚙️ {n['msg']}  \n🕒 {n['time']}")
        st.divider()

    # ────────────────────────────────────────────────────────────
    #  LOGIN PAGE
    # ────────────────────────────────────────────────────────────
    def login_page(self):
        self.set_bg("assets/img/6.jpg")
        st.markdown("""
        <style>
        .stAppHeader { display: none; }
        .ltitle { display: flex; justify-content: center; }
        .ltitle p { font-size: 15px; }
        </style>""", unsafe_allow_html=True)

        st.markdown('<div class="ltitle"><h1>Water Quality Monitoring System</h1></div>', unsafe_allow_html=True)
        st.markdown('<div class="ltitle"><h4>Smart platform enabling real-time water quality monitoring using IoT sensors and an interactive dashboard.</h4></div>', unsafe_allow_html=True)

        col1, col2, col3 = st.columns(3)
        with col2:
            username = st.text_input("Username", width=300)
            password = st.text_input("Password", type="password", width=300)
            if st.button("Login", width=300):
                if username == admin_usr and password == admin_pwd:
                    st.session_state.logged_in = True
                    st.rerun()
                else:
                    st.error("Invalid login")

        st.markdown("""
        <style>
        .footer {
            position: fixed; left: 0; bottom: 0; width: 100%;
            background-color: #0e111785; color: white;
            text-align: center; padding: 10px; font-size: 14px;
        }
        </style>
        <div class="footer">
            Developed by <b>Ourabah Sanaa </b><br>
            Master – Industrial Computer Science<br>
            University of Oran 1
        </div>""", unsafe_allow_html=True)

    # ────────────────────────────────────────────────────────────
    #  HELPER UTILITIES
    # ────────────────────────────────────────────────────────────
    def add_notification(self, msg, type="info"):
        st.toast(msg)
        st.session_state.notifications.append({
            "type": type,
            "msg": msg,
            "time": datetime.now().strftime('%H:%M:%S')
        })

    def get_base64(self, file_path):
        with open(file_path, "rb") as f:
            data = f.read()
        return base64.b64encode(data).decode()

    # ────────────────────────────────────────────────────────────
    #  DASHBOARD PAGE
    # ────────────────────────────────────────────────────────────
    def dash_page(self):
        if "notifications" not in st.session_state:
            st.session_state.notifications = []
        if "theme" not in st.session_state:
            st.session_state.theme = "dark"

        self.set_css(st.session_state.theme)

        self.df = load_dataV2()
        
        if not self.df.empty:
            self.time        = self.df["created_at"].iloc[-1]
            self.temperature = self.df["Temperature"].iloc[-1]
            self.ph          = self.df["pH"].iloc[-1]
            self.turbidity   = self.df["Turbidity"].iloc[-1]
            self.tds         = self.df["TDS"].iloc[-1]
            self.conductivity= self.df["Conductivity"].iloc[-1]
            self.do          = self.df["DO"].iloc[-1]
        else:
            st.markdown("<h3 style='text-align:center; color:#f87171;'>No data available</h3>", unsafe_allow_html=True)
            return

        st.set_page_config(
            page_title="Water Quality Monitoring",
            page_icon="💧",
            layout="wide",
            initial_sidebar_state="auto",
        )

        # ══════════════════════════════════════════════
        #  SIDEBAR
        # ══════════════════════════════════════════════
        is_dark = st.session_state.theme == "dark"

        # ── Logo banner ──
        st.sidebar.markdown(f"""
        <div class="sidebar-logo">
            <span class="logo-icon">💧</span>
            <div>
                <div class="logo-text">AquaMonitor</div>
                <div class="logo-sub">Water Quality System</div>
            </div>
        </div>
        """, unsafe_allow_html=True)

        # ── Notifications button ──
        #notif_count = min(len(st.session_state.notifications), 15)
        #notif_label = f"🔔  Alerts  {'🔴' if notif_count else '⚪'}  {notif_count}"
        #if st.sidebar.button(notif_label, key="notif"):
        #    st.session_state.show_notifications = True
#
        #if st.session_state.show_notifications:
        #    self.notification_modal()

        # ── Nav menu ──
        st.sidebar.markdown('<div class="sidebar-section-title">Navigation</div>', unsafe_allow_html=True)
        menu_option = st.sidebar.radio(
            "Navigate to",
            ["🏠  Dashboard", "📡  Real-Time Data", "📊  Data Analysis"],
            index=0,
            label_visibility="collapsed"
        )

        st.sidebar.markdown('<hr class="glass-divider">', unsafe_allow_html=True)

        # ── System status ──
        st.sidebar.markdown('<div class="sidebar-section-title">System Status</div>', unsafe_allow_html=True)
        st.sidebar.markdown("""
        <div class="status-badge status-ok">🟢  Online — Connected</div>
        <div class="status-badge status-err">🔴  Sensors: 4 active</div>
        """, unsafe_allow_html=True)

        st.sidebar.markdown('<hr class="glass-divider">', unsafe_allow_html=True)

        # ── Theme toggle (Dark / Light) ──
        theme_label = "☀️  Switch to Light Mode" if is_dark else "🌙  Switch to Dark Mode"
        st.sidebar.markdown('<div class="sidebar-section-title">Appearance</div>', unsafe_allow_html=True)
        if st.sidebar.button(theme_label, key="theme_toggle"):
            st.session_state.theme = "light" if is_dark else "dark"
            st.rerun()

        st.sidebar.markdown('<hr class="glass-divider">', unsafe_allow_html=True)

        # ── Logout ──
        if st.sidebar.button("🚪  Logout", key="logout"):
            st.session_state.show_notifications = False
            st.session_state.logged_in = False
            st.rerun()

        # ── Footer info ──
        st.sidebar.markdown(f"""
        <div style="margin-top:18px; text-align:center; font-size:10px;
                    color: {'#5070a0' if not is_dark else '#4a6080'}; padding: 0 8px;">
            AquaMonitor v2.0<br>
            University of Oran 1<br>
            © 2025 Ourabah Sanaa 
        </div>
        """, unsafe_allow_html=True)

        # ══════════════════════════════════════════════
        #  MAIN CONTENT
        # ══════════════════════════════════════════════
        #time = pd.date_range(start=self.time, periods=len(self.df), freq="s")
        #data = pd.DataFrame({
        #    "Time": time,
        #    "Temperature": self.temperature,
        #    "pH": self.ph,
        #    "DO": self.do,
        #    "Turbidity": self.turbidity,
        #    "Conductivity": self.conductivity,
        #    "TDS": self.tds
        #})

        # Normalise menu label (strip extra spaces)
        menu_clean = menu_option.strip()

        if "Dashboard" in menu_clean:
            render_dashboard(self.df, st.session_state.theme)

        elif "Real-Time" in menu_clean:
            render_realtime(self.df, st.session_state.theme)

        elif "Data Analysis" in menu_clean:
            render_data_analysis(self.df, st.session_state.theme)


if __name__ == "__main__":
    wDash = waterDash()
    wDash.run()