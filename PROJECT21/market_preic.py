import pandas as pd
import numpy as np
import requests
import datetime
import time
import json
import yfinance as yf
from bs4 import BeautifulSoup
import matplotlib.pyplot as plt

def get_current_date():
    """Returns current date in string format."""
    return datetime.datetime.now().strftime("%Y-%m-%d")

def fetch_us_treasury_yields():
    """Fetch the latest US 10-year Treasury yield."""
    try:
        treasury_data = yf.download("^TNX", period="2d")
        if treasury_data.empty or len(treasury_data) < 2:
            print("Treasury yield data not available or insufficient data.")
            return None, None
        current_yield = float(treasury_data['Close'].iloc[-1])
        prev_yield = float(treasury_data['Close'].iloc[-2])
        change = current_yield - prev_yield
        return current_yield, change
    except Exception as e:
        print(f"Error fetching treasury data: {e}")
        return None, None

def fetch_dollar_index():
    """Fetch the latest US Dollar Index."""
    try:
        dxy_data = yf.download("DX-Y.NYB", period="2d")
        if dxy_data.empty or len(dxy_data) < 2:
            print("Dollar index data not available or insufficient data.")
            return None, None
        current_dxy = float(dxy_data['Close'].iloc[-1])
        prev_dxy = float(dxy_data['Close'].iloc[-2])
        change = current_dxy - prev_dxy
        return current_dxy, change
    except Exception as e:
        print(f"Error fetching DXY data: {e}")
        return None, None

def fetch_sp500_data():
    """Fetch the latest S&P 500 data."""
    try:
        sp500_data = yf.download("^GSPC", period="2d")
        if sp500_data.empty or len(sp500_data) < 2:
            print("S&P 500 data not available or insufficient data.")
            return None, None
        current_sp500 = float(sp500_data['Close'].iloc[-1])
        prev_sp500 = float(sp500_data['Close'].iloc[-2])
        change = ((current_sp500 - prev_sp500) / prev_sp500) * 100
        return current_sp500, change
    except Exception as e:
        print(f"Error fetching S&P 500 data: {e}")
        return None, None

def fetch_banking_index():
    """Fetch the latest US banking index (XLF - Financial Select Sector SPDR Fund)."""
    try:
        xlf_data = yf.download("XLF", period="2d")
        if xlf_data.empty or len(xlf_data) < 2:
            print("Banking index data not available or insufficient data.")
            return None, None
        current_xlf = float(xlf_data['Close'].iloc[-1])
        prev_xlf = float(xlf_data['Close'].iloc[-2])
        change = ((current_xlf - prev_xlf) / prev_xlf) * 100
        return current_xlf, change
    except Exception as e:
        print(f"Error fetching banking index data: {e}")
        return None, None

def fetch_crude_oil_price():
    """Fetch the latest crude oil price."""
    try:
        oil_data = yf.download("CL=F", period="2d")
        if oil_data.empty or len(oil_data) < 2:
            print("Crude oil data not available or insufficient data.")
            return None, None
        current_oil = float(oil_data['Close'].iloc[-1])
        prev_oil = float(oil_data['Close'].iloc[-2])
        change = ((current_oil - prev_oil) / prev_oil) * 100
        return current_oil, change
    except Exception as e:
        print(f"Error fetching crude oil data: {e}")
        return None, None

def fetch_indian_banking_index():
    """Fetch the latest Indian banking index (NIFTY BANK)."""
    try:
        nifty_bank_data = yf.download("^NSEBANK", period="2d")
        if nifty_bank_data.empty or len(nifty_bank_data) < 2:
            print("Nifty Bank data not available or insufficient data.")
            return None, None
        current_nifty_bank = float(nifty_bank_data['Close'].iloc[-1])
        prev_nifty_bank = float(nifty_bank_data['Close'].iloc[-2])
        change = ((current_nifty_bank - prev_nifty_bank) / prev_nifty_bank) * 100
        return current_nifty_bank, change
    except Exception as e:
        print(f"Error fetching Indian banking index data: {e}")
        return None, None

