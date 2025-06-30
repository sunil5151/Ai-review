import json
import threading
import time
from datetime import datetime, timedelta

import pandas as pd
import plotly.graph_objects as go
import pyotp
import streamlit as st
from SmartApi import SmartConnect
import websocket
import numpy as np
import plotly.subplots as sp

# Must be the first Streamlit command
st.set_page_config(layout="wide", page_title="OHLC Chart with Technical Indicators")

# ─── CONFIG ─────────────────────────────────────────────────────
API_KEY     = "KWSuzoNW"
CLIENT_CODE = "GGWW1084"
PASSWORD    = "2003"
TOTP_SECRET = "GDEGX4HX2SN3BDCB7CPFIRNIWE"

def init_session_state():
    """Initialize all session state variables"""
    defaults = {
        'api_connected': False,
        'display_mode': "setup",
        'candles': pd.DataFrame(),
        'tick_buffer': [],
        'ws_started': False,
        'last_update': time.time(),
        'smartapi': None,
        'feed_token': None,
        'symbol_token': None,
        'symbol_info': None,
        'exchange': "NSE",
        'refresh_rate': 5
    }
    
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value

# Initialize session state at startup
init_session_state()

# Add auto-refresh for live updates (if in live mode)
if st.session_state.display_mode == "live":
    # You'll need to pip install streamlit-autorefresh
    try:
        from streamlit_autorefresh import st_autorefresh
        st_autorefresh(interval=st.session_state.refresh_rate * 1000, key="live_refresh")
    except ImportError:
        st.warning("For automatic refreshing, install streamlit-autorefresh: `pip install streamlit-autorefresh`")

# ─── WEBSOCKET FUNCTIONS ─────────────────────────────────────────
def on_message(ws, message):
    """Handle websocket messages"""
    try:
        # Get display mode safely
        display_mode = getattr(st.session_state, 'display_mode', None)
        if display_mode != "live":
            return
        
        data = json.loads(message)
        tick = data[0] if isinstance(data, list) and data else data
        ltp = tick.get("ltp")
        
        if ltp and hasattr(st.session_state, 'tick_buffer'):
            now_min = datetime.now().replace(second=0, microsecond=0)
            st.session_state.tick_buffer.append({
                "time": now_min,
                "ltp": float(ltp)
            })
    except Exception as e:
        print(f"Error processing message: {str(e)}")

def on_error(ws, error):
    """Handle websocket errors"""
    print(f"Websocket error: {str(error)}")

def on_close(ws, close_status_code, close_msg):
    """Handle websocket connection close"""
    print(f"Websocket closed: {close_msg if close_msg else 'No message'}")

def on_open(ws):
    """Handle websocket connection open"""
    sub_msg = {
        "action": 1,
        "params": {
            "mode": "LTP",
            "tokenList": [[st.session_state.exchange, st.session_state.symbol_token]]
        }
    }
    ws.send(json.dumps(sub_msg))

def start_ws():
    """Start websocket connection for live data"""
    try:
        # Get required values from session state
        feed_token = getattr(st.session_state, 'feed_token', None)
        exchange = getattr(st.session_state, 'exchange', None)
        symbol_token = getattr(st.session_state, 'symbol_token', None)
        
        if not all([feed_token, exchange, symbol_token]):
            print("Missing required connection details")
            return
        
        url = (
            "wss://smartapisocket.angelone.in/smart-stream"
            f"?feed_token={feed_token}"
            f"&client_code={CLIENT_CODE}"
            f"&api_key={API_KEY}"
        )
        
        ws = websocket.WebSocketApp(
            url, 
            on_open=on_open, 
            on_message=on_message,
            on_error=on_error,
            on_close=on_close
        )
        
        ws.run_forever()
        
    except Exception as e:
        print(f"Websocket error: {str(e)}")

# ─── HELPER FUNCTIONS ─────────────────────────────────────────────
def connect_to_api():
    """Connect to Angel One API and get feed token"""
    try:
        totp_code = pyotp.TOTP(TOTP_SECRET).now()
        smartapi = SmartConnect(API_KEY)
        session_data = smartapi.generateSession(CLIENT_CODE, PASSWORD, totp_code)
        
        if not session_data.get("status"):
            st.error("❌ Login failed: " + str(session_data))
            return False
        
        st.session_state.smartapi = smartapi
        st.session_state.feed_token = session_data["data"]["feedToken"]
        st.session_state.api_connected = True
        return True
    except Exception as e:
        st.error(f"❌ Connection error: {str(e)}")
        return False

