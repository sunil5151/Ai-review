import pandas as pd
import streamlit as st
from typing import Tuple, List

def validate_and_clean_data(df: pd.DataFrame) -> Tuple[pd.DataFrame, List[str]]:
    """Validate and clean market data"""
    issues = []
    
    if df.empty:
        return df, ["DataFrame is empty"]
    
    # Check required columns
    required_cols = ['time', 'open', 'high', 'low', 'close', 'volume']
    missing_cols = [col for col in required_cols if col not in df.columns]
    if missing_cols:
        issues.append(f"Missing columns: {missing_cols}")
        return df, issues
    
    # Convert numeric columns
    numeric_cols = ['open', 'high', 'low', 'close', 'volume']
    for col in numeric_cols:
        if not pd.api.types.is_numeric_dtype(df[col]):
            try:
                df[col] = pd.to_numeric(df[col], errors='coerce')
                issues.append(f"Converted {col} to numeric")
            except:
                issues.append(f"Failed to convert {col} to numeric")
    
    # Remove invalid prices
    price_cols = ['open', 'high', 'low', 'close']
    for col in price_cols:
        invalid_count = (df[col] <= 0).sum()
        if invalid_count > 0:
            issues.append(f"{col} has {invalid_count} invalid values")
            df = df[df[col] > 0]
    
    # Fix OHLC relationships
    ohlc_issues = (
        (df['high'] < df['low']) | 
        (df['high'] < df['open']) | 
        (df['high'] < df['close']) |
        (df['low'] > df['open']) | 
        (df['low'] > df['close'])
    ).sum()
    
    if ohlc_issues > 0:
        issues.append(f"Fixed {ohlc_issues} invalid OHLC relationships")
        df['high'] = df[['open', 'high', 'low', 'close']].max(axis=1)
        df['low'] = df[['open', 'high', 'low', 'close']].min(axis=1)
    
    # Remove duplicates
    duplicates = df.duplicated(subset=['time']).sum()
    if duplicates > 0:
        issues.append(f"Removed {duplicates} duplicate timestamps")
        df = df.drop_duplicates(subset=['time'], keep='first')
    
    return df.reset_index(drop=True), issues