def analyze_impact(parameter, value, change):
    """Analyze the impact of a parameter on Indian bank stocks."""
    # Ensure value and change are proper numeric types
    try:
        if isinstance(value, pd.Series):
            value = float(value.iloc[0])
        else:
            value = float(value)
            
        if isinstance(change, pd.Series):
            change = float(change.iloc[0])
        else:
            change = float(change)
    except (TypeError, ValueError, IndexError, AttributeError) as e:
        print(f"Error converting data for {parameter}: {e}")
        return "Neutral", "Unable to analyze due to invalid data"

    impact = "Neutral"
    reason = "No significant change"
    
    if parameter == "US Treasury Yields":
        if change > 0.05:  # Threshold for significant change
            impact = "Negative"
            reason = "Higher US yields may lead to FII outflows from Indian markets"
        elif change < -0.05:
            impact = "Positive"
            reason = "Lower US yields may lead to increased FII inflows to Indian markets"
            
    elif parameter == "US Dollar Index":
        if change > 0.2:
            impact = "Negative"
            reason = "Stronger dollar may weaken INR, leading to inflation concerns"
        elif change < -0.2:
            impact = "Positive"
            reason = "Weaker dollar may strengthen INR, easing inflation pressures"
            
    elif parameter == "S&P 500":
        if change > 0.5:
            impact = "Positive"
            reason = "Positive global risk sentiment may benefit Indian markets"
        elif change < -0.5:
            impact = "Negative"
            reason = "Risk-off sentiment globally may lead to selling in emerging markets"
            
    elif parameter == "US Banking Index":
        if change > 0.5:
            impact = "Positive"
            reason = "Improved global banking sentiment may benefit Indian banks"
        elif change < -0.5:
            impact = "Negative"
            reason = "Banking stress concerns globally may spill over to Indian banks"
            
    elif parameter == "Crude Oil":
        if change > 1.0:
            impact = "Negative"
            reason = "Higher oil prices may lead to inflation and interest rate concerns"
        elif change < -1.0:
            impact = "Positive"
            reason = "Lower oil prices may ease inflation and improve economic outlook"
    
    return impact, reason