def get_symbol_token(exchange, symbol):
    """Get symbol token from symbol name"""
    try:
        search = st.session_state.smartapi.searchScrip(exchange, symbol)
        cands = [s for s in search["data"] if s["tradingsymbol"] == f"{symbol}-EQ"]
        if not cands:
            st.error(f"❌ Couldn't find {symbol}-EQ on {exchange}")
            return None
        return cands[0]
    except Exception as e:
        st.error(f"❌ Error finding symbol: {str(e)}")
        return None

def get_historical_data(exchange, symbol_token, from_date, to_date, interval="ONE_MINUTE"):
    """Get historical candle data"""
    try:
        params = {
            "exchange": exchange,
            "symboltoken": symbol_token,
            "interval": interval,
            "fromdate": from_date.strftime("%Y-%m-%d %H:%M"),
            "todate": to_date.strftime("%Y-%m-%d %H:%M")
        }
        
        hist = st.session_state.smartapi.getCandleData(params)
        
        if not hist or not hist.get("data") or len(hist.get("data", [])) == 0:
            return pd.DataFrame(columns=["time", "open", "high", "low", "close", "volume"])
        
        df_hist = pd.DataFrame(
            hist["data"],
            columns=["time", "open", "high", "low", "close", "volume"]
        )
        df_hist["time"] = pd.to_datetime(df_hist["time"])
        
        # Calculate technical indicators
        df_hist = calculate_indicators(df_hist)
        
        return df_hist
        
    except Exception as e:
        st.error(f"❌ Error fetching historical data: {str(e)}")
        return pd.DataFrame(columns=["time", "open", "high", "low", "close", "volume"])

def calculate_indicators(df):
    """Calculate technical indicators: RSI, MACD, Signal Line"""
    if df.empty:
        return df
    
    # Copy dataframe to avoid modifying original
    df_tech = df.copy()
    
    # Calculate RSI (14-period)
    delta = df_tech['close'].diff()
    gain = delta.where(delta > 0, 0)
    loss = -delta.where(delta < 0, 0)
    
    avg_gain = gain.rolling(window=14).mean()
    avg_loss = loss.rolling(window=14).mean()
    
    # Handle initial average values
    first_valid = delta.first_valid_index()
    if first_valid is not None:
        avg_gain.iloc[first_valid+13] = gain.iloc[first_valid:first_valid+14].mean()
        avg_loss.iloc[first_valid+13] = loss.iloc[first_valid:first_valid+14].mean()
    
        # Calculate subsequent values
        for i in range(first_valid+14, len(df_tech)):
            avg_gain.iloc[i] = (avg_gain.iloc[i-1] * 13 + gain.iloc[i]) / 14
            avg_loss.iloc[i] = (avg_loss.iloc[i-1] * 13 + loss.iloc[i]) / 14
    
    rs = avg_gain / avg_loss
    df_tech['rsi'] = 100 - (100 / (1 + rs))
    
    # Calculate MACD
    ema12 = df_tech['close'].ewm(span=12, adjust=False).mean()
    ema26 = df_tech['close'].ewm(span=26, adjust=False).mean()
    df_tech['macd'] = ema12 - ema26
    df_tech['signal'] = df_tech['macd'].ewm(span=9, adjust=False).mean()
    df_tech['macd_hist'] = df_tech['macd'] - df_tech['signal']
    
    return df_tech

def update_candles():
    """Update candles with live data"""
    if st.session_state.tick_buffer:
        df_ticks = pd.DataFrame(st.session_state.tick_buffer)
        
        ohlc_new = (
            df_ticks.groupby("time")
                    .agg(open=("ltp", "first"),
                         high=("ltp", "max"),
                         low=("ltp", "min"),
                         close=("ltp", "last"))
                    .reset_index()
        )
        
        # Add dummy volume for live data
        ohlc_new['volume'] = 0
        
        combined = pd.concat([st.session_state.candles, ohlc_new]).drop_duplicates("time").sort_values("time")
        combined_with_indicators = calculate_indicators(combined)
        st.session_state.candles = combined_with_indicators.tail(100).copy()
        st.session_state.tick_buffer = []

def reset_app():
    """Reset the application state"""
    for key in ['display_mode', 'candles', 'tick_buffer', 'ws_started', 
                'symbol_token', 'symbol_info']:
        if key in st.session_state:
            del st.session_state[key]
    
    st.session_state.display_mode = "setup"
    st.session_state.candles = pd.DataFrame()
    st.session_state.tick_buffer = []
    st.session_state.ws_started = False
    st.session_state.symbol_token = None
    st.session_state.symbol_info = None
    
    # Keep API connection
    st.rerun()

