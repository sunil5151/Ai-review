# Import necessary libraries
import yfinance as yf
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from datetime import datetime

# If needed, install required packages:
# pip install yfinance pandas numpy matplotlib

# Define ticker symbols and labels
tickers = {
    "Dow Jones (^DJI)": "^DJI",
    "Nasdaq (^IXIC)": "^IXIC",
    "Dollar Index (DX-Y.NYB)": "DX-Y.NYB",
    "USD/INR": "USDINR=X",
    "Crude Oil (CL=F)": "CL=F",
    "US 10Y Treasury (^TNX)": "^TNX",
    "Sensex (^BSESN)": "^BSESN"
}

# Dictionary to hold fetched data
data = {}

# Fetch historical data for the last 15 days (to cover 14 trading days)
for name, symbol in tickers.items():
    try:
        ticker = yf.Ticker(symbol)
        df = ticker.history(period="15d", interval="1d")
        data[name] = df
        print(f"Fetched data for {name}")
    except Exception as e:
        print(f"Error fetching {name}: {e}")
        data[name] = None

# Save fetched data to output.txt with timestamp
with open("output.txt", "w") as f:
    f.write(f"Data fetched on {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
    for name, df in data.items():
        f.write(f"=== {name} ===\n")
        if df is not None and not df.empty:
            f.write(df.to_string())
            f.write("\n\n")
        else:
            f.write("No data fetched.\n\n")

# Plot line charts for each of the fetched datasets
for name, df in data.items():
    if df is None or df.empty:
        continue
    plt.figure(figsize=(10, 6))
    plt.plot(df.index, df['Close'], label='Close Price')
    plt.title(f"{name} - Last 14 Days")
    plt.xlabel("Date")
    plt.ylabel("Price")
    plt.xticks(rotation=45)
    plt.grid(True)
    plt.legend()
    # Save plot as PNG image
    img_filename = name.replace(" ", "_").replace("/", "_").replace("^","").replace("(","").replace(")","") + ".png"
    plt.savefig(img_filename)
    plt.close()

# Perform RSI and MACD analysis on Sensex data
sensex = data.get("Sensex (^BSESN)")
if sensex is not None and not sensex.empty:
    # Calculate daily price change
    delta = sensex['Close'].diff()

    # Calculate gains and losses
    gain = delta.where(delta > 0, 0.0)
    loss = -delta.where(delta < 0, 0.0)

    # Calculate average gain and loss
    avg_gain = gain.rolling(window=14, min_periods=14).mean()
    avg_loss = loss.rolling(window=14, min_periods=14).mean()

    # Compute RSI
    rs = avg_gain / avg_loss
    rsi = 100 - (100 / (1 + rs))
    sensex['RSI'] = rsi

    # Compute MACD (using 12-day EMA and 26-day EMA)
    exp12 = sensex['Close'].ewm(span=12, adjust=False).mean()
    exp26 = sensex['Close'].ewm(span=26, adjust=False).mean()
    macd = exp12 - exp26
    signal = macd.ewm(span=9, adjust=False).mean()
    sensex['MACD'] = macd
    sensex['MACD_Signal'] = signal

    # Append technical indicators to output file
    with open("output.txt", "a") as f:
        f.write("=== Sensex (BSESN) with RSI & MACD ===\n")
        f.write(sensex[['Close', 'Volume', 'RSI', 'MACD', 'MACD_Signal']].to_string())
        f.write("\n\n")

    # Plot Sensex Close Price
    plt.figure(figsize=(10, 6))
    plt.plot(sensex.index, sensex['Close'], label='Sensex Close')
    plt.title("Sensex Close Price - Last 14 Days")
    plt.xlabel("Date")
    plt.ylabel("Price")
    plt.xticks(rotation=45)
    plt.grid(True)
    plt.legend()
    plt.savefig("Sensex_Close.png")
    plt.close()

    # Plot Sensex RSI
    plt.figure(figsize=(10, 6))
    plt.plot(sensex.index, sensex['RSI'], label='RSI (14)', color='orange')
    plt.axhline(70, color='red', linestyle='--', linewidth=1)
    plt.axhline(30, color='green', linestyle='--', linewidth=1)
    plt.title("Sensex RSI (14-day)")
    plt.xlabel("Date")
    plt.ylabel("RSI Value")
    plt.xticks(rotation=45)
    plt.legend()
    plt.grid(True)
    plt.savefig("Sensex_RSI.png")
    plt.close()

    # Plot Sensex MACD and Signal Line
    plt.figure(figsize=(10, 6))
    plt.plot(sensex.index, sensex['MACD'], label='MACD', color='purple')
    plt.plot(sensex.index, sensex['MACD_Signal'], label='Signal Line', color='green')
    plt.axhline(0, color='black', linestyle='--', linewidth=1)
    plt.title("Sensex MACD vs Signal Line")
    plt.xlabel("Date")
    plt.ylabel("MACD")
    plt.xticks(rotation=45)
    plt.legend()
    plt.grid(True)
    plt.savefig("Sensex_MACD.png")
    plt.close()

    # Plot Sensex Volume
    plt.figure(figsize=(10, 6))
    plt.bar(sensex.index, sensex['Volume'], label='Volume', color='blue')
    plt.title("Sensex Trading Volume - Last 14 Days")
    plt.xlabel("Date")
    plt.ylabel("Volume")
    plt.xticks(rotation=45)
    plt.legend()
    plt.grid(True)
    plt.savefig("Sensex_Volume.png")
    plt.close()

    # Analyze market indicators to predict Sensex direction
    analysis = ""
    latest_rsi = sensex['RSI'].iloc[-1]
    latest_macd = sensex['MACD'].iloc[-1]
    latest_signal = sensex['MACD_Signal'].iloc[-1]

    if latest_rsi > 70:
        analysis += f"RSI indicates overbought levels ({latest_rsi:.2f}). Potential downward correction.\n"
    elif latest_rsi < 30:
        analysis += f"RSI indicates oversold levels ({latest_rsi:.2f}). Potential upward bounce.\n"
    else:
        analysis += f"RSI is neutral at {latest_rsi:.2f}.\n"

    if latest_macd > latest_signal:
        analysis += "MACD is above its signal line (bullish).\n"
    else:
        analysis += "MACD is below its signal line (bearish).\n"

    # Check global indices trends
    dow_data = data.get("Dow Jones (^DJI)")
    nas_data = data.get("Nasdaq (^IXIC)")
    dow_change = nas_change = 0
    if dow_data is not None and not dow_data.empty and nas_data is not None and not nas_data.empty:
        dow_change = (dow_data['Close'].iloc[-1] - dow_data['Close'].iloc[0]) / dow_data['Close'].iloc[0]
        nas_change = (nas_data['Close'].iloc[-1] - nas_data['Close'].iloc[0]) / nas_data['Close'].iloc[0]
        analysis += f"Dow change: {dow_change:.2%}, Nasdaq change: {nas_change:.2%} over period.\n"
        if dow_change > 0 and nas_change > 0:
            analysis += "Global equity markets were up, which may support a positive mood.\n"
        elif dow_change < 0 and nas_change < 0:
            analysis += "Global equity markets were down, which may weigh on the market.\n"
        else:
            analysis += "Mixed signals from global markets.\n"
    else:
        analysis += "Insufficient data on global indices for trend analysis.\n"

    # Final sentiment
    if (latest_rsi < 30) or (latest_macd > latest_signal and dow_change > 0 and nas_change > 0):
        sentiment = "Bullish signals prevail – Sensex may rise tomorrow."
    else:
        sentiment = "Bearish signals prevail – Sensex may face downward pressure tomorrow."

    analysis += sentiment
    with open("output.txt", "a") as f:
        f.write("=== Sensex Outlook Prediction ===\n")
        f.write(analysis)
