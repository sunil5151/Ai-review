import yfinance as yf
import pandas as pd

def fetch_and_save(ticker, filename):
    # 1. Download ~60 days of history
    df = yf.download(ticker, period="60d", auto_adjust=False)

    # 2. Derived columns
    df["Open-High"]   = df["Open"] - df["High"]
    df["Open-Low"]    = df["Open"] - df["Low"]
    df["Open-Close"]  = df["Open"] - df["Close"]

    # 3. Simple Moving Averages
    df["SMA_5"]  = df["Close"].rolling(window=5).mean()
    df["SMA_20"] = df["Close"].rolling(window=20).mean()

    # 4. RSI_14
    delta    = df["Close"].diff()
    gain     = delta.where(delta > 0, 0)
    loss     = -delta.where(delta < 0, 0)
    avg_gain = gain.rolling(window=14).mean()
    avg_loss = loss.rolling(window=14).mean()
    rs       = avg_gain / avg_loss
    df["RSI_14"] = 100 - (100 / (1 + rs))

    # 5. MACD & Signal line
    ema12        = df["Close"].ewm(span=12, adjust=False).mean()
    ema26        = df["Close"].ewm(span=26, adjust=False).mean()
    df["MACD"]   = ema12 - ema26
    df["Signal"] = df["MACD"].ewm(span=9, adjust=False).mean()

    # 6. Volume SMA_5
    df["Vol_SMA_5"] = df["Volume"].rolling(window=5).mean()

    # 7. Trim to last 21 trading days
    df21 = df.tail(21)

    # 8. Save to Excel
    df21.to_excel(filename, index=True)
    print(f"→ Saved {ticker} 21‑day report to {filename}")

if __name__ == "_main_":
    # Make sure you have yfinance, pandas, openpyxl installed:
    # pip install yfinance pandas openpyxl

    reports = [
        ("CBI.NS", "centralbank_21d.xlsx"),
        ("MAHABANK.NS", "mahabank_21d.xlsx"),
    ]

    for ticker, fname in reports:
        fetch_and_save(ticker, fname)
