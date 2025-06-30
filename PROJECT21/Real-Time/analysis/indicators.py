import pandas as pd
import numpy as np

def calculate_indicators(df):
    """Calculate all technical indicators"""
    if df.empty:
        return df
        
    # EMA calculations
    df['ema12'] = df.close.ewm(span=12, adjust=False).mean()
    df['ema26'] = df.close.ewm(span=26, adjust=False).mean()
    df['ema50'] = df.close.ewm(span=50, adjust=False).mean()
    df['ema200'] = df.close.ewm(span=200, adjust=False).mean()
    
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
    
    df['dx'] = 100 * abs(df['plus_di'] - df['minus_di']) / (df['plus_di'] + df['minus_di'])
    df['adx'] = df['dx'].rolling(window=14).mean()
    df['trend'] = 'sideways'  # Default trend
    df.loc[df['ema12'] > df['ema26'], 'trend'] = 'uptrend'
    df.loc[df['ema12'] < df['ema26'], 'trend'] = 'downtrend'
    
    # Add EMA trend (longer-term trend)
    df['ema_trend'] = 'sideways'  # Default trend
    df.loc[df['ema50'] > df['ema200'], 'ema_trend'] = 'uptrend'
    df.loc[df['ema50'] < df['ema200'], 'ema_trend'] = 'downtrend'
    
    # Clean up temporary columns
    df.drop(columns=['high_low_diff', 'high_prev_close_diff', 'low_prev_close_diff', 'tr', 'plus_dm', 'minus_dm', 'dx'], 
            inplace=True, errors='ignore')
    
    return df