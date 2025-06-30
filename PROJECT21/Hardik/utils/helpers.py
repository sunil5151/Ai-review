"""
Helper functions for the Stock Market Dashboard.
"""
import pandas as pd
import datetime

def format_percentage(value):
    """Format a decimal value as a percentage with color."""
    if value > 0:
        return f"<span style='color:green'>+{value:.2f}%</span>"
    elif value < 0:
        return f"<span style='color:red'>{value:.2f}%</span>"
    else:
        return f"{value:.2f}%"

def format_currency(value, currency="$"):
    """Format a value as currency."""
    return f"{currency}{value:,.2f}"

def get_market_status():
    """Check if markets are currently open based on time."""
    now = datetime.datetime.now()
    weekday = now.weekday()
    
    # Simple check: Monday to Friday, 9:30 AM to 4:00 PM EST
    # This is a simplified version and doesn't account for holidays
    if weekday < 5:  # Monday to Friday
        # Convert current time to EST
        hour = now.hour
        minute = now.minute
        
        market_open = (hour > 9 or (hour == 9 and minute >= 30)) and hour < 16
        return "Open" if market_open else "Closed"
    else:
        return "Closed"

def truncate_text(text, max_length=100):
    """Truncate text to a maximum length."""
    if len(text) <= max_length:
        return text
    return text[:max_length] + "..."

def create_time_series_df(data_dict, time_period=7):
    """Create a time series DataFrame for plotting."""
    dates = pd.date_range(end=pd.Timestamp.now(), periods=time_period)
    df = pd.DataFrame(index=dates)
    
    for key, values in data_dict.items():
        df[key] = values
    
    return df