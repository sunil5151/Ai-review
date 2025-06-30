import json
import threading
import time
from datetime import datetime, timedelta

import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.subplots as sp
import pyotp
import streamlit as st
from SmartApi import SmartConnect
# import websocket # Not used in the provided snippet, can be removed if not needed elsewhere

# ─── CONFIG ─────────────────────────────────────────────────────
API_KEY     = "KWSuzoNW"
CLIENT_CODE = "GGWW1084"
PASSWORD    = "2003"
TOTP_SECRET = "GDEGX4HX2SN3BDCB7CPFIRNIWE"

# ─── SESSION STATE INIT ──────────────────────────────────────────
def init_session_state():
    defaults = {
        'api_connected': False,
        'exchange': 'NSE',
        'symbol_token': None,
        'symbol_info': None,
        'candles': pd.DataFrame(),
        'smartapi': None, # Added for clarity
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v
init_session_state()

# ─── API CONNECTION ─────────────────────────────────────────────
def connect_to_api():
    try:
        totp_code = pyotp.TOTP(TOTP_SECRET).now()
        api = SmartConnect(API_KEY)
        sess = api.generateSession(CLIENT_CODE, PASSWORD, totp_code)
        if not sess or not sess.get('status'): # Check if sess is None or status is False
            st.error(f"Login failed. Response: {sess}")
            st.session_state.api_connected = False # Ensure state is False
            return
        st.session_state.smartapi = api
        st.session_state.api_connected = True
        st.success("API Connected Successfully!")
    except Exception as e:
        st.error(f"Connection error: {e}")
        st.session_state.api_connected = False


# ─── GET SYMBOL ─────────────────────────────────────────────────
def get_symbol_token(exchange, symbol):
    if not st.session_state.smartapi:
        st.error("API not connected. Cannot search for symbol.")
        return None
    try:
        search = st.session_state.smartapi.searchScrip(exchange, symbol)
        if search and search.get('status') and search.get('data'):
            # Ensure symbol is for -EQ segment if that's the intention
            cands = [s for s in search['data'] if s.get('tradingsymbol', '').endswith(f"{symbol}-EQ") or s.get('symbol', '') == symbol]
            if not cands: # Broaden search if -EQ is too specific for some symbols
                 cands = [s for s in search['data'] if symbol in s.get('tradingsymbol', '') or symbol in s.get('name', '')]
            return cands[0] if cands else None
        else:
            st.warning(f"Symbol search did not return data or failed. Response: {search}")
            return None
    except Exception as e:
        st.error(f"Error searching for symbol: {e}")
        return None


# ─── FETCH CANDLES ───────────────────────────────────────────────
def fetch_candles(exchange, token, frm, to, interval="ONE_MINUTE"):
    if not st.session_state.smartapi:
        st.error("API not connected. Cannot fetch candles.")
        return pd.DataFrame()
    params = {
        'exchange': exchange,
        'symboltoken': token,
        'interval': interval,
        'fromdate': frm.strftime("%Y-%m-%d %H:%M"),
        'todate': to.strftime("%Y-%m-%d %H:%M")
    }
    try:
        raw = st.session_state.smartapi.getCandleData(params)
        if raw and raw.get('status') and isinstance(raw.get('data'), list):
            df = pd.DataFrame(raw['data'], columns=['time','open','high','low','close','volume'])
            df[['open','high','low','close','volume']] = df[['open','high','low','close','volume']].astype(float)
            df['time'] = pd.to_datetime(df['time'])
            if df['time'].dt.tz is not None:
                df['time'] = df['time'].dt.tz_convert(None) # Remove timezone
            else:
                df['time'] = df['time'].dt.tz_localize(None) # Ensure no timezone if already naive
            return df.sort_values('time').reset_index(drop=True)
        else:
            st.error(f"Failed to fetch candle data or data is not in expected format. Response: {raw}")
            return pd.DataFrame()
    except Exception as e:
        st.error(f"Error fetching candles: {e}")
        return pd.DataFrame()

# ─── INDICATORS ─────────────────────────────────────────────────
# Using the more complete version of calculate_indicators
def calculate_indicators(df):
    """Calculate all technical indicators"""
    if df.empty:
        return df
        
    # EMA calculations
    df['ema12'] = df.close.ewm(span=12, adjust=False).mean()
    df['ema26'] = df.close.ewm(span=26, adjust=False).mean()
    df['ema50'] = df.close.ewm(span=50, adjust=False).mean()
    df['ema200'] = df.close.ewm(span=200, adjust=False).mean()
    
    # Determine EMA trend
    df['ema_trend'] = 'sideways' # Default to sideways
    # Ensure enough data points to avoid index errors
    if len(df) > 1:
        for i in range(1, len(df)):
            if df.ema12.iloc[i] > df.ema26.iloc[i] and df.ema26.iloc[i] > df.ema50.iloc[i]:
                df.loc[df.index[i], 'ema_trend'] = 'uptrend'
            elif df.ema12.iloc[i] < df.ema26.iloc[i] and df.ema26.iloc[i] < df.ema50.iloc[i]:
                df.loc[df.index[i], 'ema_trend'] = 'downtrend'
    
    # RSI calculation
    delta = df.close.diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
    rs = gain / loss
    df['rsi'] = 100 - (100 / (1 + rs))
    
    # MACD calculation
    df['macd'] = df.ema12 - df.ema26
    df['signal_line'] = df['macd'].ewm(span=9, adjust=False).mean()
    df['macd_hist'] = df['macd'] - df['signal_line']
    
    # ADX calculation
    # Ensure columns are numeric and handle potential NaNs from diff() or shift()
    df['high_low_diff'] = df['high'] - df['low']
    df['high_prev_close_diff'] = abs(df['high'] - df['close'].shift(1))
    df['low_prev_close_diff'] = abs(df['low'] - df['close'].shift(1))
    
    df['tr'] = df[['high_low_diff', 'high_prev_close_diff', 'low_prev_close_diff']].max(axis=1)
    df['atr'] = df['tr'].rolling(window=14).mean() # Standard ATR calculation

    df['plus_dm'] = np.where((df['high'] - df['high'].shift(1)) > (df['low'].shift(1) - df['low']), 
                             np.maximum(df['high'] - df['high'].shift(1), 0), 0)
    df['minus_dm'] = np.where((df['low'].shift(1) - df['low']) > (df['high'] - df['high'].shift(1)), 
                              np.maximum(df['low'].shift(1) - df['low'], 0), 0)

    # Smoothed +DM, -DM, TR (Wilder's smoothing - typically EMA-like)
    # For simplicity, rolling mean is used here as in original code.
    # Consider replacing with Wilder's smoothing for more standard ADX if issues persist.
    df['plus_di'] = 100 * (df['plus_dm'].rolling(window=14).mean() / df['atr'])
    df['minus_di'] = 100 * (df['minus_dm'].rolling(window=14).mean() / df['atr'])
    
    # Calculate DX
    # Ensure plus_di + minus_di is not zero to avoid division by zero
    sum_di = df['plus_di'] + df['minus_di']
    df['dx'] = np.where(sum_di == 0, 0, 100 * abs(df['plus_di'] - df['minus_di']) / sum_di)
    df['adx'] = df['dx'].rolling(window=14).mean() # ADX is smoothed DX
    
    # Traditional price trend (for find_entries)
    df['trend'] = 'sideways'
    if len(df) > 1:
        for i in range(1, len(df)):
            if df.high.iloc[i] > df.high.iloc[i-1] and df.low.iloc[i] > df.low.iloc[i-1]:
                df.loc[df.index[i], 'trend'] = 'uptrend'
            elif df.high.iloc[i] < df.high.iloc[i-1] and df.low.iloc[i] < df.low.iloc[i-1]:
                df.loc[df.index[i], 'trend'] = 'downtrend'
    
    # Clean up temporary columns
    df.drop(columns=['high_low_diff', 'high_prev_close_diff', 'low_prev_close_diff', 'tr', 'plus_dm', 'minus_dm', 'dx'], inplace=True, errors='ignore')
    
    return df

# ─── REGIME CLASSIFIER ────────────────────────────────────────────
def classify_market_regime(
    df: pd.DataFrame,
    start_time: datetime,
    end_time: datetime,
    slope_thresh: float = None,         # From UI: "Linear Regression Slope Threshold"
    pct_slope_thresh: float = 0.002,    # Default target % change for smoothed regression
    r2_thresh: float = None,            # From UI: "R² Threshold"
    r2_min: float = 0.3,                # Default minimum R² for regression quality
    adx_thresh: float = 25.0,           # ADX strength threshold
    smooth_window: int = 50,            # EMA period for price smoothing
    ignore_last_bar: bool = True,       # Option to ignore last bar for robustness
    # Legacy parameters (ema_weight, price_weight, reg_weight) from UI are NOT USED by this function's logic.
    # This function uses a direct approach combining smoothed regression and ADX/DI.
    ema_weight: float = None,
    price_weight: float = None,
    reg_weight: float = None,
    adx_boost: float = None # Not in original call from UI code
) -> str:
    """
    Improved market regime classifier.
    Focuses on:
    1. Smoothed Price Regression: Uses regression on an EMA-smoothed price series.
    2. Percentage-based Slope: Threshold for trend is based on % change over the window.
    3. ADX Confirmation: Uses ADX for trend strength and DI for direction confirmation.
    4. R-squared Quality: Ensures the linear fit is reasonably good.
    
    IMPORTANT NOTE ON PARAMETERS:
    - slope_thresh (from UI "Linear Regression Slope Threshold"): This value will be used as pct_slope_thresh.
      It should represent the MINIMUM PERCENTAGE CHANGE (e.g., 0.005 for 0.5%) over the analysis window for the
      smoothed price regression line. The default UI value of 0.0003 (0.03%) is LIKELY TOO LOW and will make
      the classification overly sensitive. Try increasing this in the UI (e.g., to 0.002, 0.005, or 0.01).
    - r2_thresh (from UI "R² Threshold"): This value will be used as r2_min.
    - ema_weight, price_weight, reg_weight: These weights ARE NOT USED by this classification logic.
    """
    # ─── BACKWARD COMPATIBILITY & PARAMETER INTERPRETATION ───────────────────
    if slope_thresh is not None:
        # CRITICAL: User's slope_thresh from UI (e.g. 0.0003) is used as pct_slope_thresh.
        # This means it's interpreted as a percentage change over the window.
        # A value of 0.0003 (0.03%) is very sensitive.
        pct_slope_thresh = slope_thresh
    
    if r2_thresh is not None:
        r2_min = r2_thresh
    
    # ─── SLICE THE TIME WINDOW ─────────────────────────────────────
    mask = (df['time'] >= start_time) & (df['time'] <= end_time)
    data_window = df.loc[mask].copy()
    
    if len(data_window) < 10:  # Need enough data for meaningful calculation
        return "sideways"
    
    # ─── PREPARE SMOOTHED DATA ────────────────────────────────────
    smooth_col = f'ema{smooth_window}'
    if smooth_col not in data_window.columns or data_window[smooth_col].isnull().all():
        # Calculate if missing or all NaNs, though 'calculate_indicators' should have done this
        data_window[smooth_col] = data_window['close'].ewm(span=smooth_window, adjust=False).mean()
    
    # Data for regression (optionally drop last bar)
    if ignore_last_bar and len(data_window) > 10 : # ensure there's enough data after dropping
        regression_data = data_window.iloc[:-1].copy()
        adx_analysis_data = data_window.iloc[:-1].copy() # Use same subset for ADX if ignoring last bar
    else:
        regression_data = data_window.copy()
        adx_analysis_data = data_window.copy()

    if len(regression_data) < 2: # Need at least two points for regression
        return "sideways"
    if regression_data[smooth_col].isnull().all(): # Check if smoothed data is all NaN
        st.warning(f"Smoothed data ({smooth_col}) for regression is all NaN. Defaulting to sideways.")
        return "sideways"

    # ─── 1) SMOOTHED REGRESSION SLOPE (AS PERCENTAGE) ───────────────
    time_deltas = (regression_data['time'] - regression_data['time'].iloc[0]).dt.total_seconds()
    X = time_deltas.values
    y_smooth = regression_data[smooth_col].values

    try:
        # Remove NaNs from y_smooth and corresponding X values if any
        valid_indices = ~np.isnan(y_smooth)
        if np.sum(valid_indices) < 2 : # Not enough valid points
            return "sideways"
        X_valid = X[valid_indices]
        y_smooth_valid = y_smooth[valid_indices]

        A = np.vstack([X_valid, np.ones_like(X_valid)]).T
        m, c = np.linalg.lstsq(A, y_smooth_valid, rcond=None)[0]
    except np.linalg.LinAlgError:
        return "sideways" 

    y_fitted = m * X_valid + c # Fitted values on valid points
    
    ss_res = np.sum((y_smooth_valid - y_fitted)**2)
    ss_tot = np.sum((y_smooth_valid - y_smooth_valid.mean())**2)
    current_r2 = 1 - (ss_res / ss_tot) if ss_tot > 0 else 0

    if len(y_fitted) < 2 or y_fitted[0] == 0:
        pct_move = 0
    else:
        pct_move = (y_fitted[-1] - y_fitted[0]) / y_fitted[0]
    
    # ─── 2) ADX DIRECTIONAL BIAS ─────────────────────────────────
    # Ensure ADX/DI columns exist and are not all NaN
    required_adx_cols = ['adx', 'plus_di', 'minus_di']
    for col in required_adx_cols:
        if col not in adx_analysis_data.columns or adx_analysis_data[col].isnull().all():
            st.warning(f"ADX component '{col}' is missing or all NaN. Defaulting to sideways.")
            return "sideways"
            
    avg_adx = adx_analysis_data['adx'].mean() # Pandas mean skips NaNs by default
    avg_plus_di = adx_analysis_data['plus_di'].mean() 
    avg_minus_di = adx_analysis_data['minus_di'].mean()
    
    # ─── COMBINE THE TWO ROBUST SIGNALS ─────────────────────────────
    # st.markdown(f"Debug: pct_move={pct_move:.4f} (thresh={pct_slope_thresh}), R2={current_r2:.2f} (thresh={r2_min}), ADX={avg_adx:.2f} (thresh={adx_thresh}), +DI={avg_plus_di:.2f}, -DI={avg_minus_di:.2f}")

    if abs(pct_move) >= pct_slope_thresh and current_r2 >= r2_min:
        slope_trend = 'uptrend' if pct_move > 0 else 'downtrend'
        
        if avg_adx >= adx_thresh:
            if slope_trend == 'uptrend' and avg_plus_di > avg_minus_di:
                return 'uptrend'
            elif slope_trend == 'downtrend' and avg_minus_di > avg_plus_di:
                return 'downtrend'
            elif abs(pct_move) >= pct_slope_thresh * 1.5: # Slope is strong enough to override DI conflict
                return slope_trend
            else: # ADX strong, but DIs conflict with slope, and slope not dominant enough
                return 'sideways'
        else: # ADX is weak
            if abs(pct_move) >= pct_slope_thresh * 1.5: # Slope must be stronger if ADX is weak
                return slope_trend
            else: # Weak ADX and moderate slope
                return 'sideways'
    else: # Slope not significant enough or R² too low
        return 'sideways'


# ─── ENTRY DETECTION ─────────────────────────────────────────────
def find_entries(df, params):
    trades = []
    if df.empty or not all(col in df.columns for col in ['trend', 'rsi', 'ema12', 'ema26', 'high', 'low', 'close', 'volume', 'adx', 'ema_trend', 'time']):
        st.warning("DataFrame is missing required columns for entry detection.")
        return trades
        
    df['tick_count'] = 0 # Initialize tick_count column
    for i in range(1, len(df)): # Start from 1 to allow lookback to i-1
        ticks = 0
        t = df.trend.iloc[i] # Use .iloc for positional indexing
        
        # RSI conditions
        if (t in ['uptrend','sideways'] and df.rsi.iloc[i]<params['rsi_low']) or \
           (t=='downtrend' and df.rsi.iloc[i]>params['rsi_high']):
            ticks+=1
            
        # EMA crossover
        if (df.ema12.iloc[i]>df.ema26.iloc[i] and df.ema12.iloc[i-1]<=df.ema26.iloc[i-1]) or \
           (df.ema12.iloc[i]<df.ema26.iloc[i] and df.ema12.iloc[i-1]>=df.ema26.iloc[i-1]):
            ticks+=1
            
        # Breakout condition
        lookback = min(i, params['lookback_period'])
        # Ensure lookback slice is not empty
        if i - lookback < i:
            prev_high = df.high.iloc[i-lookback:i].max()
            prev_low = df.low.iloc[i-lookback:i].min()
            if df.close.iloc[i]>prev_high or df.close.iloc[i]<prev_low:
                ticks+=1
        
        # Volume spike condition
        if params['use_volume']:
            # Ensure lookback slice is not empty for volume mean calculation
            if i - lookback < i :
                mean_volume_lookback = df.volume.iloc[i-lookback:i].mean()
                if df.volume.iloc[i] > mean_volume_lookback * params['volume_threshold']:
                    ticks+=1
            
        # ADX condition for trend strength
        if not pd.isna(df.adx.iloc[i]) and df.adx.iloc[i] > params['adx_threshold']:
            ticks+=1
            
        df.loc[df.index[i],'tick_count'] = ticks # Use .loc with original index for assignment
        if ticks>=params['tick_req']:
            entry_direction = 'long' if df.ema12.iloc[i]>df.ema26.iloc[i] else 'short'
            
            if params['trend_filter']:
                overall_trend = df.ema_trend.iloc[i]
                if (entry_direction == 'long' and overall_trend == 'downtrend') or \
                   (entry_direction == 'short' and overall_trend == 'uptrend'):
                    continue # Skip if entry contradicts strong overall trend
                    
            trades.append({
                'idx': df.index[i], # Store original DataFrame index
                'time': df.time.iloc[i],
                'price': df.close.iloc[i],
                'direction': entry_direction,
                'ticks': ticks
            })
    return trades

# ─── BACKTEST ───────────────────────────────────────────────────
def backtest(df, trades, params):
    results = []
    if df.empty:
        return results, 0

    for t in trades:
        # Find the actual numerical position of t['idx'] if it's a label-based index
        try:
            start_pos = df.index.get_loc(t['idx'])
        except KeyError:
            st.warning(f"Trade index {t['idx']} not found in DataFrame. Skipping trade.")
            continue

        end_pos = min(start_pos + params['duration'], len(df)-1)
        # Create window using iloc for positional slicing
        window = df.iloc[start_pos : end_pos+1] # +1 because iloc is exclusive at end
        
        if window.empty:
            continue

        entry_price = t['price']

        if t['direction']=='long':
            max_gain_price = window['high'].max()
            min_loss_price = window['low'].min()
            
            max_gain_pct = ((max_gain_price - entry_price) / entry_price) if entry_price != 0 else 0
            max_loss_pct = ((entry_price - min_loss_price) / entry_price) if entry_price != 0 else 0
            
            target_price = entry_price * (1 + params['target'])
            stop_loss_price = entry_price * (1 - params['stop_loss'])
            
            hit_target_time = None
            hit_stop_time = None

            for _, row in window.iterrows():
                if row['high'] >= target_price:
                    hit_target_time = row['time']
                    break # Target hit
                if row['low'] <= stop_loss_price: # Check if stop loss is hit before target on the same bar or later
                    hit_stop_time = row['time']
                    break # Stop loss hit
            
            win = (hit_target_time is not None) and (hit_stop_time is None or hit_target_time <= hit_stop_time)

        else: # Short trade
            max_gain_price = window['low'].min()
            min_loss_price = window['high'].max()

            max_gain_pct = ((entry_price - max_gain_price) / entry_price) if entry_price != 0 else 0
            max_loss_pct = ((min_loss_price - entry_price) / entry_price) if entry_price != 0 else 0

            target_price = entry_price * (1 - params['target'])
            stop_loss_price = entry_price * (1 + params['stop_loss'])

            hit_target_time = None
            hit_stop_time = None

            for _, row in window.iterrows():
                if row['low'] <= target_price:
                    hit_target_time = row['time']
                    break # Target hit
                if row['high'] >= stop_loss_price:
                    hit_stop_time = row['time']
                    break # Stop loss hit
            
            win = (hit_target_time is not None) and (hit_stop_time is None or hit_target_time <= hit_stop_time)
        
        results.append({
            **t,
            'result': 'win' if win else 'loss',
            'max_gain': round(max_gain_pct, 4),
            'max_loss': round(max_loss_pct, 4)
        })
    
    win_rate = sum(r['result']=='win' for r in results)/len(results) if results else 0
    return results, win_rate


# ─── PLOTTING ────────────────────────────────────────────────────
def plot_technical_chart(df):
    """Create enhanced chart with technical indicators"""
    if df.empty:
        st.warning("Cannot plot chart with empty data.")
        return go.Figure()

    fig = sp.make_subplots(
        rows=5, cols=1,
        row_heights=[0.4, 0.15, 0.15, 0.15, 0.15],
        vertical_spacing=0.03,
        subplot_titles=("OHLC & EMAs", "Volume", "RSI (14)", "MACD", "ADX")
    )

    # OHLC Chart with EMAs
    fig.add_trace(
        go.Candlestick(
            x=df.time, open=df.open, high=df.high, 
            low=df.low, close=df.close, name="OHLC"
        ), 
        row=1, col=1
    )
    
    if 'ema12' in df.columns: fig.add_trace(go.Scatter(x=df.time, y=df.ema12, name='EMA12', line=dict(color='blue', width=1)), row=1, col=1)
    if 'ema26' in df.columns: fig.add_trace(go.Scatter(x=df.time, y=df.ema26, name='EMA26', line=dict(color='orange', width=1)), row=1, col=1)
    if 'ema50' in df.columns: fig.add_trace(go.Scatter(x=df.time, y=df.ema50, name='EMA50', line=dict(color='green', width=1)), row=1, col=1)

    # Volume
    if 'volume' in df.columns and 'close' in df.columns and 'open' in df.columns:
        colors = ['red' if c < o else 'green' for c, o in zip(df.close, df.open)]
        fig.add_trace(
            go.Bar(x=df.time, y=df.volume, name='Volume', marker_color=colors), 
            row=2, col=1
        )

    # RSI
    if 'rsi' in df.columns:
        fig.add_trace(
            go.Scatter(x=df.time, y=df.rsi, name='RSI', line=dict(color='purple')), 
            row=3, col=1
        )
        fig.add_hline(y=70, line_dash="dash", line_color="red", row=3, col=1)
        fig.add_hline(y=30, line_dash="dash", line_color="green", row=3, col=1)

    # MACD
    if 'macd' in df.columns: fig.add_trace(go.Scatter(x=df.time, y=df.macd, name='MACD', line=dict(color='blue')), row=4, col=1)
    if 'signal_line' in df.columns: fig.add_trace(go.Scatter(x=df.time, y=df.signal_line, name='Signal', line=dict(color='orange')), row=4, col=1)

    # ADX
    if 'adx' in df.columns: fig.add_trace(go.Scatter(x=df.time, y=df.adx, name='ADX', line=dict(color='black')), row=5, col=1)
    if 'plus_di' in df.columns: fig.add_trace(go.Scatter(x=df.time, y=df.plus_di, name='+DI', line=dict(color='green')), row=5, col=1)
    if 'minus_di' in df.columns: fig.add_trace(go.Scatter(x=df.time, y=df.minus_di, name='-DI', line=dict(color='red')), row=5, col=1)

    fig.update_layout(
        height=1000,
        title_text="Technical Analysis Chart",
        xaxis_rangeslider_visible=False,
        showlegend=True,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
    )
    fig.update_yaxes(title_text="Price", row=1, col=1)
    fig.update_yaxes(title_text="Volume", row=2, col=1)
    fig.update_yaxes(title_text="RSI", row=3, col=1)
    fig.update_yaxes(title_text="MACD", row=4, col=1)
    fig.update_yaxes(title_text="ADX", row=5, col=1)
    return fig

def plot_trades(df, trades):
    # ... (plot_trades function seems okay, ensure df and trades are not empty) ...
    # This function was not explicitly requested for modification but is part of the system.
    # Minor check: ensure 'ema12', 'ema26' exist if used.
    if df.empty:
        st.warning("Cannot plot trades with empty data.")
        return go.Figure()
        
    fig = go.Figure(go.Candlestick(x=df.time, open=df.open, high=df.high, low=df.low, close=df.close, name="OHLC"))
    
    if 'ema12' in df.columns: fig.add_trace(go.Scatter(x=df.time, y=df.ema12, name='EMA12', line=dict(color='blue', width=1)))
    if 'ema26' in df.columns: fig.add_trace(go.Scatter(x=df.time, y=df.ema26, name='EMA26', line=dict(color='orange', width=1)))
    
    for t in trades:
        marker_symbol = 'triangle-up' if t['direction'] == 'long' else 'triangle-down'
        marker_color = 'green' if t['result'] == 'win' else 'red'
        
        fig.add_trace(go.Scatter(
            x=[t['time']], 
            y=[t['price']], 
            mode='markers',
            marker=dict(symbol=marker_symbol, color=marker_color, size=12, line=dict(width=1, color='black')),
            name=f"{t['direction']} {t['result']}"
        ))
        
        fig.add_annotation(
            x=t['time'],
            y=t['price'] * (1.01 if t['direction'] == 'long' else 0.99), # Adjust y for annotation visibility
            text=f"{t['max_gain']:.2%}" if t['result'] == 'win' else f"{t['max_loss']:.2%}",
            showarrow=True, arrowhead=1, arrowcolor=marker_color, arrowwidth=1.5, arrowsize=1,
            ax=0, ay=-30 if t['direction'] == 'long' else 30
        )
    
    fig.update_layout(title='Entries & Results', xaxis_rangeslider_visible=False, height=600, showlegend=True)
    return fig

# ─── STREAMLIT UI ───────────────────────────────────────────────
st.set_page_config(layout='wide', page_title='Intraday Backtester')
st.title("⚙️ Enhanced Intraday Strategy Backtester")

with st.sidebar:
    st.subheader("Strategy Type")
    strategy_type = st.radio(
        "Select Strategy",
        ["Trend Following", "Mean Reversion", "Breakout", "Custom"],
        index=0 # Default to "Trend Following"
    )
    # Default parameter values based on strategy type (will be overridden by form if submitted)
    # These are applied if the form hasn't been submitted yet for that strategy type selection
    # Note: submit variable is defined later, this logic will run on first load or radio change
    
    # --- Form for Parameters ---
    with st.form('params'):
        st.subheader('Parameters')
        
        exchange = st.selectbox('Exchange', ['NSE', 'BSE'], index=0)
        symbol = st.text_input('Symbol', 'ICICIBANK').upper()
        sdate = st.date_input('Start Date', value=datetime.now().date() - timedelta(days=1)) # Default to yesterday for more data
        stime = st.time_input('Start Time', value=datetime.strptime('09:15', '%H:%M').time())
        edate = st.date_input('End Date', value=datetime.now().date() - timedelta(days=1)) # Default to yesterday
        etime = st.time_input('End Time', value=datetime.strptime('15:30', '%H:%M').time())
        interval = st.selectbox('Interval', ['ONE_MINUTE', 'FIVE_MINUTE', 'FIFTEEN_MINUTE', 'THIRTY_MINUTE'], index=0)
        
        st.markdown("---")
        st.subheader("Strategy Parameters")
        tick_req = st.slider('Signals Required', 1, 5, 3)
        rsi_low_default, rsi_high_default = (40, 60) if strategy_type == "Trend Following" else (20, 80) if strategy_type == "Mean Reversion" else (50,50) if strategy_type == "Breakout" else (30,70)
        rsi_low = st.slider('RSI Low Threshold', 10, 50, rsi_low_default)
        rsi_high = st.slider('RSI High Threshold', 50, 90, rsi_high_default)
        
        adx_thresh_default = 25 if strategy_type == "Trend Following" else 15 if strategy_type == "Mean Reversion" else 30 if strategy_type == "Breakout" else 25
        adx_threshold = st.slider('ADX Threshold (Entry)', 15, 40, adx_thresh_default) # Renamed for clarity vs trend ADX
        
        lookback_default = 10 if strategy_type != "Breakout" else 20
        lookback_period = st.slider('Lookback Period (Breakout/Volume)', 5, 30, lookback_default)
        
        use_volume_default = True if strategy_type == "Breakout" else True
        use_volume = st.checkbox('Use Volume Filter', value=use_volume_default)
        volume_thresh_default = 1.5 if strategy_type != "Breakout" else 2.0
        volume_threshold = st.slider('Volume Spike Threshold (x Mean)', 1.0, 3.0, volume_thresh_default, step=0.1)
        
        trend_filter_default = True if strategy_type == "Trend Following" else False
        trend_filter = st.checkbox('Filter Entries by EMA Trend Direction', value=trend_filter_default)
        
        st.markdown("---")
        st.subheader("Risk Management")
        target = st.slider('Target (%)', 0.5, 5.0, 1.0, step=0.1) / 100
        stop_loss = st.slider('Stop Loss (%)', 0.2, 3.0, 0.5, step=0.1) / 100
        duration = st.slider('Max Trade Duration (bars)', 5, 50, 20)
        
        st.markdown("---")
        st.subheader("Market Trend Detection Parameters")
        st.info("For classify_market_regime function. Adjust 'Slope Threshold' carefully.")
        # Adjusted default and range for pct_slope_thresh
        # The UI name is "Linear Regression Slope Threshold"
        # This value is used as pct_slope_thresh in classify_market_regime
        # It means: minimum percentage change (e.g., 0.005 for 0.5%) over the window.
        slope_param_default = 0.003 # Default to 0.3%
        slope_param = st.slider('Linear Regression Slope Threshold (Window %)', 
                                0.0005, 0.02, slope_param_default, # Range from 0.05% to 2%
                                step=0.0005, format="%.4f",
                                help="Interpreted as minimum % change of smoothed price regression line over the entire analysis window. E.g., 0.005 = 0.5%.")
        r2_param = st.slider('R² Threshold (Trend Quality)', 0.2, 0.9, 0.5, step=0.05, # Adjusted default
                             help="Minimum R-squared value for the regression line to be considered a good fit.")
        
        st.markdown("---")
        st.markdown(" Trend Detection Weights (Not used by current classify_market_regime)")
        col1, col2, col3 = st.columns(3)
        with col1: reg_weight = st.slider('Regression W.', 0.1, 0.6, 0.3, step=0.1, disabled=True)
        with col2: ema_weight = st.slider('EMA W.', 0.1, 0.6, 0.4, step=0.1, disabled=True)
        with col3: price_weight = st.slider('Price Action W.', 0.1, 0.6, 0.3, step=0.1, disabled=True)
        
        submit = st.form_submit_button('Run Backtest')

if submit:
    if not st.session_state.api_connected:
        connect_to_api()
    
    if st.session_state.api_connected: # Proceed only if connection successful
        sym_info = get_symbol_token(exchange, symbol)
        if not sym_info or 'symboltoken' not in sym_info: # Check if sym_info is valid
            st.error(f'❌ Symbol "{symbol}" not found or invalid response.')
            st.stop()
        
        st.success(f"✅ Found: {sym_info.get('tradingsymbol', sym_info.get('name', 'Unknown Symbol'))} (Token: {sym_info['symboltoken']})")
        
        frm = datetime.combine(sdate, stime)
        to = datetime.combine(edate, etime)

        if frm >= to:
            st.error("❌ Start date/time must be before end date/time.")
            st.stop()

        with st.spinner('Fetching and analyzing data...'):
            candles_df = fetch_candles(exchange, sym_info['symboltoken'], frm, to, interval)
            
            if candles_df.empty:
                st.error("❌ No candle data fetched. Cannot proceed.")
                st.stop()

            df_with_indicators = calculate_indicators(candles_df.copy()) # Use a copy
            
            if df_with_indicators.empty:
                st.error("❌ Failed to calculate indicators.")
                st.stop()

            # Classify market regime for the entire period
            # Note: The weights (ema_weight, price_weight, reg_weight) are passed but
            # the current classify_market_regime does not use them.
            # slope_param from UI is used as slope_thresh (which becomes pct_slope_thresh)
            # r2_param from UI is used as r2_thresh (which becomes r2_min)
            market_trend = classify_market_regime(
                df_with_indicators, frm, to, 
                slope_thresh=slope_param, # This is the UI slider value
                r2_thresh=r2_param,       # This is the UI slider value
                ema_weight=ema_weight,         # Passed but not used by new logic
                price_weight=price_weight,     # Passed but not used by new logic
                reg_weight=reg_weight          # Passed but not used by new logic
            )
            
        trend_colors = {'uptrend': 'green', 'downtrend': 'red', 'sideways': 'orange'}
        st.markdown(f"## Market Trend Analysis (for {frm.strftime('%Y-%m-%d %H:%M')} to {to.strftime('%Y-%m-%d %H:%M')})")
        st.markdown(f"<h3 style='color:{trend_colors.get(market_trend, 'black')};'>Overall Market Trend is: <b>{market_trend.upper()}</b></h3>", unsafe_allow_html=True)
        
        st.subheader("Technical Analysis Chart")
        fig_tech = plot_technical_chart(df_with_indicators)
        st.plotly_chart(fig_tech, use_container_width=True)
        
        # Display latest indicator values
        if not df_with_indicators.empty:
            latest_rsi = df_with_indicators['rsi'].iloc[-1] if 'rsi' in df_with_indicators.columns and not df_with_indicators['rsi'].empty else np.nan
            latest_macd = df_with_indicators['macd'].iloc[-1] if 'macd' in df_with_indicators.columns and not df_with_indicators['macd'].empty else np.nan
            latest_signal = df_with_indicators['signal_line'].iloc[-1] if 'signal_line' in df_with_indicators.columns and not df_with_indicators['signal_line'].empty else np.nan
            latest_adx = df_with_indicators['adx'].iloc[-1] if 'adx' in df_with_indicators.columns and not df_with_indicators['adx'].empty else np.nan
            
            col1, col2, col3, col4 = st.columns(4)
            with col1: st.metric("Latest RSI", f"{latest_rsi:.2f}" if not pd.isna(latest_rsi) else "N/A")
            with col2: st.metric("Latest MACD", f"{latest_macd:.2f}" if not pd.isna(latest_macd) else "N/A")
            with col3: st.metric("Latest Signal", f"{latest_signal:.2f}" if not pd.isna(latest_signal) else "N/A")
            with col4: st.metric("Latest ADX", f"{latest_adx:.2f}" if not pd.isna(latest_adx) else "N/A")

        # Prepare parameters for entry detection and backtesting
        entry_params = {
            'rsi_low': rsi_low, 'rsi_high': rsi_high,
            'adx_threshold': adx_threshold, # This is for entry logic, separate from trend ADX
            'lookback_period': lookback_period,
            'use_volume': use_volume, 'volume_threshold': volume_threshold,
            'trend_filter': trend_filter, 'tick_req': tick_req
        }
        risk_params = {
            'target': target, 'stop_loss': stop_loss, 'duration': duration
        }

        st.subheader("Backtest Results")
        trades_found = find_entries(df_with_indicators, entry_params)
        if trades_found:
            st.write(f"Found {len(trades_found)} potential trade entries.")
            trade_results, win_rate = backtest(df_with_indicators, trades_found, risk_params)
            
            st.metric("Win Rate", f"{win_rate:.2%}")
            
            fig_trades = plot_trades(df_with_indicators, trade_results)
            st.plotly_chart(fig_trades, use_container_width=True)
            
            st.subheader("Trade Log")
            results_df = pd.DataFrame(trade_results)
            # Select and rename columns for display
            if not results_df.empty:
                display_df = results_df[['time', 'direction', 'price', 'result', 'max_gain', 'max_loss', 'ticks']].copy()
                display_df.rename(columns={'price': 'entry_price', 'ticks': 'signals_met'}, inplace=True)
                st.dataframe(display_df)
            else:
                st.write("No trades to display in log.")
        else:
            st.write("No trade entries found with the current parameters.")
    else:
        st.warning("API not connected. Please check credentials and try again.")