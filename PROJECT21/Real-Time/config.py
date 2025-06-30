import streamlit as st

# ─── CONFIG ─────────────────────────────────────────────────────
API_KEY = "KWSuzoNW"
CLIENT_CODE = "GGWW1084"
PASSWORD = "2003"
TOTP_SECRET = "GDEGX4HX2SN3BDCB7CPFIRNIWE"

# Gemini AI Configuration
GEMINI_API_KEY = "AIzaSyAq5jHCmC2nvUFxJNJYkkWJC8uw0mvz4hw"

# Technical Analysis Parameters
INDICATORS = {
    'ema': [12, 26, 50, 200],
    'rsi_period': 14,
    'macd': {
        'fast': 12,
        'slow': 26,
        'signal': 9
    },
    'adx_period': 14
}

# Default Session State
DEFAULT_SESSION_STATE = {
    'api_connected': False,
    'exchange': 'NSE',
    'symbol_token': None,
    'symbol_info': None,
    'candles': None,
    'smartapi': None,
    'gemini_trend': None,
    'gemini_explanation': None,
    'code_trend': None,
    'trades': [],
    'backtest_results': [],
    'win_rate': 0.0
}

def init_session_state():
    for k, v in DEFAULT_SESSION_STATE.items():
        if k not in st.session_state:
            st.session_state[k] = v