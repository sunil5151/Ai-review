import pandas as pd
import time
from datetime import datetime
import google.generativeai as genai
genai.configure(api_key="AIzaSyBJs2kRg_XlHk9OQKRdA8C7mfRIZm4VhH8")
# Initialize Gemini model
model = genai.GenerativeModel('gemini-2.0-flash')

# Define the CSV columns (technical indicators)
CSV_COLUMNS = [
    'Date', 'Open', 'High', 'Low', 'Close',
    'SMA_5', 'SMA_20', 'RSI_14',
    'MACD_Line', 'Signal_Line', 'BB_High', 'BB_Low'
]

stock_data_file = 'stock_data.csv'
log_file_txt = 'predictions1.txt'
log_file_csv = 'predictions_log1.csv'

# Create CSV log header if needed
try:
    pd.read_csv(log_file_csv)
except FileNotFoundError:
    with open(log_file_csv, 'w') as f:
        f.write("Timestamp,Current_Price,Expected_Change_15min,Expected_Price_15min,Expected_Change_30min,Expected_Price_30min\n")

def read_latest_stock_data(filename):
    df = pd.read_csv(filename, header=None, names=CSV_COLUMNS)
    row = df.iloc[-1]
    return {
        'Date':        row['Date'],
        'Open':        float(row['Open']),
        'High':        float(row['High']),
        'Low':         float(row['Low']),
        'Close':       float(row['Close']),
        'SMA_5':       float(row['SMA_5']),
        'SMA_20':      float(row['SMA_20']),
        'RSI_14':      float(row['RSI_14']),
        'MACD_Line':   float(row['MACD_Line']),
        'Signal_Line': float(row['Signal_Line']),
        'BB_High':     float(row['BB_High']),
        'BB_Low':      float(row['BB_Low']),
    }

def get_prediction_from_gemini(latest):
    prompt = f"""
You are a stock market prediction bot.

Here is the most recent NIFTY data with technical indicators:

Date: {latest['Date']}
Open: {latest['Open']}
High: {latest['High']}
Low: {latest['Low']}
Close: {latest['Close']}
SMA_5: {latest['SMA_5']}
SMA_20: {latest['SMA_20']}
RSI_14: {latest['RSI_14']}
MACD_Line: {latest['MACD_Line']}
Signal_Line: {latest['Signal_Line']}
BB_High: {latest['BB_High']}
BB_Low: {latest['BB_Low']}

Definitions:
- Date: Trading date in YYYY-MM-DD format.
- Open: Price at market open.
- High: Highest price during the period.
- Low: Lowest price during the period.
- Close: Price at market close.
- SMA_5: 5-period simple moving average of Close.
- SMA_20: 20-period simple moving average of Close.
- RSI_14: 14-period Relative Strength Index (0–100).
- MACD_Line: Difference between 12- and 26-period EMAs.
- Signal_Line: 9-period EMA of the MACD_Line.
- BB_High: Upper Bollinger Band (20-period SMA + 2σ).
- BB_Low: Lower Bollinger Band (20-period SMA – 2σ).

Based **only** on these values, do the following:

1. Predict if the market will go **UP**, **DOWN**, or **STAY SAME** in the next **5 minutes**.  
   - Answer in the format: Direction: <UP/DOWN/SAME>

2. Predict the **expected point change** (approximate) for the next:
   - **15 minutes**
   - **30 minutes**

Format your answer exactly like this:

Direction: <UP/DOWN/SAME>  
15 min point change: <number>  
30 min point change: <number>

**Do not add any extra explanation. Only output as requested.**
"""
    response = model.generate_content(prompt)
    return response.text.strip()

def write_to_files(prediction, current_price):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # Log raw prediction to TXT
    with open(log_file_txt, 'a') as f:
        f.write(f"{timestamp}:\nCurrent Price: {current_price}\n{prediction}\n\n")

    # Parse and log to CSV
    try:
        lines = prediction.splitlines()
        change_15 = float(lines[1].split(":")[1].strip())
        change_30 = float(lines[2].split(":")[1].strip())

        exp_15_price = round(current_price + change_15, 2)
        exp_30_price = round(current_price + change_30, 2)

        with open(log_file_csv, 'a') as f:
            f.write(f"{timestamp},{current_price:.2f},{change_15},{exp_15_price},{change_30},{exp_30_price}\n")
    except Exception as e:
        print(f"[ERROR] Could not parse prediction: {e}")

def main():
    while True:
        latest = read_latest_stock_data(stock_data_file)
        current_price = latest['Close']
        prediction = get_prediction_from_gemini(latest)

        print(f"\n{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"Current Price: {current_price}")
        print(f"Prediction:\n{prediction}\n")

        write_to_files(prediction, current_price)

        time.sleep(45)  # Every 5 minutes

if __name__ == "__main__":
    main()