def plot_charts(df):
    """Create subplots with OHLC, Volume, RSI and MACD"""
    if df.empty:
        return None
        
    # Create figure with subplots
    fig = sp.make_subplots(
        rows=4, cols=1,
        row_heights=[0.5, 0.15, 0.15, 0.2],
        vertical_spacing=0.05,
        subplot_titles=("OHLC", "Volume", "RSI (14)", "MACD")
    )
    
    # Add OHLC trace
    fig.add_trace(
        go.Candlestick(
            x=df["time"],
            open=df["open"],
            high=df["high"],
            low=df["low"],
            close=df["close"],
            name="OHLC"
        ),
        row=1, col=1
    )
    
    # Add Volume trace
    fig.add_trace(
        go.Bar(
            x=df["time"],
            y=df["volume"],
            name="Volume",
            marker_color='rgba(0, 150, 255, 0.6)'
        ),
        row=2, col=1
    )
    
    # Add RSI
    fig.add_trace(
        go.Scatter(
            x=df["time"],
            y=df["rsi"],
            name="RSI",
            line=dict(color='purple', width=1)
        ),
        row=3, col=1
    )
    
    # Add RSI overbought/oversold lines
    fig.add_hline(y=70, line=dict(color='red', width=1, dash='dash'), row=3, col=1)
    fig.add_hline(y=30, line=dict(color='green', width=1, dash='dash'), row=3, col=1)
    
    # Add MACD
    fig.add_trace(
        go.Scatter(
            x=df["time"],
            y=df["macd"],
            name="MACD",
            line=dict(color='blue', width=1)
        ),
        row=4, col=1
    )
    
    # Add Signal line
    fig.add_trace(
        go.Scatter(
            x=df["time"],
            y=df["signal"],
            name="Signal",
            line=dict(color='red', width=1)
        ),
        row=4, col=1
    )
    
    # Add MACD Histogram
    fig.add_trace(
        go.Bar(
            x=df["time"],
            y=df["macd_hist"],
            name="MACD Histogram",
            marker_color=np.where(df["macd_hist"] >= 0, 'green', 'red')
        ),
        row=4, col=1
    )
    
    # Update layout
    fig.update_layout(
        title=f"{st.session_state.symbol_info['tradingsymbol']} Technical Analysis",
        xaxis_rangeslider_visible=False,
        height=900,
        showlegend=True,
        legend=dict(orientation="h", y=1.02)
    )
    
    # Update y-axis titles
    fig.update_yaxes(title_text="Price", row=1, col=1)
    fig.update_yaxes(title_text="Volume", row=2, col=1)
    fig.update_yaxes(title_text="RSI", row=3, col=1)
    fig.update_yaxes(title_text="MACD", row=4, col=1)
    
    # Update x-axis settings
    fig.update_xaxes(showgrid=True)
    
    return fig

# ─── PREDICTION HELPER FUNCTIONS ───────────────────────────────────
def analyze_indicators(df):
    """Analyze technical indicators for prediction signals"""
    if df.empty or len(df) < 30:  # Need enough data points
        return "Insufficient data for analysis"
    
    latest = df.iloc[-1]
    prev = df.iloc[-2]
    
    signals = []
    
    # RSI Analysis
    if latest['rsi'] < 30:
        signals.append("⬆️ RSI indicates oversold condition - potential bullish reversal")
    elif latest['rsi'] > 70:
        signals.append("⬇️ RSI indicates overbought condition - potential bearish reversal")
    
    # MACD Analysis
    if latest['macd'] > latest['signal'] and prev['macd'] <= prev['signal']:
        signals.append("⬆️ MACD bullish crossover - buy signal")
    elif latest['macd'] < latest['signal'] and prev['macd'] >= prev['signal']:
        signals.append("⬇️ MACD bearish crossover - sell signal")
    
    # Price and Volume Analysis
    price_change = ((latest['close'] - prev['close']) / prev['close']) * 100
    vol_change = ((latest['volume'] - prev['volume']) / prev['volume']) * 100 if prev['volume'] > 0 else 0
    
    if price_change > 1 and vol_change > 10:
        signals.append("⬆️ Price up with increased volume - strong bullish signal")
    elif price_change < -1 and vol_change > 10:
        signals.append("⬇️ Price down with increased volume - strong bearish signal")
    
    # Trend Analysis
    sma20 = df['close'].tail(20).mean()
    if latest['close'] > sma20:
        signals.append("📈 Price above 20-period average - in uptrend")
    else:
        signals.append("📉 Price below 20-period average - in downtrend")
    
    if not signals:
        return "No clear signals detected"
    
    return signals

