import yfinance as yf
import pandas as pd
import time
from datetime import datetime
import os

# Ticker symbol for NIFTY 50 (^NSEI)
TICKER = "^NSEI"

# Files to save stock data
CSV_FILE = "stock_data1.csv"

# Function to fetch stock data
def fetch_stock_data():
    try:
        # Download last 45 days of NIFTY data
        df = yf.download(TICKER, period="45d", interval="1d", auto_adjust=False)

        # Ensure we have the Close series
        close = df["Close"]

        # Calculate RSI (14-day) using Wilder’s EMA formula
        delta = close.diff()
        gain  = delta.clip(lower=0)
        loss  = -delta.clip(upper=0)
        avg_gain = gain.ewm(alpha=1/14, min_periods=14, adjust=False).mean()
        avg_loss = loss.ewm(alpha=1/14, min_periods=14, adjust=False).mean()
        rs = avg_gain / avg_loss
        df["RSI_14"] = 100 - (100 / (1 + rs))

        # Calculate MACD & Signal
        ema12 = close.ewm(span=12, adjust=False).mean()
        ema26 = close.ewm(span=26, adjust=False).mean()
        df["MACD_Line"] = ema12 - ema26
        df["Signal_Line"] = df["MACD_Line"].ewm(span=9, adjust=False).mean()

        # Calculate Simple Moving Averages (SMA)
        df["SMA_5"] = close.rolling(window=5).mean()
        df["SMA_20"] = close.rolling(window=20).mean()

        # Calculate Bollinger Bands
        sma20 = close.rolling(window=20).mean()
        std20 = close.rolling(window=20).std()
        df["BB_High"] = sma20 + 2 * std20
        df["BB_Low"] = sma20 - 2 * std20

        # Format the data for export
        out = df[["Open", "High", "Low", "Close", "SMA_5", "SMA_20", "RSI_14",
                  "MACD_Line", "Signal_Line", "BB_High", "BB_Low"]].reset_index()

        # Add two dates:
        # 'Date' from trading data (YYYY-MM-DD)
        # 'Timestamp' when data was fetched
        out["Date"] = out["Date"].dt.strftime("%Y-%m-%d")
        out["Timestamp"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        # Return only the latest row (most recent date)
        latest = out.tail(1)

        return latest
    except Exception as e:
        print(f"[{datetime.now()}] Error fetching stock data:", e)
        return None

# Function to save data to CSV
def save_to_csv(row, file_path):
    df = pd.DataFrame(row)
    try:
        # Append to file if it exists
        df.to_csv(file_path, mode='a', header=not os.path.isfile(file_path), index=False)
    except Exception as e:
        print(f"[{datetime.now()}] Error saving to CSV:", e)

# Main loop to fetch and store data
def main():
    while True:
        # Fetch the most recent stock data
        latest_row = fetch_stock_data()

        if latest_row is not None:
            # Save the data to CSV
            save_to_csv(latest_row, CSV_FILE)
            print(f"[{datetime.now()}] Data saved:\n", latest_row)
        else:
            print(f"[{datetime.now()}] No data fetched.")

        # Wait for 45 seconds
        time.sleep(45)

if __name__ == "__main__":
    main()
