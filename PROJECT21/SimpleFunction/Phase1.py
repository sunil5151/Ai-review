import google.generativeai as genai
import pandas as pd
import time
from datetime import datetime
# ---------- Configuration ----------
CSV_FILE = "stock_data.csv"
SUMMARY_FILE = "market_summary.txt"
PREDICTION_FILE = "predictions.txt"
NUM_LINES = 50
genai.configure(api_key="AIzaSyAEmH22ZBji_-TV2tZvLkd0zSygmRdMhj4")
SLEEP_INTERVAL = 45  # seconds (5 minutes)
CSV_COLUMNS = [
    'Date','Open','High','Low','Close',
    'SMA_5','SMA_20','RSI_14',
    'MACD_Line','Signal_Line','BB_High','BB_Low'
]

# Initialize Gemini Pro models
summarizer = genai.GenerativeModel('gemini-2.0-flash')

# ---------- Helpers ----------
# ---------- Helpers ----------
def read_last_n(file_path, n=NUM_LINES):
    """
    Read the last n rows from CSV_FILE without headers. Returns a DataFrame.
    """
    try:
        df = pd.read_csv(file_path, header=None, names=CSV_COLUMNS)
        return df.tail(n)
    except Exception as e:
        print(f"[{datetime.now()}] Error reading CSV: {e}")
        return pd.DataFrame(columns=CSV_COLUMNS)


def compute_aggregate_metrics(df):
    """
    Compute summary metrics: period start/end, percent change, high/low, avg RSI.
    """
    if df.empty:
        return None
    start_close = df.iloc[0]['Close']
    end_close = df.iloc[-1]['Close']
    pct_change = (end_close - start_close) / start_close * 100
    highest = df['High'].max()
    lowest = df['Low'].min()
    avg_rsi = df['RSI_14'].mean()
    # Determine trend direction
    trend = "upward" if pct_change > 0 else "downward" if pct_change < 0 else "flat"
    return {
        'start_date': df.iloc[0]['Date'],
        'end_date': df.iloc[-1]['Date'],
        'start_close': start_close,
        'end_close': end_close,
        'pct_change': pct_change,
        'highest': highest,
        'lowest': lowest,
        'avg_rsi': avg_rsi,
        'trend': trend
    }


def generate_market_status(df_chunk):
    """
    Generate a narrative sentence summarizing market status based on historical data.
    """
    metrics = compute_aggregate_metrics(df_chunk)
    if metrics is None:
        return "Market status unavailable; no historical data."

    prompt = f"""
You are a market analyst. From {metrics['start_date']} to {metrics['end_date']}, NIFTY closed at {metrics['start_close']:.2f} and then at {metrics['end_close']:.2f}, a {metrics['trend']} move of {metrics['pct_change']:.2f}%. The period's high was {metrics['highest']:.2f} and low was {metrics['lowest']:.2f}, with an average RSI of {metrics['avg_rsi']:.1f}. Provide a single concise, narrative sentence that conveys the overall market status so another AI can understand how the market has behaved over this period.
"""
    resp = summarizer.generate_content(prompt)
    return resp.text.strip()


def append_to_file(file_path, text):
    """
    Append timestamped text to a file.
    """
    with open(file_path, 'a') as f:
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        f.write(f"[{timestamp}] {text}\n")

# ---------- Main Loop ----------

def main():
    while True:
        history = read_last_n(CSV_FILE)
        status = generate_market_status(history)
        append_to_file(SUMMARY_FILE, status)
        print(f"[{datetime.now()}] Market Status: {status}")
        time.sleep(SLEEP_INTERVAL)

if __name__ == "__main__":
    main()