# ─── MAIN APP INTERFACE ─────────────────────────────────────────────

# Connect to API if not already connected
if not st.session_state.api_connected:
    st.title("📈 Advanced Technical Analysis Chart")
    
    with st.spinner("Connecting to Angel One API..."):
        if connect_to_api():
            st.success("✅ Connected to Angel One API")
        else:
            st.error("❌ Failed to connect to Angel One API")
            st.stop()

# Setup Mode - Initial configuration
if st.session_state.display_mode == "setup":
    st.title("📈 Technical Analysis Setup")
    
    col1, col2 = st.columns([1, 1])
    
    with col1:
        st.subheader("Stock Selection")
        st.session_state.exchange = st.selectbox("Select Exchange", ["NSE", "BSE"], index=0)
        symbol_input = st.text_input("Enter Stock Symbol (e.g. INFY, RELIANCE)", "INFY").strip().upper()
        
        if st.button("Search Symbol"):
            with st.spinner("Searching for symbol..."):
                symbol_info = get_symbol_token(st.session_state.exchange, symbol_input)
                
                if symbol_info:
                    st.session_state.symbol_info = symbol_info
                    st.session_state.symbol_token = symbol_info["symboltoken"]
                    st.success(f"✅ Found: {symbol_info['tradingsymbol']} (Token: {symbol_info['symboltoken']})")
                else:
                    st.error(f"❌ Symbol not found: {symbol_input}")
    
    with col2:
        st.subheader("Chart Options")
        
        mode = st.radio("Select Mode", ["Historical Data", "Live Data"])
        
        if mode == "Historical Data":
            today = datetime.now()
            
            st.date_input("Start Date", 
                         value=today - timedelta(days=7),
                         key="start_date")
            
            st.time_input("Start Time", 
                         value=datetime.strptime("09:15", "%H:%M").time(),
                         key="start_time")
            
            st.date_input("End Date", 
                         value=today,
                         key="end_date")
            
            st.time_input("End Time", 
                         value=datetime.strptime("15:30", "%H:%M").time(),
                         key="end_time")
            
            interval = st.selectbox("Select Interval", 
                                   ["ONE_MINUTE", "FIVE_MINUTE", "FIFTEEN_MINUTE", "THIRTY_MINUTE", "ONE_HOUR", "ONE_DAY"],
                                   index=0)
        else:
            refresh_rate = st.slider("Refresh Rate (seconds)", 1, 10, 5)
            st.info("Live data will update automatically based on refresh rate.")
    
    # Show proceed button if symbol is selected
    if st.session_state.symbol_token:
        if st.button("Load Chart"):
            if mode == "Historical Data":
                # Combine date and time
                start_datetime = datetime.combine(
                    st.session_state.start_date, 
                    st.session_state.start_time
                )
                end_datetime = datetime.combine(
                    st.session_state.end_date,
                    st.session_state.end_time
                )
                
                # Validate date range
                if end_datetime <= start_datetime:
                    st.error("❌ End date/time must be after start date/time")
                else:
                    st.session_state.start_datetime = start_datetime
                    st.session_state.end_datetime = end_datetime
                    st.session_state.interval = interval
                    st.session_state.display_mode = "historical"
                    st.rerun()
            else:
                st.session_state.refresh_rate = refresh_rate
                st.session_state.display_mode = "live"
                st.rerun()

