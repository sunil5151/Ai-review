# filepath: c:\Users\sunil\Desktop\project1\PROJECT21\Real-Time\main.py
import streamlit as st
import asyncio
import sys
import os
from datetime import datetime, timedelta
import pandas as pd
from analysis.ai_analysis import get_ai_trade_signals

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
from analysis.indicators import calculate_indicators
from analysis.ai_analysis import analyze_market_with_gemini, analyze_market_structure_with_gemini
from visualization.display import (
    display_market_analysis_results,
    display_trade_signals,
    display_technical_indicators
)
from visualization.charts import plot_technical_chart

def init_session_state():
    """Initialize session state variables"""
    defaults = {
        'api_connected': False,
        'exchange': 'NSE',
        'symbol_token': None,
        'symbol_info': None,
        'candles': None,
        'smartapi': None,
        'gemini_trend': None,
        'gemini_explanation': None,
        'market_structure': None,
        'trades': [],
        'backtest_results': None,
        'win_rate': 0.0,
        'swing_analysis': None,
        'last_symbol': "RELIANCE"
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

def main():
    st.set_page_config(page_title="Smart Trading Dashboard", layout="wide")
    st.title("🚀 Smart Trading Dashboard with AI Analysis")

    init_session_state()

    with st.sidebar:
        st.header("🔌 API Connection")
        if not st.session_state.api_connected:
            if st.button("Connect to Angel One API"):
                connect_to_api() # Assumes this function sets st.session_state.api_connected
                if st.session_state.api_connected:
                    st.rerun()
        else:
            st.success("✅ API Connected")
            if st.button("Disconnect"):
                st.session_state.api_connected = False
                st.session_state.smartapi = None
                keys_to_clear = ['symbol_token', 'symbol_info', 'candles', 'gemini_trend',
                                 'gemini_explanation', 'market_structure', 'trades', 'backtest_results']
                for key in keys_to_clear:
                    if key in st.session_state:
                        st.session_state[key] = None if key not in ['trades'] else []
                st.rerun()

    if not st.session_state.api_connected:
        st.warning("Please connect to API first using the sidebar.")
        return

    st.subheader("📊 Symbol & Timeframe")
    symbol_input = st.text_input(
        "Enter Symbol (e.g., RELIANCE, TCS)",
        value=st.session_state.get("last_symbol", "RELIANCE")
    )

    date_col1, date_col2 = st.columns(2)
    with date_col1:
        from_date = st.date_input("From Date", value=datetime.now().date() - timedelta(days=30))
        from_time = st.time_input("From Time", value=datetime.strptime('09:15', '%H:%M').time())
    with date_col2:
        to_date = st.date_input("To Date", value=datetime.now().date())
        to_time = st.time_input("To Time", value=datetime.strptime('15:30', '%H:%M').time())

    st.subheader("🎛️ Settings")
    interval_options = ["ONE_MINUTE", "THREE_MINUTE", "FIVE_MINUTE", "TEN_MINUTE", "FIFTEEN_MINUTE", "THIRTY_MINUTE", "ONE_HOUR", "ONE_DAY"]
    interval = st.selectbox("Interval", interval_options, index=interval_options.index("FIFTEEN_MINUTE"))
    auto_analyze = st.checkbox("Auto AI Analysis", value=True, help="Automatically run AI analysis when data is fetched")

    if st.button("🔍 Fetch Data & Analyze", type="primary"):
        st.session_state.last_symbol = symbol_input
        # Clear previous analysis results before new fetch
        st.session_state.gemini_trend = None
        st.session_state.gemini_explanation = None
        st.session_state.market_structure = None
        st.session_state.candles = None

        try:
            symbol_info = get_symbol_token(st.session_state.exchange, symbol_input.upper())
            if not symbol_info or not isinstance(symbol_info, dict):
                st.error(f"Symbol '{symbol_input}' not found or API response is invalid.")
                return
            st.session_state.symbol_info = symbol_info
            st.session_state.symbol_token = symbol_info.get('symboltoken')
            if not st.session_state.symbol_token:
                st.error(f"Could not retrieve symbol token for {symbol_input.upper()}. Check API response: {symbol_info}")
                st.session_state.symbol_info = None
                return

            from_dt_combined = datetime.combine(from_date, from_time)
            to_dt_combined = datetime.combine(to_date, to_time)
            if from_dt_combined >= to_dt_combined:
                st.error("Error: 'From Date/Time' must be before 'To Date/Time'.")
                return

            with st.spinner("Fetching candle data..."):
                raw_candles = fetch_candles(st.session_state.exchange, st.session_state.symbol_token, from_dt_combined, to_dt_combined, interval)
                if raw_candles is None or raw_candles.empty:
                    st.error("No data received for the selected symbol and period.")
                    return
                st.session_state.candles = calculate_indicators(raw_candles)
                st.success(f"✅ Data loaded! {len(st.session_state.candles)} candles fetched for {symbol_input.upper()}.")

                if auto_analyze:
                    async def run_analysis():
                        trend_res, explanation_res, structure_res = None, None, None
                        try:
                            if sys.version_info < (3, 11):
                                st.warning("Python 3.11+ recommended for optimized concurrent AI analysis. Using sequential calls.")
                                trend_res_tuple = await analyze_market_with_gemini(st.session_state.candles)
                                if trend_res_tuple: trend_res, explanation_res = trend_res_tuple

                                structure_res_val = await analyze_market_structure_with_gemini(st.session_state.candles)
                                if structure_res_val: structure_res = structure_res_val
                            else:
                                async with asyncio.TaskGroup() as tg:
                                    trend_task = tg.create_task(analyze_market_with_gemini(st.session_state.candles))
                                    structure_task = tg.create_task(analyze_market_structure_with_gemini(st.session_state.candles))

                                trend_res_tuple = trend_task.result()
                                if trend_res_tuple: trend_res, explanation_res = trend_res_tuple

                                structure_res_val = structure_task.result()
                                if structure_res_val: structure_res = structure_res_val

                            return trend_res, explanation_res, structure_res
                        except Exception as e:
                            st.error(f"AI Analysis coordination error: {str(e)}")
                            return trend_res, explanation_res, structure_res

                    with st.spinner("🧠 Running AI Analysis..."):
                        trend, explanation, structure = asyncio.run(run_analysis())

                        st.session_state.gemini_trend = trend
                        st.session_state.gemini_explanation = explanation
                        st.session_state.market_structure = structure

                        if trend and structure:
                            st.success("✅ AI Trend and Market Structure Analysis Complete!")
                        elif trend and not structure:
                            st.success("✅ AI Trend Analysis Complete!")
                        elif not trend and structure:
                            st.success("✅ Market Structure Analysis Complete!")
                        elif not trend and not structure:
                            st.warning("AI analysis did not yield results for trend or market structure.")

        except Exception as e:
            st.error(f"An error occurred during data fetching or initial processing: {str(e)}")
            st.session_state.candles = None
            st.session_state.gemini_trend = None
            st.session_state.gemini_explanation = None
            st.session_state.market_structure = None

    if st.session_state.candles is not None and not st.session_state.candles.empty:
        chart_title_symbol_part = symbol_input.upper()
        if st.session_state.symbol_info and isinstance(st.session_state.symbol_info, dict):
            chart_title_symbol_part = st.session_state.symbol_info.get('name', st.session_state.symbol_info.get('symbol', symbol_input.upper()))

        st.subheader(f"📈 Technical Analysis Chart for {chart_title_symbol_part}")

        fig = plot_technical_chart(
            st.session_state.candles,
            gemini_trend=st.session_state.get('gemini_trend'),
            gemini_explanation=st.session_state.get('gemini_explanation'),
            market_structure=st.session_state.get('market_structure'),
            trades=st.session_state.get('trades')
        )
        st.plotly_chart(fig, use_container_width=True, config=getattr(fig, '_config', {}))

        st.subheader("📊 Market Analysis Results")
        display_market_analysis_results(
            st.session_state.candles,
            st.session_state.get('gemini_trend'),
            st.session_state.get('gemini_explanation'),
            st.session_state.get('market_structure'),
            st.session_state.get('trades')
        )

        st.subheader("📈 Technical Indicators")
        display_technical_indicators(st.session_state.candles)

        if st.session_state.get('trades'):
            st.subheader("🎯 Trade Signals")
            display_trade_signals(st.session_state.trades, st.session_state.get('backtest_results'))
        else:
            st.info("No trades to display in signals.")

        # --- AI Trade Signal Button and Display ---
        st.subheader("🤖 AI Trade Signal Predictor")
        if st.button("🔔 Generate AI Trade Signals"):
            with st.spinner("AI is analyzing for trade signals..."):
                signals, explanation = asyncio.run(get_ai_trade_signals(
                    st.session_state.candles,
                    st.session_state.get('gemini_trend', 'sideways')
                ))
                st.session_state['ai_signals'] = signals
                st.session_state['ai_signal_explanation'] = explanation

        if st.session_state.get('ai_signals'):
            st.write("### AI Trade Signals")
            st.dataframe(st.session_state['ai_signals'])

        if st.session_state.get('ai_signal_explanation'):
            st.write("### AI Reasoning")
            st.markdown(st.session_state['ai_signal_explanation'])

    elif st.session_state.api_connected:
        st.info("Click 'Fetch Data & Analyze' to load chart and insights.")

if __name__ == "__main__":
    if sys.platform == "win32" and sys.version_info >= (3, 8):
         asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    main()