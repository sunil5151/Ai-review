import yfinance as yf
import pandas as pd
import numpy as np

# 1. Fetch data
ticker = yf.Ticker("HDFCBANK.NS")
# 30d to ensure enough data for 20-day SMA, 26-day EMA, etc.
df = ticker.history(period="30d")  

# Drop any days without a close (weekends/holidays)
df = df[df['Close'].notnull()]

# 2. Calculate Indicators

# 2.1 Simple Moving Averages
#  - 5-day SMA
df['SMA_5'] = df['Close'].rolling(window=5).mean()
#  - 20-day SMA
df['SMA_20'] = df['Close'].rolling(window=20).mean()

# 2.2 RSI (14-period)
delta = df['Close'].diff()
gain = delta.where(delta > 0, 0)
loss = -delta.where(delta < 0, 0)
avg_gain = gain.rolling(window=14).mean()
avg_loss = loss.rolling(window=14).mean()
rs = avg_gain / avg_loss
df['RSI_14'] = 100 - (100 / (1 + rs))

# 2.3 MACD (12,26,9)
ema_12 = df['Close'].ewm(span=12, adjust=False).mean()
ema_26 = df['Close'].ewm(span=26, adjust=False).mean()
df['MACD_Line'] = ema_12 - ema_26
df['MACD_Signal'] = df['MACD_Line'].ewm(span=9, adjust=False).mean()
df['MACD_Hist'] = df['MACD_Line'] - df['MACD_Signal']

# 2.4 Volume signal
#  - 10-day average volume
df['Vol_Avg_10'] = df['Volume'].rolling(window=10).mean()
#  - Flag when today's volume > 10-day avg
df['Vol_Signal'] = np.where(df['Volume'] > df['Vol_Avg_10'], 'High', 'Normal')

# 2.5 Support & Resistance
#  - Recent 20-day low = support
df['Support_20'] = df['Low'].rolling(window=20).min()
#  - Recent 20-day high = resistance
df['Resistance_20'] = df['High'].rolling(window=20).max()

# 2.6 Placeholder for News Sentiment
# You can compute a sentiment score elsewhere and insert here:
df['News_Sentiment'] = np.nan  # e.g., +1, 0, or -1

# 3. Select the latest row
today = df.index[-1]
row = df.loc[today]

# 4. Determine a simple recommendation
#    All bullish = Buy; mixed = Hold; bearish = Sell
bullish_count = 0
# Price above both SMAs
if row['Close'] > row['SMA_5'] and row['Close'] > row['SMA_20']:
    bullish_count += 1
# RSI not overbought
if row['RSI_14'] < 70:
    bullish_count += 1
# MACD bullish
if row['MACD_Line'] > row['MACD_Signal']:
    bullish_count += 1
# Volume strong
if row['Vol_Signal'] == 'High':
    bullish_count += 1
# Price above support but below resistance
if row['Close'] > row['Support_20'] and row['Close'] < row['Resistance_20']:
    bullish_count += 1

if bullish_count >= 4:
    recommendation = "BUY (high-probability signal)"
elif bullish_count >= 2:
    recommendation = "HOLD (mixed signals)"
else:
    recommendation = "SELL / WAIT (bearish or weak signals)"

# 5. Write to output.txt
with open("output.txt", "w") as f:
    f.write(f"HDFC Bank indicators for {today.date()}:\n\n")
    f.write(f"Close Price:       {row['Close']:.2f}\n")
    f.write(f"5-day SMA:         {row['SMA_5']:.2f}\n")
    f.write(f"20-day SMA:        {row['SMA_20']:.2f}\n")
    f.write(f"RSI (14):          {row['RSI_14']:.2f}\n")
    f.write(f"MACD Line:         {row['MACD_Line']:.4f}\n")
    f.write(f"MACD Signal:       {row['MACD_Signal']:.4f}\n")
    f.write(f"MACD Histogram:    {row['MACD_Hist']:.4f}\n")
    f.write(f"Volume:            {int(row['Volume'])}\n")
    f.write(f"10-day Avg Vol:    {int(row['Vol_Avg_10'])}\n")
    f.write(f"Volume Signal:     {row['Vol_Signal']}\n")
    f.write(f"Support (20-day):  {row['Support_20']:.2f}\n")
    f.write(f"Resistance (20-day):{row['Resistance_20']:.2f}\n")
    f.write(f"News Sentiment:    {row['News_Sentiment']}\n\n")
    f.write(f"Recommendation:    {recommendation}\n")

print("✅ output.txt generated with today’s indicators and recommendation.")
