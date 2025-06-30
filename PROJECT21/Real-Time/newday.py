import streamlit as st

st.set_page_config(page_title="Smart Trading Dashboard", layout="wide")
import json
import threading
import time
from datetime import datetime, timedelta

import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.subplots as sp
import pyotp

# ─── GEMINI AI INTEGRATION ─────────────────────────────────────────
import google.generativeai as genai
from SmartApi import SmartConnect
# Configure Gemini API
genai.configure(api_key="AIzaSyBJs2kRg_XlHk9OQKRdA8C7mfRIZm4VhH8")
model = genai.GenerativeModel('gemini-2.0-flash')

def prepare_market_data_for_gemini(df, max_rows=100):
    """
    Prepare market data for Gemini analysis with token limit consideration
    """
    if df.empty:
        return None
    
    # Take recent data to stay within token limits
    recent_df = df.tail(max_rows).copy()
    
    # Prepare summary statistics
    summary_data = {
        'timeframe': f"{recent_df['time'].iloc[0]} to {recent_df['time'].iloc[-1]}",
        'total_candles': len(recent_df),
        'price_change': {
            'start_price': float(recent_df['close'].iloc[0]),
            'end_price': float(recent_df['close'].iloc[-1]),
            'change_percent': float(((recent_df['close'].iloc[-1] - recent_df['close'].iloc[0]) / recent_df['close'].iloc[0]) * 100)
        },
        'technical_indicators': {
            'latest_rsi': float(recent_df['rsi'].iloc[-1]) if 'rsi' in recent_df.columns and not pd.isna(recent_df['rsi'].iloc[-1]) else None,
            'latest_macd': float(recent_df['macd'].iloc[-1]) if 'macd' in recent_df.columns and not pd.isna(recent_df['macd'].iloc[-1]) else None,
            'latest_adx': float(recent_df['adx'].iloc[-1]) if 'adx' in recent_df.columns and not pd.isna(recent_df['adx'].iloc[-1]) else None,
            'ema12_vs_ema26': 'above' if recent_df['ema12'].iloc[-1] > recent_df['ema26'].iloc[-1] else 'below',
            'price_vs_ema50': 'above' if recent_df['close'].iloc[-1] > recent_df['ema50'].iloc[-1] else 'below'
        },
        'price_action': {
            'highest_high': float(recent_df['high'].max()),
            'lowest_low': float(recent_df['low'].min()),
            'volatility': float(recent_df['close'].std()),
            'volume_trend': 'increasing' if recent_df['volume'].iloc[-10:].mean() > recent_df['volume'].iloc[-20:-10].mean() else 'decreasing'
        }
    }
    
    # Add recent candle data (last 20 candles for context)
    recent_candles = recent_df.tail(20)[['time', 'open', 'high', 'low', 'close', 'volume']].to_dict('records')
    summary_data['recent_candles'] = recent_candles
    
    return summary_data

def analyze_market_with_gemini(df):
    """
    Send market data to Gemini for trend analysis
    """
    try:
        market_data = prepare_market_data_for_gemini(df)
        if not market_data:
            return "sideways", "No data available for analysis"
        
        prompt = f"""
        You are a professional technical analyst. Analyze the following market data and determine the overall trend.

        Market Data Summary:
        {json.dumps(market_data, indent=2, default=str)}

        Based on this data, please determine if the market trend is:
        1. "uptrend" - if the market is showing bullish momentum
        2. "downtrend" - if the market is showing bearish momentum  
        3. "sideways" - if the market is consolidating or moving sideways

        Consider:
        - Price action and recent candlestick patterns
        - Technical indicators (RSI, MACD, ADX, EMAs)
        - Volume trends
        - Overall price momentum

        Respond with ONLY ONE WORD: either "uptrend", "downtrend", or "sideways"
        Then on a new line, provide a brief 1-sentence explanation.
        """
        
        response = model.generate_content(prompt)
        
        # Parse response
        lines = response.text.strip().split('\n')
        trend = lines[0].lower().strip()
        explanation = lines[1] if len(lines) > 1 else "No explanation provided"
        
        # Validate trend response
        if trend not in ['uptrend', 'downtrend', 'sideways']:
            return "sideways", f"Invalid response: {trend}"
            
        return trend, explanation
        
    except Exception as e:
        st.warning(f"Gemini AI analysis failed: {e}")
        return "sideways", f"Analysis failed: {str(e)}"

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
        'smartapi': None,
        'gemini_trend': None,
        'gemini_explanation': None,
        'code_trend': None,
        'trades': [],  # Add this
        'backtest_results': [],  # Add this
        'win_rate': 0.0 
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
        if not sess or not sess.get('status'):
            st.error(f"Login failed. Response: {sess}")
            st.session_state.api_connected = False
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
            cands = [s for s in search['data'] if s.get('tradingsymbol', '').endswith(f"{symbol}-EQ") or s.get('symbol', '') == symbol]
            if not cands:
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
                df['time'] = df['time'].dt.tz_convert(None)
            else:
                df['time'] = df['time'].dt.tz_localize(None)
            return df.sort_values('time').reset_index(drop=True)
        else:
            st.error(f"Failed to fetch candle data or data is not in expected format. Response: {raw}")
            return pd.DataFrame()
    except Exception as e:
        st.error(f"Error fetching candles: {e}")
        return pd.DataFrame()

