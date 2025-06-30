import streamlit as st
import pyotp
from SmartApi import SmartConnect
# Change relative import to absolute import
from config import API_KEY, CLIENT_CODE, PASSWORD, TOTP_SECRET

def connect_to_api():
    try:
        totp_code = pyotp.TOTP(TOTP_SECRET).now()
        api = SmartConnect(API_KEY)
        
        with st.spinner("Connecting to API..."):
            sess = api.generateSession(CLIENT_CODE, PASSWORD, totp_code)
            
            if not sess or not sess.get('status'):
                st.error(f"Login failed. Response: {sess}")
                st.session_state.api_connected = False
                return
                
            st.session_state.smartapi = api
            st.session_state.api_connected = True
            st.success("API Connected Successfully!")
            
    except Exception as e:
        if "timeout" in str(e).lower():
            st.error("Connection timed out. Please check your internet connection.")
        else:
            st.error(f"Connection error: {e}")
        st.session_state.api_connected = False

def get_symbol_token(exchange, symbol):
    if not st.session_state.smartapi:
        st.error("API not connected. Cannot search for symbol.")
        return None
    try:
        search = st.session_state.smartapi.searchScrip(exchange, symbol)
        if search and search.get('status') and search.get('data'):
            cands = [s for s in search['data'] if s.get('tradingsymbol', '').endswith(f"{symbol}-EQ")]
            return cands[0] if cands else None
    except Exception as e:
        st.error(f"Error searching for symbol: {e}")
        return None