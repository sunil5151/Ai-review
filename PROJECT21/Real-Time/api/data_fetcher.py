import pandas as pd
import streamlit as st
from datetime import datetime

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
            st.error(f"Failed to fetch candle data. Response: {raw}")
            return pd.DataFrame()
    except Exception as e:
        st.error(f"Error fetching candles: {e}")
        return pd.DataFrame()