# ─── INDICATORS ─────────────────────────────────────────────────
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
    df['ema_trend'] = 'sideways'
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
    df['high_low_diff'] = df['high'] - df['low']
    df['high_prev_close_diff'] = abs(df['high'] - df['close'].shift(1))
    df['low_prev_close_diff'] = abs(df['low'] - df['close'].shift(1))
    
    df['tr'] = df[['high_low_diff', 'high_prev_close_diff', 'low_prev_close_diff']].max(axis=1)
    df['atr'] = df['tr'].rolling(window=14).mean()

    df['plus_dm'] = np.where((df['high'] - df['high'].shift(1)) > (df['low'].shift(1) - df['low']), 
                             np.maximum(df['high'] - df['high'].shift(1), 0), 0)
    df['minus_dm'] = np.where((df['low'].shift(1) - df['low']) > (df['high'] - df['high'].shift(1)), 
                              np.maximum(df['low'].shift(1) - df['low'], 0), 0)

    df['plus_di'] = 100 * (df['plus_dm'].rolling(window=14).mean() / df['atr'])
    df['minus_di'] = 100 * (df['minus_dm'].rolling(window=14).mean() / df['atr'])
    
    sum_di = df['plus_di'] + df['minus_di']
    df['dx'] = np.where(sum_di == 0, 0, 100 * abs(df['plus_di'] - df['minus_di']) / sum_di)
    df['adx'] = df['dx'].rolling(window=14).mean()
    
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
    slope_thresh: float = None,
    pct_slope_thresh: float = 0.002,
    r2_thresh: float = None,
    r2_min: float = 0.3,
    adx_thresh: float = 25.0,
    smooth_window: int = 50,
    ignore_last_bar: bool = True,
    ema_weight: float = None,
    price_weight: float = None,
    reg_weight: float = None,
    adx_boost: float = None
) -> str:
    """Improved market regime classifier."""
    if slope_thresh is not None:
        pct_slope_thresh = slope_thresh
    
    if r2_thresh is not None:
        r2_min = r2_thresh
    
    mask = (df['time'] >= start_time) & (df['time'] <= end_time)
    data_window = df.loc[mask].copy()
    
    if len(data_window) < 10:
        return "sideways"
    
    smooth_col = f'ema{smooth_window}'
    if smooth_col not in data_window.columns or data_window[smooth_col].isnull().all():
        data_window[smooth_col] = data_window['close'].ewm(span=smooth_window, adjust=False).mean()
    
    if ignore_last_bar and len(data_window) > 10:
        regression_data = data_window.iloc[:-1].copy()
        adx_analysis_data = data_window.iloc[:-1].copy()
    else:
        regression_data = data_window.copy()
        adx_analysis_data = data_window.copy()

    if len(regression_data) < 2:
        return "sideways"
    if regression_data[smooth_col].isnull().all():
        st.warning(f"Smoothed data ({smooth_col}) for regression is all NaN. Defaulting to sideways.")
        return "sideways"

    time_deltas = (regression_data['time'] - regression_data['time'].iloc[0]).dt.total_seconds()
    X = time_deltas.values
    y_smooth = regression_data[smooth_col].values

    try:
        valid_indices = ~np.isnan(y_smooth)
        if np.sum(valid_indices) < 2:
            return "sideways"
        X_valid = X[valid_indices]
        y_smooth_valid = y_smooth[valid_indices]

        A = np.vstack([X_valid, np.ones_like(X_valid)]).T
        m, c = np.linalg.lstsq(A, y_smooth_valid, rcond=None)[0]
    except np.linalg.LinAlgError:
        return "sideways" 

    y_fitted = m * X_valid + c
    
    ss_res = np.sum((y_smooth_valid - y_fitted)**2)
    ss_tot = np.sum((y_smooth_valid - y_smooth_valid.mean())**2)
    current_r2 = 1 - (ss_res / ss_tot) if ss_tot > 0 else 0

    if len(y_fitted) < 2 or y_fitted[0] == 0:
        pct_move = 0
    else:
        pct_move = (y_fitted[-1] - y_fitted[0]) / y_fitted[0]
    
    required_adx_cols = ['adx', 'plus_di', 'minus_di']
    for col in required_adx_cols:
        if col not in adx_analysis_data.columns or adx_analysis_data[col].isnull().all():
            st.warning(f"ADX component '{col}' is missing or all NaN. Defaulting to sideways.")
            return "sideways"
            
    avg_adx = adx_analysis_data['adx'].mean()
    avg_plus_di = adx_analysis_data['plus_di'].mean() 
    avg_minus_di = adx_analysis_data['minus_di'].mean()
    
    if abs(pct_move) >= pct_slope_thresh and current_r2 >= r2_min:
        slope_trend = 'uptrend' if pct_move > 0 else 'downtrend'
        
        if avg_adx >= adx_thresh:
            if slope_trend == 'uptrend' and avg_plus_di > avg_minus_di:
                return 'uptrend'
            elif slope_trend == 'downtrend' and avg_minus_di > avg_plus_di:
                return 'downtrend'
            elif abs(pct_move) >= pct_slope_thresh * 1.5:
                return slope_trend
            else:
                return 'sideways'
        else:
            if abs(pct_move) >= pct_slope_thresh * 1.5:
                return slope_trend
            else:
                return 'sideways'
    else:
        return 'sideways'

