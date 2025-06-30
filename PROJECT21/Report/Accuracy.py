#!/usr/bin/env python3
"""
Full end-to-end script:
- Read predictions.txt
- Convert UTC to IST
- Fetch NIFTY market data minute-by-minute
- Match predictions
- Calculate simple accuracy
"""

import argparse
import pandas as pd
import yfinance as yf
from datetime import datetime, timedelta, timezone


def read_predictions_from_txt(file_path: str) -> pd.DataFrame:
    """
    Reads the predictions.txt file and parses into DataFrame.
    Expects format: "YYYY-MM-DD HH:MM:SS: prediction"
    Ignores bad lines.
    """
    timestamps = []
    predictions = []

    with open(file_path, 'r') as f:
        for line_no, line in enumerate(f, 1):
            try:
                if not line.strip():
                    continue  # Skip empty lines
                if ':' not in line:
                    print(f"[Warning] Line {line_no} is malformed: {line.strip()}")
                    continue
                parts = line.strip().rsplit(':', 1)
                if len(parts) != 2:
                    print(f"[Warning] Line {line_no} cannot be split properly: {line.strip()}")
                    continue
                timestamp_str, prediction = parts
                timestamp = datetime.strptime(timestamp_str.strip(), '%Y-%m-%d %H:%M:%S')
                timestamps.append(timestamp)
                predictions.append(prediction.strip().upper())
            except Exception as e:
                print(f"[Warning] Skipping line {line_no} due to error: {e}")

    df = pd.DataFrame({
        'utc_timestamp': timestamps,
        'prediction': predictions
    })
    return df


def fetch_nifty_data(start_date: str, end_date: str) -> pd.DataFrame:
    """
    Fetches NIFTY (^NSEI) data minute-by-minute and returns DataFrame.
    Handles timezone conversions.
    """
    try:
        df = yf.download(
            '^NSEI',
            start=start_date,
            end=end_date,
            interval='1m',
            progress=False,
            auto_adjust=False
        )
    except Exception as e:
        print(f"[Error] Failed to fetch NIFTY data: {e}")
        raise e

    if df.empty:
        raise ValueError("[Error] No NIFTY market data available. Market might be closed.")

    df = df[['Close']].copy()

    # Convert UTC to IST
    df.index = df.index.tz_localize('UTC').tz_convert('Asia/Kolkata')
    df = df.reset_index()
    df['timestamp'] = df['Datetime'].dt.strftime('%Y-%m-%d %H:%M:%S')

    return df[['timestamp', 'Close']]


def compute_accuracy(predictions_file: str) -> float:
    """
    Computes prediction accuracy against actual NIFTY movements.
    """
    # Load predictions
    df_pred = read_predictions_from_txt(predictions_file)

    if df_pred.empty:
        raise ValueError("[Error] No valid predictions loaded.")

    # Convert UTC to IST
    df_pred['ist_timestamp'] = df_pred['utc_timestamp'] + timedelta(hours=5, minutes=30)
    df_pred['ist_str'] = df_pred['ist_timestamp'].dt.strftime('%Y-%m-%d %H:%M:%S')

    # Determine start and end dates for market data
    start = df_pred['utc_timestamp'].min().date().isoformat()
    end = (df_pred['utc_timestamp'].max() + timedelta(days=1)).date().isoformat()

    # Fetch market data
    market_df = fetch_nifty_data(start, end)

    # Merge predictions with market data
    df = pd.merge(
        df_pred, market_df,
        left_on='ist_str', right_on='timestamp',
        how='left'
    ).sort_values('ist_timestamp')

    # Remove rows where Close price is missing
    df = df.dropna(subset=['Close'])

    if df.empty:
        raise ValueError("[Error] No matching timestamps found between predictions and market data.")

    # Compute actual direction
    df['actual'] = df['Close'].diff().fillna(0).apply(
        lambda x: 'UP' if x > 0 else ('DOWN' if x < 0 else 'SAME')
    )
    df['correct'] = df['prediction'] == df['actual']

    correct_count = df['correct'].sum()
    total_count = len(df)

    accuracy = correct_count / total_count

    print(f"Total Predictions Verified: {total_count}")
    print(f"Correct Predictions: {correct_count}")
    print(f"Model Accuracy: {accuracy:.2%}")

    # Save detailed results if you want
    df.to_csv('results.csv', index=False)

    return accuracy


def main():
    parser = argparse.ArgumentParser(description="Compute model accuracy against NIFTY market data.")
    parser.add_argument(
        '--predictions', '-p', required=True,
        help="Path to TXT file containing UTC timestamps and predictions"
    )
    args = parser.parse_args()
    compute_accuracy(args.predictions)


if __name__ == '__main__':
    main()