def predict_indian_banks():
    """Predict the outlook for Indian bank stocks based on various factors."""
    print("Fetching latest market data...")
    
    # Fetch data for all parameters
    treasury_yield, treasury_change = fetch_us_treasury_yields()
    dxy, dxy_change = fetch_dollar_index()
    sp500, sp500_change = fetch_sp500_data()
    banking_index, banking_change = fetch_banking_index()
    oil_price, oil_change = fetch_crude_oil_price()
    indian_banking, indian_banking_change = fetch_indian_banking_index()
    
    # Create a list to store all parameter data
    parameters = [
        {"Parameter": "US Treasury Yields", "Value": treasury_yield, "Change": treasury_change},
        {"Parameter": "US Dollar Index", "Value": dxy, "Change": dxy_change},
        {"Parameter": "S&P 500", "Value": sp500, "Change": sp500_change},
        {"Parameter": "US Banking Index", "Value": banking_index, "Change": banking_change},
        {"Parameter": "Crude Oil", "Value": oil_price, "Change": oil_change},
        {"Parameter": "Indian Banking Index", "Value": indian_banking, "Change": indian_banking_change}
    ]
    
    # Analyze impact for each parameter
    impact_scores = {"Positive": 0, "Neutral": 0, "Negative": 0}
    detailed_analysis = []
    
    for param in parameters:
        if param["Value"] is not None and param["Change"] is not None:
            impact, reason = analyze_impact(param["Parameter"], param["Value"], param["Change"])
            impact_scores[impact] += 1
            
            # Make sure we're dealing with native Python types for comparisons
            change_value = param["Change"]
            if isinstance(change_value, pd.Series):
                change_value = float(change_value.iloc[0])
            
            # Replace Unicode emoji with ASCII characters to avoid encoding issues
            if change_value > 0:
                change_direction = "↑"  # Up arrow
            elif change_value < 0:
                change_direction = "↓"  # Down arrow
            else:
                change_direction = "→"  # Right arrow
            
            # Format the change value
            if param["Parameter"] in ["S&P 500", "US Banking Index", "Crude Oil", "Indian Banking Index"]:
                if isinstance(param["Change"], pd.Series):
                    change_pct = f"{float(param['Change'].iloc[0]):.2f}%"
                else:
                    change_pct = f"{float(param['Change']):.2f}%"
            else:
                if isinstance(param["Change"], pd.Series):
                    change_pct = f"{float(param['Change'].iloc[0]):.2f}"
                else:
                    change_pct = f"{float(param['Change']):.2f}"
            
            # Format the current value
            if isinstance(param["Value"], pd.Series):
                current_value = f"{float(param['Value'].iloc[0]):.2f}"
            else:
                current_value = f"{float(param['Value']):.2f}"
            
            detailed_analysis.append({
                "Parameter": param["Parameter"],
                "Current Value": current_value,
                "Change": change_pct,
                "Direction": change_direction,
                "Impact": impact,
                "Reason": reason
            })
    
    # Make overall prediction
    if impact_scores["Positive"] > impact_scores["Negative"]:
        overall_prediction = "Positive"
        prediction_reason = "More positive factors than negative ones"
    elif impact_scores["Positive"] < impact_scores["Negative"]:
        overall_prediction = "Negative"
        prediction_reason = "More negative factors than positive ones"
    else:
        overall_prediction = "Neutral"
        prediction_reason = "Balanced positive and negative factors"
    
    # Format and save the output
    current_date = get_current_date()
    next_trading_day = (datetime.datetime.now() + datetime.timedelta(days=1)).strftime("%Y-%m-%d")
    
    output = f"""
INDIAN BANKING STOCK MARKET PREDICTION REPORT
=============================================
Generated on: {current_date}
Forecast for: {next_trading_day}

SUMMARY
-------
Overall Outlook: {overall_prediction}
Reason: {prediction_reason}

MARKET PARAMETERS ANALYSIS
--------------------------
"""
    
    for analysis in detailed_analysis:
        output += f"\n{analysis['Parameter']} - {analysis['Current Value']} ({analysis['Direction']} {analysis['Change']})\n"
        output += f"Impact: {analysis['Impact']}\n"
        output += f"Reason: {analysis['Reason']}\n"
    
    output += f"""
CONCLUSION
----------
Based on the analysis of key market parameters, the outlook for Indian banking stocks for {next_trading_day} appears to be {overall_prediction.lower()}.

DISCLAIMER
----------
This is an algorithmic prediction based on historical correlations and current market data.
It should not be considered as financial advice. Please consult with a qualified financial advisor
before making any investment decisions.
"""
    
    # Save the output to a file with utf-8 encoding explicitly specified
    with open("output.txt", "w", encoding="utf-8") as f:
        f.write(output)
    
    print(f"Prediction completed and saved to output.txt")
    return output, detailed_analysis

def create_visualization(detailed_analysis):
    """Create a visualization of the impact factors."""
    parameters = [item['Parameter'] for item in detailed_analysis]
    impact_values = []
    
    for item in detailed_analysis:
        if item['Impact'] == 'Positive':
            impact_values.append(1)
        elif item['Impact'] == 'Negative':
            impact_values.append(-1)
        else:
            impact_values.append(0)
    
    colors = ['green' if x > 0 else 'red' if x < 0 else 'gray' for x in impact_values]
    
    plt.figure(figsize=(12, 8))
    plt.bar(parameters, impact_values, color=colors)
    plt.axhline(y=0, color='black', linestyle='-', alpha=0.3)
    plt.title('Impact Factors on Indian Banking Stocks', fontsize=16)
    plt.ylabel('Impact (Positive/Neutral/Negative)', fontsize=12)
    plt.xticks(rotation=45, ha='right')
    plt.tight_layout()
    plt.savefig('impact_analysis.png')
    
    print("Visualization saved as impact_analysis.png")

if __name__ == "__main__":
    print("Starting Indian Banking Stock Market Prediction Tool")
    print("===================================================")
    
    output, detailed_analysis = predict_indian_banks()
    create_visualization(detailed_analysis)
    
    print("\nSummary of prediction:")
    print(output.split("SUMMARY")[1].split("MARKET")[0])