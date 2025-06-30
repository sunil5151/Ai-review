"""
Functions to fetch global and Indian market indices.
"""
import yfinance as yf
import pandas as pd
import requests
from utils.config import GLOBAL_INDICES, INDIAN_INDICES, ANGEL_ONE_API_KEY

def fetch_global_indices():
    """
    Fetch global market indices using yfinance.
    
    Returns:
        DataFrame: Contains index name, current value, and percent change.
    """
    try:
        data = []
        for index in GLOBAL_INDICES:
            ticker = yf.Ticker(index)
            info = ticker.info
            history = ticker.history(period="2d")
            
            if not history.empty:
                current = history['Close'].iloc[-1]
                previous = history['Close'].iloc[-2]
                change_pct = ((current - previous) / previous) * 100
                
                data.append({
                    'Index': info.get('shortName', index),
                    'Value': current,
                    'Change (%)': change_pct
                })
        
        return pd.DataFrame(data)
    except Exception as e:
        print(f"Error fetching global indices: {e}")
        return pd.DataFrame(columns=['Index', 'Value', 'Change (%)'])

def fetch_indian_indices():
    """
    Fetch Indian market indices using yfinance (fallback) or Angel One API.
    
    Returns:
        DataFrame: Contains index name, current value, and percent change.
    """
    # For now, we'll use yfinance as a fallback since Angel One API integration
    # would require account setup and authentication
    try:
        data = []
        for index in INDIAN_INDICES:
            ticker = yf.Ticker(index)
            info = ticker.info
            history = ticker.history(period="2d")
            
            if not history.empty:
                current = history['Close'].iloc[-1]
                previous = history['Close'].iloc[-2]
                change_pct = ((current - previous) / previous) * 100
                
                # Map the index symbols to more readable names
                index_name = index
                if index == "^NSEI":
                    index_name = "NIFTY 50"
                elif index == "^NSEBANK":
                    index_name = "BANK NIFTY"
                
                data.append({
                    'Index': index_name,
                    'Value': current,
                    'Change (%)': change_pct
                })
        
        return pd.DataFrame(data)
    except Exception as e:
        print(f"Error fetching Indian indices: {e}")
        return pd.DataFrame(columns=['Index', 'Value', 'Change (%)'])

def get_all_indices():
    """
    Fetch both global and Indian indices and combine them.
    
    Returns:
        DataFrame: Combined dataframe of all indices.
    """
    global_df = fetch_global_indices()
    indian_df = fetch_indian_indices()
    
    # Add a region column to distinguish between global and Indian indices
    if not global_df.empty:
        global_df['Region'] = 'Global'
    if not indian_df.empty:
        indian_df['Region'] = 'India'
    
    # Combine the dataframes
    combined_df = pd.concat([global_df, indian_df], ignore_index=True)
    return combined_df