# Historical Data Mode
elif st.session_state.display_mode == "historical":
    st.title(f"📈 Technical Analysis: {st.session_state.symbol_info['tradingsymbol']}")
    
    # Sidebar for controls
    with st.sidebar:
        st.subheader("Chart Settings")
        st.write(f"**Symbol:** {st.session_state.symbol_info['tradingsymbol']}")
        st.write(f"**Interval:** {st.session_state.interval}")
        st.write(f"**Period:** {st.session_state.start_datetime.strftime('%Y-%m-%d %H:%M')} to {st.session_state.end_datetime.strftime('%Y-%m-%d %H:%M')}")
        
        if st.button("Reset", type="primary"):
            reset_app()
    
    # Main content area for chart
    with st.spinner("Loading historical data..."):
        df_hist = get_historical_data(
            st.session_state.exchange,
            st.session_state.symbol_token,
            st.session_state.start_datetime,
            st.session_state.end_datetime,
            st.session_state.interval
        )
        
        if not df_hist.empty:
            st.session_state.candles = df_hist
            
            # Create charts with technical indicators
            fig = plot_charts(df_hist)
            
            if fig:
                st.plotly_chart(fig, use_container_width=True)
                
                # Show predictions based on technical indicators
                st.subheader("Technical Analysis Signals")
                signals = analyze_indicators(df_hist)
                
                if isinstance(signals, list):
                    for signal in signals:
                        st.write(signal)
                else:
                    st.write(signals)
                
                # Display latest indicator values
                st.subheader("Latest Technical Indicator Values")
                last_row = df_hist.iloc[-1]
                
                col1, col2, col3, col4 = st.columns(4)
                with col1:
                    st.metric("RSI (14)", f"{last_row['rsi']:.2f}")
                with col2:
                    st.metric("MACD", f"{last_row['macd']:.2f}")
                with col3:
                    st.metric("Signal Line", f"{last_row['signal']:.2f}")
                with col4:
                    st.metric("MACD Histogram", f"{last_row['macd_hist']:.2f}")
                
                # Display data table
                with st.expander("View Data Table"):
                    st.dataframe(
                        df_hist[['time', 'open', 'high', 'low', 'close', 'volume', 
                                'rsi', 'macd', 'signal', 'macd_hist']]
                        .sort_values("time", ascending=False),
                        use_container_width=True
                    )
            else:
                st.error("❌ Error creating chart")
        else:
            st.error("❌ No data available for the selected period. Try a different date range.")

# Live Data Mode
elif st.session_state.display_mode == "live":
    st.title(f"📈 Live Technical Analysis: {st.session_state.symbol_info['tradingsymbol']}")
    
    # Sidebar for controls
    with st.sidebar:
        st.subheader("Live Chart Settings")
        st.write(f"**Symbol:** {st.session_state.symbol_info['tradingsymbol']}")
        st.write(f"**Refresh Rate:** {st.session_state.refresh_rate} seconds")
        
        streaming_status = st.checkbox("Enable Live Streaming", value=True)
        
        if st.button("Reset", type="primary"):
            reset_app()
    
    # Start websocket if not already started
    if not st.session_state.ws_started and streaming_status:
        st.session_state.ws_started = True
        threading.Thread(target=start_ws, daemon=True).start()
    
    # Get initial data if candles is empty
    if st.session_state.candles.empty:
        today = datetime.now()
        from_datetime = today.replace(hour=9, minute=15, second=0, microsecond=0)
        to_datetime = today.replace(hour=15, minute=30, second=0, microsecond=0)
        
        # If outside market hours, use the previous day's data
        if today.hour < 9 or (today.hour == 9 and today.minute < 15) or today.hour > 15:
            from_datetime = from_datetime - timedelta(days=1)
            to_datetime = to_datetime - timedelta(days=1)
            
        with st.spinner("Loading initial data..."):
            df_hist = get_historical_data(
                st.session_state.exchange,
                st.session_state.symbol_token,
                from_datetime,
                to_datetime,
                "ONE_MINUTE"
            )
            
            if not df_hist.empty:
                st.session_state.candles = df_hist.tail(100).copy()
    
    # Update candles from tick data
    if streaming_status and (time.time() - st.session_state.last_update) > st.session_state.refresh_rate:
        update_candles()
        st.session_state.last_update = time.time()
    
    # Display chart if we have data
    if not st.session_state.candles.empty:
        # Create charts with technical indicators
        fig = plot_charts(st.session_state.candles)
        
        if fig:
            st.plotly_chart(fig, use_container_width=True)
            
            # Show predictions based on technical indicators
            st.subheader("Technical Analysis Signals")
            signals = analyze_indicators(st.session_state.candles)
            
            if isinstance(signals, list):
                for signal in signals:
                    st.write(signal)
            else:
                st.write(signals)
            
            # Display latest indicator values
            st.subheader("Latest Technical Indicator Values")
            last_row = st.session_state.candles.iloc[-1]
            
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("RSI (14)", f"{last_row['rsi']:.2f}")
            with col2:
                st.metric("MACD", f"{last_row['macd']:.2f}")
            with col3:
                st.metric("Signal Line", f"{last_row['signal']:.2f}")
        else:
            st.error("❌ Error creating chart")
    else:
        st.error("❌ No data available. There may be no trading activity for this symbol or market may be closed.")