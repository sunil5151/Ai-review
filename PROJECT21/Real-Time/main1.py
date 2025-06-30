import streamlit as st
import asyncio
import sys
import os
from datetime import datetime, timedelta
import pandas as pd

# Add project root to path
current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.append(current_dir)
project_root = os.path.abspath(os.path.join(current_dir, os.pardir))
if project_root not in sys.path:
    sys.path.append(project_root)

# Project imports
from api.connection import connect_to_api, get_symbol_token
from api.data_fetcher import fetch_candles

def init_session_state():
    """Initialize minimal session state variables"""
    defaults = {
        'api_connected': False,
        'exchange': 'NSE',
        'symbol_token': None,
        'symbol_info': None,
        'smartapi': None,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

def main():
    st.set_page_config(page_title="Candle Data Fetcher", layout="wide")
    st.title("📊 Stock Data Fetcher")

    init_session_state()

    # API Connection
    with st.sidebar:
        st.header("🔌 API Connection")
        if not st.session_state.api_connected:
            if st.button("Connect to Angel One API"):
                connect_to_api()
                if st.session_state.api_connected:
                    st.rerun()
        else:
            st.success("✅ API Connected")

    if not st.session_state.api_connected:
        st.warning("Please connect to API first using the sidebar.")
        return

    # Input Section
    st.subheader("📈 Symbol & Timeframe Selection")
    symbol_input = st.text_input("Enter Symbol (e.g., RELIANCE, TCS)", value="RELIANCE")

    col1, col2 = st.columns(2)
    with col1:
        from_date = st.date_input("From Date", value=datetime.now().date() - timedelta(days=30))
        from_time = st.time_input("From Time", value=datetime.strptime('09:15', '%H:%M').time())
    with col2:
        to_date = st.date_input("To Date", value=datetime.now().date())
        to_time = st.time_input("To Time", value=datetime.strptime('15:30', '%H:%M').time())

    interval_options = ["ONE_MINUTE", "THREE_MINUTE", "FIVE_MINUTE", "FIFTEEN_MINUTE", "THIRTY_MINUTE", "ONE_HOUR", "ONE_DAY"]
    interval = st.selectbox("Interval", interval_options, index=interval_options.index("FIFTEEN_MINUTE"))

    if st.button("🔍 Fetch Data", type="primary"):
        try:
            # Get Symbol Token
            symbol_info = get_symbol_token(st.session_state.exchange, symbol_input.upper())
            if not symbol_info or not isinstance(symbol_info, dict):
                st.error(f"Symbol '{symbol_input}' not found.")
                return

            symbol_token = symbol_info.get('symboltoken')
            if not symbol_token:
                st.error(f"Could not retrieve symbol token for {symbol_input}.")
                return

            # Combine dates and times
            from_dt = datetime.combine(from_date, from_time)
            to_dt = datetime.combine(to_date, to_time)
            if from_dt >= to_dt:
                st.error("'From' date/time must be before 'To' date/time.")
                return

            # Fetch Data
            with st.spinner("Fetching candle data..."):
                candles = fetch_candles(
                    st.session_state.exchange,
                    symbol_token,
                    from_dt,
                    to_dt,
                    interval
                )

                if candles is None or candles.empty:
                    st.error("No data received.")
                    return

                st.success(f"✅ Fetched {len(candles)} candles!")

                # Display Raw Data
                st.subheader("📊 Raw Candle Data")
                st.dataframe(candles)

                # Also print to terminal
                print("\n=== RAW CANDLE DATA ===")
                print(f"Symbol: {symbol_input.upper()}")
                print(f"Period: {from_dt} to {to_dt}")
                print(f"Interval: {interval}")
                print("\nData Preview:")
                print(candles.to_string())

        except Exception as e:
            st.error(f"Error: {str(e)}")
            print(f"Error fetching data: {str(e)}")

if __name__ == "__main__":
    if sys.platform == "win32" and sys.version_info >= (3, 8):
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    main()