#!/usr/bin/env python3
import yfinance as yf
import time
import datetime
import subprocess
import os.path
import sys

def get_current_price(ticker):
    """Fetch the current price of a ticker using yfinance."""
    try:
        stock = yf.Ticker(ticker)
        price_data = stock.history(period="1d")
        
        # Get the latest price if available
        if not price_data.empty:
            return price_data['Close'].iloc[-1]  # Changed from [-1] to .iloc[-1]
        else:
            raise Exception("No price data available")
    except Exception as e:
        raise Exception(f"Error fetching price: {str(e)}")

def validate_ticker(ticker):
    """Validate that the ticker exists in yfinance."""
    try:
        stock = yf.Ticker(ticker)
        # Try to get some data to confirm ticker exists
        info = stock.info
        if 'regularMarketPrice' not in info:
            return False, "Unable to verify ticker. Please check and try again."
        return True, None
    except Exception as e:
        return False, f"Error validating ticker: {str(e)}"

def main():
    print("===== STOCK PRICE MONITOR =====")
    
    # Get and validate ticker
    while True:
        ticker = input("Enter stock ticker (e.g. 'TCS.NS'): ").strip().upper()
        if '.' not in ticker:
            ticker = f"{ticker}.NS"
        
        valid, error_msg = validate_ticker(ticker)
        
        if valid:
            try:
                current_price = get_current_price(ticker)
                print(f"Current price for {ticker}: ${current_price:.2f}")
                break
            except Exception as e:
                print(f"Error: {str(e)}")
                continue
        else:
            print(f"Invalid ticker: {error_msg}")
            continue
    
    # Get and validate threshold
    while True:
        try:
            threshold = float(input("Enter price threshold: ").strip())
            threshold = round(threshold, 2)  # Ensure two-place precision
            break
        except ValueError:
            print("Please enter a valid number.")
    
    # Confirm inputs
    print("\nConfirm your selections:")
    print(f"Stock Ticker: {ticker}")
    print(f"Price Threshold: ${threshold:.2f}")
    
    while True:
        confirm = input("Proceed with monitoring? (y/n): ").strip().lower()
        if confirm == 'y':
            break
        elif confirm == 'n':
            print("Monitoring canceled. Exiting...")
            return
        else:
            print("Please enter 'y' or 'n'.")
    
    # Prepare output file
    output_file = "output.txt"
    with open(output_file, 'a') as f:
        f.write(f"\n===== MONITORING SESSION STARTED: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')} =====\n")
        f.write(f"Ticker: {ticker}, Threshold: ${threshold:.2f}\n\n")
    
    print(f"\nStarting monitoring for {ticker}. Press Ctrl+C to stop...")
    
    # Flag to track if we've crossed above the threshold
    above_threshold = False
    
    # Main monitoring loop
    try:
        while True:
            try:
                # Get current price
                price = get_current_price(ticker)
                timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                
                # Format output line
                output_line = f"[{timestamp}] {ticker}: ${price:.2f}"
                
                # Print to console
                print(output_line)
                
                # Write to file
                with open(output_file, 'a') as f:
                    f.write(output_line + "\n")
                
                # Check if price crossed above threshold
                if price > threshold and not above_threshold:
                    alert_message = f"🚩 PRICE CROSS ALERT! {ticker} crossed above ${threshold:.2f} to ${price:.2f}"
                    print(f"\033[91m{alert_message}\033[0m")  # Red color in console
                    
                    with open(output_file, 'a') as f:
                        f.write(f"ALERT: {alert_message} at {timestamp}\n")
                    
                    # Trigger sell script
                    subprocess.run(["python", "Sell_Stock_Auto copy.py", ticker, str(price), timestamp])
                    
                    # Update threshold state
                    above_threshold = True
                
                # Reset the flag if price goes back below threshold
                elif price <= threshold and above_threshold:
                    above_threshold = False
                
                # Wait before next check
                time.sleep(3)
                
            except Exception as e:
                error_msg = f"[{datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Error: {str(e)}"
                print(error_msg)
                
                with open(output_file, 'a') as f:
                    f.write(error_msg + "\n")
                
                # Wait before retry
                time.sleep(3)
                
    except KeyboardInterrupt:
        print("\nMonitoring stopped by user.")
        with open(output_file, 'a') as f:
            f.write(f"\n===== MONITORING SESSION ENDED: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')} =====\n")

if __name__ == "__main__":
    main()