# ─── ENTRY DETECTION ─────────────────────────────────────────────
def find_entries(df, params):
    trades = []
    if df.empty or not all(col in df.columns for col in ['trend', 'rsi', 'ema12', 'ema26', 'high', 'low', 'close', 'volume', 'adx', 'ema_trend', 'time']):
        st.warning("DataFrame is missing required columns for entry detection.")
        return trades
        
    df['tick_count'] = 0
    for i in range(1, len(df)):
        ticks = 0
        t = df.trend.iloc[i]
        
        if (t in ['uptrend','sideways'] and df.rsi.iloc[i]<params['rsi_low']) or \
           (t=='downtrend' and df.rsi.iloc[i]>params['rsi_high']):
            ticks+=1
            
        if (df.ema12.iloc[i]>df.ema26.iloc[i] and df.ema12.iloc[i-1]<=df.ema26.iloc[i-1]) or \
           (df.ema12.iloc[i]<df.ema26.iloc[i] and df.ema12.iloc[i-1]>=df.ema26.iloc[i-1]):
            ticks+=1
            
        lookback = min(i, params['lookback_period'])
        if i - lookback < i:
            prev_high = df.high.iloc[i-lookback:i].max()
            prev_low = df.low.iloc[i-lookback:i].min()
            if df.close.iloc[i]>prev_high or df.close.iloc[i]<prev_low:
                ticks+=1
        
        if params['use_volume']:
            if i - lookback < i :
                mean_volume_lookback = df.volume.iloc[i-lookback:i].mean()
                if df.volume.iloc[i] > mean_volume_lookback * params['volume_threshold']:
                    ticks+=1
            
        if not pd.isna(df.adx.iloc[i]) and df.adx.iloc[i] > params['adx_threshold']:
            ticks+=1
            
        df.loc[df.index[i],'tick_count'] = ticks
        if ticks>=params['tick_req']:
            entry_direction = 'long' if df.ema12.iloc[i]>df.ema26.iloc[i] else 'short'
            
            if params['trend_filter']:
                overall_trend = df.ema_trend.iloc[i]
                if (entry_direction == 'long' and overall_trend == 'downtrend') or \
                   (entry_direction == 'short' and overall_trend == 'uptrend'):
                    continue
                    
            trades.append({
                'idx': df.index[i],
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
        try:
            start_pos = df.index.get_loc(t['idx'])
        except KeyError:
            st.warning(f"Trade index {t['idx']} not found in DataFrame. Skipping trade.")
            continue

        end_pos = min(start_pos + params['duration'], len(df)-1)
        window = df.iloc[start_pos : end_pos+1]
        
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
                    break
                if row['low'] <= stop_loss_price:
                    hit_stop_time = row['time']
                    break
            
            win = (hit_target_time is not None) and (hit_stop_time is None or hit_target_time <= hit_stop_time)

        else:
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
                    break
                if row['high'] >= stop_loss_price:
                    hit_stop_time = row['time']
                    break
            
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
def plot_technical_chart(df, gemini_trend=None, gemini_explanation=None, code_trend=None):
    """Create enhanced chart with technical indicators and AI analysis"""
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
    
    if 'ema12' in df.columns: 
        fig.add_trace(go.Scatter(x=df.time, y=df.ema12, name='EMA12', line=dict(color='blue', width=1)), row=1, col=1)
    if 'ema26' in df.columns: 
        fig.add_trace(go.Scatter(x=df.time, y=df.ema26, name='EMA26', line=dict(color='orange', width=1)), row=1, col=1)
    if 'ema50' in df.columns: 
        fig.add_trace(go.Scatter(x=df.time, y=df.ema50, name='EMA50', line=dict(color='green', width=1)), row=1, col=1)

    # Add AI Analysis Annotation on Chart
    if gemini_trend and code_trend:
        trend_colors = {'uptrend': 'green', 'downtrend': 'red', 'sideways': 'orange'}
        
        # Position annotation at top-right of chart
        fig.add_annotation(
            x=0.98, y=0.95,
            xref="paper", yref="paper",
            text=f"<b>🤖 Gemini AI:</b> <span style='color:{trend_colors.get(gemini_trend, 'black')}'>{gemini_trend.upper()}</span><br>" +
                 f"<b>📊 Code Logic:</b> <span style='color:{trend_colors.get(code_trend, 'black')}'>{code_trend.upper()}</span><br>" +
                 f"<b>Match:</b> {'✅' if gemini_trend == code_trend else '❌'}",
            showarrow=False,
            bgcolor="rgba(255,255,255,0.8)",
            bordercolor="black",
            borderwidth=1,
            font=dict(size=12),
            align="left",
            xanchor="right",
            yanchor="top"
        )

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
    if 'macd' in df.columns: 
        fig.add_trace(go.Scatter(x=df.time, y=df.macd, name='MACD', line=dict(color='blue')), row=4, col=1)
    if 'signal_line' in df.columns: 
        fig.add_trace(go.Scatter(x=df.time, y=df.signal_line, name='Signal', line=dict(color='orange')), row=4, col=1)

    # ADX
    if 'adx' in df.columns: 
        fig.add_trace(go.Scatter(x=df.time, y=df.adx, name='ADX', line=dict(color='black')), row=5, col=1)
    if 'plus_di' in df.columns: 
        fig.add_trace(go.Scatter(x=df.time, y=df.plus_di, name='+DI', line=dict(color='green')), row=5, col=1)
    if 'minus_di' in df.columns: 
        fig.add_trace(go.Scatter(x=df.time, y=df.minus_di, name='-DI', line=dict(color='red')), row=5, col=1)
    
    fig.add_hline(y=25, line_dash="dash", line_color="gray", row=5, col=1)

    # Update layout
    fig.update_layout(
        title=f"Technical Analysis Chart - {st.session_state.get('symbol_info', {}).get('tradingsymbol', 'Unknown')}",
        xaxis_rangeslider_visible=False,
        height=800,
        showlegend=True,
        template='plotly_white'
    )
    
    # Remove x-axis labels from all but bottom subplot
    for i in range(1, 5):
        fig.update_xaxes(showticklabels=False, row=i, col=1)
    
    return fig

# ─── TREND ANALYSIS ORCHESTRATOR ─────────────────────────────────
def analyze_trends_comparison(df, start_time, end_time):
    """
    Run both Gemini AI and code logic analysis, then compare results
    """
    if df.empty:
        return None, None, None, None
    
    # Get Gemini AI analysis
    gemini_trend, gemini_explanation = analyze_market_with_gemini(df)
    
    # Get code logic analysis using your existing function
    code_trend = classify_market_regime(df, start_time, end_time)
    
    # Store in session state for persistence
    st.session_state.gemini_trend = gemini_trend
    st.session_state.gemini_explanation = gemini_explanation
    st.session_state.code_trend = code_trend
    
    return gemini_trend, gemini_explanation, code_trend, gemini_trend == code_trend
# ─── MAIN STREAMLIT APP ─────────────────────────────────────────
def main():

    st.title("🚀 Smart Trading Dashboard with AI Analysis")
    
    # Sidebar for API connection
    with st.sidebar:
        st.header("🔌 API Connection")
        if not st.session_state.api_connected:
            if st.button("Connect to Angel One API"):
                connect_to_api()
        else:
            st.success("✅ API Connected")
            if st.button("Disconnect"):
                st.session_state.api_connected = False
                st.session_state.smartapi = None
                st.rerun()
    
    if not st.session_state.api_connected:
        st.warning("Please connect to API first using the sidebar.")
        return
    
    # Main interface
    col1, col2 = st.columns([2, 1])
    with col1:
        st.subheader("📊 Symbol & Timeframe")
        symbol_input = st.text_input(
            "Enter Symbol (e.g., RELIANCE, TCS):", 
            value="RELIANCE",
            key="symbol_input_field"
        )
        
        # Enhanced date-time selection
        date_col1, date_col2 = st.columns(2)
        with date_col1:
            from_date = st.date_input(
                "From Date",
                value=datetime.now().date() - timedelta(days=1),
                key="from_date_picker"
            )
            st.time_input(
                "From Time",
                value=datetime.strptime('09:15', '%H:%M').time(),
                key="from_time_picker"
            )
        
        with date_col2:
            to_date = st.date_input(
                "To Date",
                value=datetime.now().date(),
                key="to_date_picker"
            )
            st.time_input(
                "To Time",
                value=datetime.strptime('15:30', '%H:%M').time(),
                key="to_time_picker"
            )
    
    with col2:
        st.subheader("🎛️ Settings")
        interval = st.selectbox("Interval", ["ONE_MINUTE", "FIVE_MINUTE", "FIFTEEN_MINUTE", "ONE_HOUR"], index=1, key="interval_selector")
        auto_analyze = st.checkbox("Auto AI Analysis", value=True, help="Automatically run AI analysis when chart loads",key="auto_analyze_toggle" )
    
    # Fetch and analyze button
    if st.button("🔍 Fetch Data & Analyze", type="primary"):
        with st.spinner("Fetching symbol information..."):
            symbol_info = get_symbol_token(st.session_state.exchange, symbol_input)
            
        if not symbol_info:
            st.error(f"Symbol '{symbol_input}' not found. Please check the symbol name.")
            return
            
        st.session_state.symbol_info = symbol_info
        st.session_state.symbol_token = symbol_info['symboltoken']
        
        # Fetch candle data
        with st.spinner("Fetching candle data..."):
            from_dt = datetime.combine(from_date, datetime.min.time())
            to_dt = datetime.combine(to_date, datetime.max.time())
            
            raw_candles = fetch_candles(
                st.session_state.exchange, 
                st.session_state.symbol_token, 
                from_dt, to_dt, interval
            )
        
        if raw_candles.empty:
            st.error("No candle data received. Please check date range and symbol.")
            return
        
        # Calculate indicators
        with st.spinner("Calculating technical indicators..."):
            st.session_state.candles = calculate_indicators(raw_candles)
        
        # Run trend analysis comparison if auto-analyze is enabled
        if auto_analyze:
            with st.spinner("🤖 Running AI analysis and comparing with code logic..."):
                analyze_trends_comparison(
                    st.session_state.candles, 
                    from_dt, 
                    to_dt
                )
        
        st.success(f"✅ Data loaded! {len(st.session_state.candles)} candles fetched.")
    
    # Display results if data exists
    if not st.session_state.candles.empty:
        display_analysis_results()

def display_analysis_results():
    """Display the chart and analysis results"""
    
    # AI Analysis Comparison Section
    if st.session_state.gemini_trend or st.session_state.code_trend:
        st.subheader("🧠 AI vs Code Analysis Comparison")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            if st.session_state.gemini_trend:
                trend_emoji = {"uptrend": "📈", "downtrend": "📉", "sideways": "➡️"}
                st.metric(
                    "🤖 Gemini AI Prediction", 
                    st.session_state.gemini_trend.upper(),
                    delta=trend_emoji.get(st.session_state.gemini_trend, "")
                )
                if st.session_state.gemini_explanation:
                    st.caption(f"💭 {st.session_state.gemini_explanation}")
        
        with col2:
            if st.session_state.code_trend:
                trend_emoji = {"uptrend": "📈", "downtrend": "📉", "sideways": "➡️"}
                st.metric(
                    "📊 Code Logic Result", 
                    st.session_state.code_trend.upper(),
                    delta=trend_emoji.get(st.session_state.code_trend, "")
                )
        
        with col3:
            if st.session_state.gemini_trend and st.session_state.code_trend:
                match = st.session_state.gemini_trend == st.session_state.code_trend
                st.metric(
                    "🎯 Analysis Match", 
                    "AGREE" if match else "DISAGREE",
                    delta="✅" if match else "❌"
                )
    
    # Manual AI Analysis Button
    col1, col2 = st.columns([3, 1])
    with col2:
        if st.button("🔄 Re-run AI Analysis", key="rerun_ai_btn"):
            if not st.session_state.candles.empty:
                with st.spinner("🤖 Re-analyzing with AI..."):
                    analyze_trends_comparison(
                        st.session_state.candles,
                        st.session_state.candles['time'].iloc[0],
                        st.session_state.candles['time'].iloc[-1]
                    )
                st.rerun()
    
    # Display the chart
    st.subheader("📈 Technical Analysis Chart")
    chart = plot_technical_chart(
        st.session_state.candles,
        gemini_trend=st.session_state.gemini_trend,
        gemini_explanation=st.session_state.gemini_explanation,
        code_trend=st.session_state.code_trend
    )
    st.plotly_chart(chart, use_container_width=True)

# ─── TRADE ENTRY VISUALIZATION ─────────────────────────────────────
def add_trade_entries_to_chart(fig, df, trades):
    """Add trade entry points to the existing chart"""
    if not trades or df.empty:
        return fig
    
    # Separate long and short entries
    long_entries = [t for t in trades if t['direction'] == 'long']
    short_entries = [t for t in trades if t['direction'] == 'short']
    
    # Add long entry markers
    if long_entries:
        long_times = [df.loc[t['idx'], 'time'] for t in long_entries if t['idx'] in df.index]
        long_prices = [t['price'] for t in long_entries if t['idx'] in df.index]
        
        fig.add_trace(
            go.Scatter(
                x=long_times,
                y=long_prices,
                mode='markers',
                marker=dict(
                    symbol='triangle-up',
                    size=12,
                    color='green',
                    line=dict(width=2, color='darkgreen')
                ),
                name='Long Entry',
                hovertemplate='<b>Long Entry</b><br>Time: %{x}<br>Price: %{y}<extra></extra>'
            ),
            row=1, col=1
        )
    
    # Add short entry markers
    if short_entries:
        short_times = [df.loc[t['idx'], 'time'] for t in short_entries if t['idx'] in df.index]
        short_prices = [t['price'] for t in short_entries if t['idx'] in df.index]
        
        fig.add_trace(
            go.Scatter(
                x=short_times,
                y=short_prices,
                mode='markers',
                marker=dict(
                    symbol='triangle-down',
                    size=12,
                    color='red',
                    line=dict(width=2, color='darkred')
                ),
                name='Short Entry',
                hovertemplate='<b>Short Entry</b><br>Time: %{x}<br>Price: %{y}<extra></extra>'
            ),
            row=1, col=1
        )
    
    return fig

# ─── ENHANCED ANALYSIS SECTION ─────────────────────────────────────
def display_enhanced_analysis():
    """Enhanced analysis section with trade entries and backtesting"""
    
    if st.session_state.candles.empty:
        return
    
    # Expandable sections for advanced features
    with st.expander("🎯 Trade Entry Detection & Backtesting", expanded=False):
        st.subheader("Trade Parameters")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.write("**Entry Conditions**")
            rsi_low = st.slider("RSI Low Threshold", 20, 50, 30)
            rsi_high = st.slider("RSI High Threshold", 50, 80, 70)
            tick_req = st.slider("Required Ticks", 2, 5, 3)
            lookback_period = st.slider("Lookback Period", 5, 20, 10)
        
        with col2:
            st.write("**Risk Management**")
            target = st.slider("Target %", 0.5, 5.0, 2.0) / 100
            stop_loss = st.slider("Stop Loss %", 0.5, 3.0, 1.5) / 100
            duration = st.slider("Max Hold Duration (bars)", 10, 100, 50)
        
        with col3:
            st.write("**Filters**")
            use_volume = st.checkbox("Use Volume Filter", True)
            volume_threshold = st.slider("Volume Multiplier", 1.2, 3.0, 1.5)
            adx_threshold = st.slider("ADX Threshold", 15, 35, 25)
            trend_filter = st.checkbox("Use Trend Filter", True)
        
        # Trade detection parameters
        trade_params = {
            'rsi_low': rsi_low,
            'rsi_high': rsi_high,
            'tick_req': tick_req,
            'lookback_period': lookback_period,
            'target': target,
            'stop_loss': stop_loss,
            'duration': duration,
            'use_volume': use_volume,
            'volume_threshold': volume_threshold,
            'adx_threshold': adx_threshold,
            'trend_filter': trend_filter
        }
        
        if st.button("🔍 Find Trade Entries", type="secondary", key="find_trades_btn"):
            with st.spinner("Detecting trade entries..."):
                trades = find_entries(st.session_state.candles, trade_params)
                st.session_state.trades = trades
            
            if trades:
                st.success(f"✅ Found {len(trades)} potential trade entries!")
                
                # Run backtest
                with st.spinner("Running backtest..."):
                    backtest_results, win_rate = backtest(st.session_state.candles, trades, trade_params)
                    st.session_state.backtest_results = backtest_results
                    st.session_state.win_rate = win_rate
                
                # Display backtest summary
                col1, col2, col3, col4 = st.columns(4)
                with col1:
                    st.metric("Total Trades", len(trades))
                with col2:
                    st.metric("Win Rate", f"{win_rate:.1%}")
                with col3:
                    wins = sum(1 for r in backtest_results if r['result'] == 'win')
                    st.metric("Wins", wins)
                with col4:
                    losses = len(backtest_results) - wins
                    st.metric("Losses", losses)
                
            else:
                st.warning("No trade entries found with current parameters.")
    
    # AI Analysis Insights
    with st.expander("🤖 AI Analysis Insights", expanded=True):
        if st.session_state.gemini_trend and st.session_state.code_trend:
            col1, col2 = st.columns(2)
            
            with col1:
                st.write("**🤖 Gemini AI Analysis:**")
                trend_color = {"uptrend": "🟢", "downtrend": "🔴", "sideways": "🟡"}
                st.write(f"{trend_color.get(st.session_state.gemini_trend, '⚪')} **{st.session_state.gemini_trend.upper()}**")
                if st.session_state.gemini_explanation:
                    st.write(f"*{st.session_state.gemini_explanation}*")
            
            with col2:
                st.write("**📊 Code Logic Analysis:**")
                st.write(f"{trend_color.get(st.session_state.code_trend, '⚪')} **{st.session_state.code_trend.upper()}**")
                
                # Analysis agreement
                agreement = st.session_state.gemini_trend == st.session_state.code_trend
                if agreement:
                    st.success("✅ Both analyses agree - Higher confidence!")
                else:
                    st.warning("⚠️ Analyses disagree - Consider manual review")
        else:
            st.info("Run AI analysis to see insights here.")

# ─── UPDATE THE MAIN DISPLAY FUNCTION ─────────────────────────────
def display_analysis_results():
    """Updated display function with enhanced features"""
    
    # AI Analysis Comparison Section (existing code remains the same)
    if st.session_state.gemini_trend or st.session_state.code_trend:
        st.subheader("🧠 AI vs Code Analysis Comparison")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            if st.session_state.gemini_trend:
                trend_emoji = {"uptrend": "📈", "downtrend": "📉", "sideways": "➡️"}
                st.metric(
                    "🤖 Gemini AI Prediction", 
                    st.session_state.gemini_trend.upper(),
                    delta=trend_emoji.get(st.session_state.gemini_trend, "")
                )
                if st.session_state.gemini_explanation:
                    st.caption(f"💭 {st.session_state.gemini_explanation}")
        
        with col2:
            if st.session_state.code_trend:
                trend_emoji = {"uptrend": "📈", "downtrend": "📉", "sideways": "➡️"}
                st.metric(
                    "📊 Code Logic Result", 
                    st.session_state.code_trend.upper(),
                    delta=trend_emoji.get(st.session_state.code_trend, "")
                )
        
        with col3:
            if st.session_state.gemini_trend and st.session_state.code_trend:
                match = st.session_state.gemini_trend == st.session_state.code_trend
                st.metric(
                    "🎯 Analysis Match", 
                    "AGREE" if match else "DISAGREE",
                    delta="✅" if match else "❌"
                )
    
    # Manual AI Analysis Button
    col1, col2 = st.columns([3, 1])
    with col2:
        if st.button("🔄 Re-run AI Analysis"):
            if not st.session_state.candles.empty:
                with st.spinner("🤖 Re-analyzing with AI..."):
                    analyze_trends_comparison(
                        st.session_state.candles,
                        st.session_state.candles['time'].iloc[0],
                        st.session_state.candles['time'].iloc[-1]
                    )
                st.rerun()
    
    # Enhanced Analysis Section
    display_enhanced_analysis()
    
    # Display the chart with trade entries
    st.subheader("📈 Technical Analysis Chart")
    chart = plot_technical_chart(
        st.session_state.candles,
        gemini_trend=st.session_state.gemini_trend,
        gemini_explanation=st.session_state.gemini_explanation,
        code_trend=st.session_state.code_trend
    )
    
    # Add trade entries to chart if they exist
    if hasattr(st.session_state, 'trades') and st.session_state.trades:
        chart = add_trade_entries_to_chart(chart, st.session_state.candles, st.session_state.trades)
    
    st.plotly_chart(chart, use_container_width=True)
    
    # Display trade results table if available
    if hasattr(st.session_state, 'backtest_results') and st.session_state.backtest_results:
        st.subheader("📊 Trade Results")
        results_df = pd.DataFrame(st.session_state.backtest_results)
        st.dataframe(results_df, use_container_width=True)
# ─── ERROR HANDLING & RATE LIMITING ─────────────────────────────────
import functools
import time
from typing import Optional, Tuple, Any

def rate_limit_gemini(max_calls_per_minute: int = 15):
    """Decorator to rate limit Gemini API calls"""
    def decorator(func):
        last_called = []
        
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            now = time.time()
            # Remove calls older than 1 minute
            last_called[:] = [call_time for call_time in last_called if now - call_time < 60]
            
            if len(last_called) >= max_calls_per_minute:
                wait_time = 60 - (now - last_called[0])
                if wait_time > 0:
                    st.warning(f"⏱️ Rate limit reached. Waiting {wait_time:.1f} seconds...")
                    time.sleep(wait_time)
            
            last_called.append(now)
            return func(*args, **kwargs)
        
        return wrapper
    return decorator

@rate_limit_gemini(max_calls_per_minute=15)
def analyze_market_with_gemini_safe(df):
    """Rate-limited and error-safe version of Gemini analysis"""
    return analyze_market_with_gemini(df)

# ─── ENHANCED GEMINI ANALYSIS WITH FALLBACKS ─────────────────────────
def robust_gemini_analysis(df, max_retries: int = 3) -> Tuple[str, str]:
    """
    Robust Gemini analysis with retries and fallbacks
    """
    for attempt in range(max_retries):
        try:
            # Check data quality first
            if df.empty or len(df) < 10:
                return "sideways", "Insufficient data for analysis"
            
            # Check for required columns
            required_cols = ['close', 'high', 'low', 'volume', 'time']
            missing_cols = [col for col in required_cols if col not in df.columns]
            if missing_cols:
                return "sideways", f"Missing required columns: {missing_cols}"
            
            # Check for data validity
            if df['close'].isnull().all() or df['close'].eq(0).all():
                return "sideways", "Invalid price data detected"
            
            # Attempt Gemini analysis with rate limiting
            result = analyze_market_with_gemini_safe(df)
            
            # Validate result
            if result[0] not in ['uptrend', 'downtrend', 'sideways']:
                if attempt < max_retries - 1:
                    st.warning(f"🔄 Invalid AI response (attempt {attempt + 1}). Retrying...")
                    time.sleep(2)  # Brief pause before retry
                    continue
                else:
                    return "sideways", "AI returned invalid trend classification"
            
            return result
            
        except Exception as e:
            error_msg = str(e).lower()
            
            # Handle specific API errors
            if "quota" in error_msg or "rate limit" in error_msg:
                wait_time = min(60 * (attempt + 1), 300)  # Progressive backoff, max 5 min
                st.warning(f"⏰ API rate limit hit. Waiting {wait_time} seconds before retry...")
                time.sleep(wait_time)
                continue
                
            elif "api key" in error_msg or "authentication" in error_msg:
                return "sideways", "❌ API authentication failed. Check your Gemini API key."
                
            elif "network" in error_msg or "connection" in error_msg:
                if attempt < max_retries - 1:
                    st.warning(f"🌐 Network error (attempt {attempt + 1}). Retrying in 5 seconds...")
                    time.sleep(5)
                    continue
                else:
                    return "sideways", "Network connection failed after multiple attempts"
            
            # Generic error handling
            if attempt < max_retries - 1:
                st.warning(f"⚠️ AI analysis failed (attempt {attempt + 1}): {str(e)[:100]}... Retrying...")
                time.sleep(2)
                continue
            else:
                return "sideways", f"AI analysis failed: {str(e)[:100]}"
    
    return "sideways", "All retry attempts exhausted"

# ─── DATA VALIDATION & SANITIZATION ─────────────────────────────────
def validate_and_clean_data(df: pd.DataFrame) -> Tuple[pd.DataFrame, list]:
    """
    Validate and clean market data, return cleaned df and list of issues found
    """
    issues = []
    
    if df.empty:
        return df, ["DataFrame is empty"]
    
    # Check for required columns
    required_cols = ['time', 'open', 'high', 'low', 'close', 'volume']
    missing_cols = [col for col in required_cols if col not in df.columns]
    if missing_cols:
        issues.append(f"Missing columns: {missing_cols}")
        return df, issues
    
    # Check for data types
    numeric_cols = ['open', 'high', 'low', 'close', 'volume']
    for col in numeric_cols:
        if not pd.api.types.is_numeric_dtype(df[col]):
            try:
                df[col] = pd.to_numeric(df[col], errors='coerce')
                issues.append(f"Converted {col} to numeric (some values may be NaN)")
            except:
                issues.append(f"Failed to convert {col} to numeric")
    
    # Check for invalid price data
    price_cols = ['open', 'high', 'low', 'close']
    for col in price_cols:
        invalid_count = (df[col] <= 0).sum()
        if invalid_count > 0:
            issues.append(f"{col} has {invalid_count} invalid (<=0) values")
            df = df[df[col] > 0]  # Remove invalid rows
    
    # Check OHLC logic
    ohlc_issues = (
        (df['high'] < df['low']) | 
        (df['high'] < df['open']) | 
        (df['high'] < df['close']) |
        (df['low'] > df['open']) | 
        (df['low'] > df['close'])
    ).sum()
    
    if ohlc_issues > 0:
        issues.append(f"Found {ohlc_issues} candles with invalid OHLC relationships")
        # Fix by setting high = max(o,h,l,c) and low = min(o,h,l,c)
        df['high'] = df[['open', 'high', 'low', 'close']].max(axis=1)
        df['low'] = df[['open', 'high', 'low', 'close']].min(axis=1)
    
    # Check for duplicate timestamps
    duplicate_times = df.duplicated(subset=['time']).sum()
    if duplicate_times > 0:
        issues.append(f"Found {duplicate_times} duplicate timestamps")
        df = df.drop_duplicates(subset=['time'], keep='first')
    
    # Check for time gaps (basic)
    if len(df) > 1:
        time_diffs = df['time'].diff().dropna()
        if len(time_diffs.unique()) > 10:  # More than 10 different intervals suggests irregular data
            issues.append("Irregular time intervals detected")
    
    return df.reset_index(drop=True), issues

# ─── ENHANCED ANALYSIS WITH VALIDATION ─────────────────────────────
def analyze_trends_comparison_safe(df, start_time, end_time):
    """
    Safe version of trend analysis with comprehensive error handling
    """
    try:
        # Validate and clean data first
        cleaned_df, data_issues = validate_and_clean_data(df)
        
        if data_issues:
            with st.expander("⚠️ Data Quality Issues Detected", expanded=False):
                for issue in data_issues:
                    st.warning(f"• {issue}")
        
        if cleaned_df.empty:
            st.error("❌ No valid data available for analysis after cleaning")
            return None, None, None, None
        
        # Get code logic analysis (more reliable, run first)
        try:
            code_trend = classify_market_regime(cleaned_df, start_time, end_time)
        except Exception as e:
            st.warning(f"Code logic analysis failed: {str(e)[:100]}")
            code_trend = "sideways"
        
        # Get Gemini AI analysis with robust error handling
        try:
            gemini_trend, gemini_explanation = robust_gemini_analysis(cleaned_df)
        except Exception as e:
            st.error(f"❌ Gemini AI analysis completely failed: {str(e)[:100]}")
            gemini_trend, gemini_explanation = "sideways", "AI analysis unavailable"
        
        # Store results
        st.session_state.gemini_trend = gemini_trend
        st.session_state.gemini_explanation = gemini_explanation
        st.session_state.code_trend = code_trend
        st.session_state.candles = cleaned_df  # Use cleaned data
        
        return gemini_trend, gemini_explanation, code_trend, gemini_trend == code_trend
        
    except Exception as e:
        st.error(f"❌ Critical error in trend analysis: {str(e)}")
        return "sideways", f"Analysis failed: {str(e)[:100]}", "sideways", True

# ─── FALLBACK ANALYSIS DISPLAY ─────────────────────────────────────
def display_analysis_with_fallbacks():
    """Enhanced analysis display with graceful fallbacks"""
    
    if st.session_state.candles.empty:
        st.warning("📊 No data available for analysis")
        return
    
    # Check API connectivity
    api_status = "🟢 Connected" if st.session_state.api_connected else "🔴 Disconnected"
    
    # Display system status
    with st.expander("🔍 System Status", expanded=False):
        col1, col2, col3 = st.columns(3)
        with col1:
            st.write(f"**API Status:** {api_status}")
        with col2:
            st.write(f"**Data Points:** {len(st.session_state.candles)}")
        with col3:
            gemini_status = "🟢 Available" if st.session_state.gemini_trend else "🟡 Pending"
            st.write(f"**AI Analysis:** {gemini_status}")
    
    # Main analysis display with fallbacks
    try:
        display_analysis_results()
    except Exception as e:
        st.error(f"❌ Display error: {str(e)[:100]}")
        
        # Fallback: Basic chart without AI features
        st.subheader("📈 Basic Chart (Fallback Mode)")
        try:
            basic_chart = plot_technical_chart(st.session_state.candles)
            st.plotly_chart(basic_chart, use_container_width=True)
        except Exception as chart_error:
            st.error(f"❌ Chart display failed: {str(chart_error)[:100]}")

# ─── UPDATE MAIN FUNCTION WITH SAFE ANALYSIS ─────────────────────
def main():

    st.title("🚀 Smart Trading Dashboard with AI Analysis")
    
    # Add error boundary
    try:
        # Sidebar for API connection
        with st.sidebar:
            st.header("🔌 API Connection")
            if not st.session_state.api_connected:
                if st.button("Connect to Angel One API", key="connect_api_btn"):
                    connect_to_api()
            else:
                st.success("✅ API Connected")
                if st.button("Disconnect", key="disconnect_api_btn"):
                    st.session_state.api_connected = False
                    st.session_state.smartapi = None
                    st.rerun()
        
        if not st.session_state.api_connected:
            st.warning("Please connect to API first using the sidebar.")
            return
        
        # Main interface
        col1, col2 = st.columns([2, 1])
        
        with col1:
            st.subheader("📊 Symbol & Timeframe")
            symbol_input = st.text_input(
                "Enter Symbol (e.g., RELIANCE, TCS):", 
                value="RELIANCE",
                key="symbol_input_field"
            )
            
            # Enhanced date-time selection
            date_col1, date_col2 = st.columns(2)
            with date_col1:
                from_date = st.date_input(
                    "From Date",
                    value=datetime.now().date() - timedelta(days=1),
                    key="from_date_picker"
                )
                from_time = st.time_input(
                    "From Time",
                    value=datetime.strptime('09:15', '%H:%M').time(),
                    key="from_time_picker"
                )
            
            with date_col2:
                to_date = st.date_input(
                    "To Date",
                    value=datetime.now().date(),
                    key="to_date_picker"
                )
                to_time = st.time_input(
                    "To Time",
                    value=datetime.strptime('15:30', '%H:%M').time(),
                    key="to_time_picker"
                )
        
        with col2:
            st.subheader("🎛️ Settings")
            interval = st.selectbox("Interval", ["ONE_MINUTE", "FIVE_MINUTE", "FIFTEEN_MINUTE", "ONE_HOUR"], index=1)
            auto_analyze = st.checkbox("Auto AI Analysis", value=True, help="Automatically run AI analysis when chart loads")
        
        # Fetch and analyze button
        if st.button("🔍 Fetch Data & Analyze", type="primary", key="fetch_analyze_btn"):
            with st.spinner("Fetching symbol information..."):
                symbol_info = get_symbol_token(st.session_state.exchange, symbol_input)
                
            if not symbol_info:
                st.error(f"Symbol '{symbol_input}' not found. Please check the symbol name.")
                return
                
            st.session_state.symbol_info = symbol_info
            st.session_state.symbol_token = symbol_info['symboltoken']
            
            # Fetch candle data
            with st.spinner("Fetching candle data..."):
                from_dt = datetime.combine(from_date, datetime.min.time())
                to_dt = datetime.combine(to_date, datetime.max.time())
                
                raw_candles = fetch_candles(
                    st.session_state.exchange, 
                    st.session_state.symbol_token, 
                    from_dt, to_dt, interval
                )
            
            if raw_candles.empty:
                st.error("No candle data received. Please check date range and symbol.")
                return
            
            # Calculate indicators with error handling
            try:
                with st.spinner("Calculating technical indicators..."):
                    st.session_state.candles = calculate_indicators(raw_candles)
            except Exception as e:
                st.error(f"❌ Indicator calculation failed: {str(e)[:100]}")
                st.session_state.candles = raw_candles  # Use raw data as fallback
            
            # Run safe trend analysis comparison
            if auto_analyze:
                with st.spinner("🤖 Running AI analysis and comparing with code logic..."):
                    analyze_trends_comparison_safe(
                        st.session_state.candles, 
                        from_dt, 
                        to_dt
                    )
            
            st.success(f"✅ Data loaded! {len(st.session_state.candles)} candles fetched.")
        
        # Display results with fallbacks
        if not st.session_state.candles.empty:
            display_analysis_with_fallbacks()
            
    except Exception as e:
        st.error(f"❌ Critical application error: {str(e)}")
        st.info("💡 Try refreshing the page or reconnecting to the API.")

if __name__ == "__main__":
    main()