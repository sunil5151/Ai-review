import yfinance as yf
import pandas as pd

# 1) Download ~45 calendar days of Nifty-50 (to cover ~30 trading days)
df = yf.download("^NSEI", period="45d", interval="1d", auto_adjust=False)

# Ensure we have the Close series
close = df["Close"]

# 2) RSI (14-day) via standard Wilder’s EMA formula
delta = close.diff()
gain  = delta.clip(lower=0)
loss  = -delta.clip(upper=0)
avg_gain = gain.ewm(alpha=1/14, min_periods=14, adjust=False).mean()
avg_loss = loss.ewm(alpha=1/14, min_periods=14, adjust=False).mean()
rs = avg_gain / avg_loss
df["RSI_14"] = 100 - (100 / (1 + rs))

# 3) MACD & Signal (12-day EMA minus 26-day EMA, signal = 9-day EMA of MACD)
ema12 = close.ewm(span=12, adjust=False).mean()
ema26 = close.ewm(span=26, adjust=False).mean()
df["MACD_Line"]   = ema12 - ema26
df["Signal_Line"] = df["MACD_Line"].ewm(span=9, adjust=False).mean()

# 4) Simple Moving Averages
df["SMA_5"]  = close.rolling(window=5).mean()
df["SMA_20"] = close.rolling(window=20).mean()

# 5) Bollinger Bands (20-day SMA ± 2σ) as “another” indicator
sma20 = close.rolling(window=20).mean()
std20 = close.rolling(window=20).std()
df["BB_High"] = sma20 + 2 * std20
df["BB_Low"]  = sma20 - 2 * std20

# 6) Format & export last 30 trading days
out = (
    df[["Open","High","Low","Close","SMA_5","SMA_20","RSI_14",
        "MACD_Line","Signal_Line","BB_High","BB_Low"]]
    .reset_index()
)
out["Date"] = out["Date"].dt.strftime("%Y-%m-%d")
last_30 = out.tail(30)

# Save to CSV and print
last_30.to_csv("nifty_with_indicators.csv", index=False)
print(last_30)
