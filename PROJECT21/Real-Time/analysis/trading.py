import pandas as pd
import streamlit as st

def find_entries(df, params):
    """Find trade entry points based on parameters"""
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

def backtest(df, trades, params):
    """Run backtest on detected trades"""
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
            max_gain = ((window['high'].max() - entry_price) / entry_price) if entry_price != 0 else 0
            max_loss = ((entry_price - window['low'].min()) / entry_price) if entry_price != 0 else 0
        else:
            max_gain = ((entry_price - window['low'].min()) / entry_price) if entry_price != 0 else 0
            max_loss = ((window['high'].max() - entry_price) / entry_price) if entry_price != 0 else 0

        win = max_gain >= params['target'] and max_loss <= params['stop_loss']
        
        results.append({
            **t,
            'result': 'win' if win else 'loss',
            'max_gain': round(max_gain, 4),
            'max_loss': round(max_loss, 4)
        })
    
    win_rate = sum(r['result']=='win' for r in results)/len(results) if results else 0
    return results, win_rate