import numpy as np
import pandas as pd
import streamlit as st
from datetime import datetime
def classify_market_regime(df: pd.DataFrame,
    start_time: datetime,
    end_time: datetime,
    pct_slope_thresh: float = 0.002,
    r2_min: float = 0.3,
    adx_thresh: float = 25.0,
    smooth_window: int = 50) -> str:
    """Classify market regime using price action and technical indicators"""
    
    mask = (df['time'] >= start_time) & (df['time'] <= end_time)
    data_window = df.loc[mask].copy()
    
    if len(data_window) < 10:
        return "sideways"
    
    # Calculate smoothed price
    smooth_col = f'ema{smooth_window}'
    if smooth_col not in data_window.columns:
        data_window[smooth_col] = data_window['close'].ewm(span=smooth_window, adjust=False).mean()
    
    # Linear regression on smoothed price
    time_deltas = (data_window['time'] - data_window['time'].iloc[0]).dt.total_seconds()
    X = time_deltas.values
    y_smooth = data_window[smooth_col].values

    try:
        valid_indices = ~np.isnan(y_smooth)
        X_valid = X[valid_indices]
        y_smooth_valid = y_smooth[valid_indices]

        A = np.vstack([X_valid, np.ones_like(X_valid)]).T
        m, c = np.linalg.lstsq(A, y_smooth_valid, rcond=None)[0]
    except:
        return "sideways"

    # Calculate R-squared and price movement
    y_fitted = m * X_valid + c
    ss_res = np.sum((y_smooth_valid - y_fitted)**2)
    ss_tot = np.sum((y_smooth_valid - y_smooth_valid.mean())**2)
    r2 = 1 - (ss_res / ss_tot) if ss_tot > 0 else 0
    pct_move = (y_fitted[-1] - y_fitted[0]) / y_fitted[0] if y_fitted[0] != 0 else 0
    
    # Get ADX values
    avg_adx = data_window['adx'].mean()
    avg_plus_di = data_window['plus_di'].mean()
    avg_minus_di = data_window['minus_di'].mean()
    
    # Determine trend
    if abs(pct_move) >= pct_slope_thresh and r2 >= r2_min:
        slope_trend = 'uptrend' if pct_move > 0 else 'downtrend'
        
        if avg_adx >= adx_thresh:
            if slope_trend == 'uptrend' and avg_plus_di > avg_minus_di:
                return 'uptrend'
            elif slope_trend == 'downtrend' and avg_minus_di > avg_plus_di:
                return 'downtrend'
        
        if abs(pct_move) >= pct_slope_thresh * 1.5:
            return slope_trend
            
    return 'sideways'