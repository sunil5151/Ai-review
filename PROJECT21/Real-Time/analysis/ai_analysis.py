import json
from typing import Dict, List, Any, Tuple
import asyncio
from typing import Dict, List, Any
import pandas as pd
import streamlit as st
import google.generativeai as genai
from config import GEMINI_API_KEY
import numpy as np
# Configure Gemini API
genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel('gemini-2.0-flash')  # Correct model name
GEMINI_API_KEY = "AIzaSyAq5jHCmC2nvUFxJNJYkkWJC8uw0mvz4hw"
genai.configure(api_key=GEMINI_API_KEY)
model1 = genai.GenerativeModel('gemini-2.0-flash')  # Correct model name

async def get_ai_trade_signals(df: pd.DataFrame, regime: str) -> tuple:
    """
    Use Gemini to generate trade signals and reasoning.
    Returns (signals_list, explanation_text)
    """
    price_data = prepare_signal_data_for_gemini(df, regime)
    if not price_data:
        return [], "No data available for AI signal generation."

    # Prompt 1: Get signals
    prompt_signals = f"""
IMPORTANT: Return ONLY a valid JSON array of signals, with NO explanation, NO markdown, NO comments, and NO preamble. 
Do NOT say anything except the JSON array.

Each signal should be in this format:
{{
  "index": <row_index>, 
  "time": "<time>", 
  "price": <close>, 
  "signal": "buy" or "sell"
}}

Example:
[
  {{"index": 10, "time": "2024-05-26 09:30:00", "price": 123.45, "signal": "buy"}},
  {{"index": 25, "time": "2024-05-26 10:15:00", "price": 124.10, "signal": "sell"}}
]

Now, here is the Market Data:
{json.dumps(price_data, indent=2)}
"""

    # Prompt 2: Get explanation
    prompt_explanation = f"""
You are an expert intraday trading assistant.

Below are the rules for generating signals:
- Regime: Only trade in the direction of the regime (uptrend: buy, downtrend: sell, sideways: avoid trades).
- RSI: Buy if RSI < 30 (oversold), sell if RSI > 70 (overbought), but only if regime allows.
- ADX: Only trade if ADX > 25 (strong trend).
- MACD: Buy if MACD crosses above signal line, sell if MACD crosses below signal line.

Given the following market data, explain in detail how you decided on each buy/sell signal.
Discuss the weight you gave to each indicator (regime, RSI, ADX, MACD), and why you made each decision.
Be specific about which indicators were most influential for each signal.

Market Data:
{json.dumps(price_data, indent=2)}

Return your explanation as markdown text, with bullet points for each signal and a summary of your thought process.
"""

    # Call Gemini for signals
    
    signals = await call_gemini_api(prompt_signals)
    # Call Gemini for explanation
    explanation = await call_gemini_api1(prompt_explanation)
    print("=== PROMPT SENT TO GEMINI ===")
    print(prompt_signals)
    print("=== PROMPT SENT TO EXPLANATION ===")
    print("hi    "+prompt_explanation)
    print("ayio"+str(explanation))
    st.write("=== PROMPT SENT TO GEMINI ===")
    st.code(prompt_signals, language="markdown")

    if isinstance(explanation, list):
        explanation = ""
      # or "No explanation provided"

    return signals, explanation

async def call_gemini_api1(prompt: str) -> str:
    """Call Gemini API and return raw text response"""
    try:
        # Generate response
        response = model1.generate_content(prompt)
        text = response.text.strip()

        # If response is empty, return fallback
        if not text:
            st.error("Gemini returned an empty response.")
            return "No explanation provided."

        return text  # Return raw text instead of parsing as JSON
    except Exception as e:
        st.error(f"Gemini API call failed: {str(e)}")
        return f"Error: {str(e)}"
async def call_gemini_api(prompt: str) -> dict:
    """Call Gemini API and parse response"""
    try:
        # Generate response
        response = model.generate_content(prompt)
        text = response.text.strip()

        # If response is empty, return fallback
        if not text:
            st.error("Gemini returned an empty response.")
            return []

        # Try to extract JSON from markdown or plain text
        try:
            # Handle markdown code block
            if "```json" in text:
                json_str = text.split("```json")[1].split("```")[0].strip()
            elif "```" in text:
                json_str = text.split("```")[1].strip()
            else:
                json_str = text

            # Sometimes Gemini returns a list as a string, sometimes as a dict
            parsed = json.loads(json_str)
            return parsed
        except json.JSONDecodeError as je:
            st.error(f"Failed to parse Gemini response as JSON: {je}\nRaw response:\n{text}")
            return []
    except Exception as e:
        st.error(f"Gemini API call failed: {str(e)}")
        return []

def create_fallback_response(error_msg: str = "") -> dict:
    """Create fallback response structure"""
    return {
        "swing_points": {
            "higher_highs": [],
            "lower_lows": [],
            "higher_lows": [],
            "lower_highs": []
        },
        "trend_analysis": "neutral",
        "explanation": f"Analysis failed: {error_msg}"
    }



def prepare_signal_data_for_gemini(df: pd.DataFrame, regime: str, max_rows: int = 300) -> list:
    """
    Prepare recent market data for Gemini signal prediction.
    Includes time, close, rsi, adx, macd, signal_line, and regime.
    """
    if df.empty:
        return []
    recent = df.tail(max_rows).copy()
    recent['time'] = recent['time'].dt.strftime('%Y-%m-%d %H:%M:%S')
    recent['regime'] = regime
    recent = recent.replace({np.nan: None})
    return recent[['time', 'close', 'rsi', 'adx', 'macd', 'signal_line', 'regime']].to_dict('records')
async def analyze_market_structure_with_gemini(df: pd.DataFrame) -> Dict[str, Any]:
    """Analyze market structure using Gemini AI"""
    try:
        # Get last 30 candles
        recent_data = df.tail(30)
        
        # Format data for Gemini
        price_data = recent_data[['time', 'high', 'low', 'close']].copy()
        price_data['time'] = price_data['time'].dt.strftime('%Y-%m-%d %H:%M:%S')
        price_data = price_data.to_dict('records')
        
        prompt = f"""
        Analyze this price data and identify swing points and market structure.
        Focus on these key elements:
        1. Higher Highs (HH): Price peaks that are higher than previous significant peaks
        2. Lower Lows (LL): Price bottoms that are lower than previous significant bottoms
        3. Higher Lows (HL): Rising bottom patterns
        4. Lower Highs (LH): Declining peak patterns

        Price Data (last 30 candles):
        {json.dumps(price_data, indent=2)}

        Return ONLY a JSON response in this exact format:
        {{
            "swing_points": {{
                "higher_highs": [
                    {{"index": <candle_index>, "price": <price_value>, "timestamp": <time_value>}}
                ],
                "lower_lows": [...],
                "higher_lows": [...],
                "lower_highs": [...]
            }},
            "trend_analysis": "<uptrend|downtrend|sideways>",
            "explanation": "<brief market structure analysis>"
        }}
        """
        
        response = await call_gemini_api(prompt)
        
        if not validate_gemini_response(response):
            raise ValueError("Invalid Gemini API response structure")
            
        return response

    except Exception as e:
        st.error(f"Market structure analysis failed: {str(e)}")
        return create_fallback_response(str(e))

def prepare_market_data_for_gemini(df, max_rows=100):
    """Prepare market data for Gemini analysis with token limit consideration"""
    if df.empty:
        return None
    
    recent_df = df.tail(max_rows).copy()
    
    summary_data = {
        'timeframe': f"{recent_df['time'].iloc[0]} to {recent_df['time'].iloc[-1]}",
        'total_candles': len(recent_df),
        'price_change': {
            'start_price': float(recent_df['close'].iloc[0]),
            'end_price': float(recent_df['close'].iloc[-1]),
            'change_percent': float(((recent_df['close'].iloc[-1] - recent_df['close'].iloc[0]) / 
                                   recent_df['close'].iloc[0]) * 100)
        },
        'technical_indicators': {
            'latest_rsi': float(recent_df['rsi'].iloc[-1]) if 'rsi' in recent_df.columns else None,
            'latest_macd': float(recent_df['macd'].iloc[-1]) if 'macd' in recent_df.columns else None,
            'latest_adx': float(recent_df['adx'].iloc[-1]) if 'adx' in recent_df.columns else None,
            'ema12_vs_ema26': 'above' if recent_df['ema12'].iloc[-1] > recent_df['ema26'].iloc[-1] else 'below'
        }
    }
    
    return summary_data

async def analyze_market_with_gemini(df: pd.DataFrame) -> Tuple[str, str]:
    """Send market data to Gemini for trend analysis"""
    try:
        market_data = prepare_market_data_for_gemini(df)
        if not market_data:
            return "sideways", "No data available for analysis"
        
        prompt = f"""
        Analyze the following market data and determine if the trend is "uptrend", "downtrend", or "sideways".
        Market Data: {json.dumps(market_data, indent=2)}
        
        Return ONLY a JSON response in this format:
        {{
            "trend": "<uptrend|downtrend|sideways>",
            "explanation": "<brief explanation>"
        }}
        """
        
        response = await call_gemini_api(prompt)
        
        # Handle JSON response
        if isinstance(response, dict):
            trend = response.get('trend', 'sideways').lower()
            explanation = response.get('explanation', 'No explanation provided')
            
            if trend not in ['uptrend', 'downtrend', 'sideways']:
                return "sideways", f"Invalid trend response: {trend}"
                
            return trend, explanation
        
        return "sideways", "Invalid response format"
        
    except Exception as e:
        st.warning(f"Gemini AI analysis failed: {e}")
        return "sideways", f"Analysis failed: {str(e)}"
def validate_gemini_response(response: Dict) -> bool:
    """Validate Gemini API response structure"""
    required_keys = [
        "swing_points",
        "trend_analysis",
        "explanation"
    ]
    
    swing_point_keys = [
        "higher_highs",
        "lower_lows",
        "higher_lows",
        "lower_highs"
    ]
    
    try:
        # Check main keys
        if not all(key in response for key in required_keys):
            return False
            
        # Check swing points structure
        swing_points = response["swing_points"]
        if not all(key in swing_points for key in swing_point_keys):
            return False
            
        # Validate trend analysis value
        if response["trend_analysis"] not in ["uptrend", "downtrend", "sideways", "neutral"]:
            return False
            
        return True
        
    except Exception:
        return False
def find_entries(df, params):
    """Find trade entry points based on parameters"""
    trades = []
    if df.empty or not all(col in df.columns for col in ['trend', 'rsi', 'ema12', 'ema26', 'high', 'low', 'close', 'volume', 'adx', 'ema_trend', 'time']):
        st.warning("DataFrame is missing required columns for entry detection.")
        return trades
        
    df['tick_count'] = 0
    for i in range(1, len(df)):
        ticks = 0
        t = df.trend.iloc[i]
        
        if (t in ['uptrend','sideways'] and df.rsi.iloc[i]<params['rsi_low']) or \
           (t=='downtrend' and df.rsi.iloc[i]>params['rsi_high']):
            ticks+=1
            
        if (df.ema12.iloc[i]>df.ema26.iloc[i] and df.ema12.iloc[i-1]<=df.ema26.iloc[i-1]) or \
           (df.ema12.iloc[i]<df.ema26.iloc[i] and df.ema12.iloc[i-1]>=df.ema26.iloc[i-1]):
            ticks+=1
            
        lookback = min(i, params['lookback_period'])
        if i - lookback < i:
            prev_high = df.high.iloc[i-lookback:i].max()
            prev_low = df.low.iloc[i-lookback:i].min()
            if df.close.iloc[i]>prev_high or df.close.iloc[i]<prev_low:
                ticks+=1
        
        if params['use_volume']:
            if i - lookback < i :
                mean_volume_lookback = df.volume.iloc[i-lookback:i].mean()
                if df.volume.iloc[i] > mean_volume_lookback * params['volume_threshold']:
                    ticks+=1
            
        if not pd.isna(df.adx.iloc[i]) and df.adx.iloc[i] > params['adx_threshold']:
            ticks+=1
            
        df.loc[df.index[i],'tick_count'] = ticks
        if ticks>=params['tick_req']:
            entry_direction = 'long' if df.ema12.iloc[i]>df.ema26.iloc[i] else 'short'
            
            if params['trend_filter']:
                overall_trend = df.ema_trend.iloc[i]
                if (entry_direction == 'long' and overall_trend == 'downtrend') or \
                   (entry_direction == 'short' and overall_trend == 'uptrend'):
                    continue
                    
            trades.append({
                'idx': df.index[i],
                'time': df.time.iloc[i],
                'price': df.close.iloc[i],
                'direction': entry_direction,
                'ticks': ticks
            })
    return trades

def backtest(df, trades, params):
    """Run backtest on detected trades"""
    results = []
    if df.empty:
        return results, 0
        
    for t in trades:
        try:
            start_pos = df.index.get_loc(t['idx'])
        except KeyError:
            st.warning(f"Trade index {t['idx']} not found in DataFrame. Skipping trade.")
            continue

        end_pos = min(start_pos + params['duration'], len(df)-1)
        window = df.iloc[start_pos : end_pos+1]
        
        if window.empty:
            continue

        entry_price = t['price']
        if t['direction']=='long':
            max_gain = ((window['high'].max() - entry_price) / entry_price) if entry_price != 0 else 0
            max_loss = ((entry_price - window['low'].min()) / entry_price) if entry_price != 0 else 0
        else:
            max_gain = ((entry_price - window['low'].min()) / entry_price) if entry_price != 0 else 0
            max_loss = ((window['high'].max() - entry_price) / entry_price) if entry_price != 0 else 0

        win = max_gain >= params['target'] and max_loss <= params['stop_loss']
        
        results.append({
            **t,
            'result': 'win' if win else 'loss',
            'max_gain': round(max_gain, 4),
            'max_loss': round(max_loss, 4)
        })
    
    win_rate = sum(r['result']=='win' for r in results)/len(results) if results else 0
    return results, win_rate

# Add after existing code
async def test_market_analysis(df: pd.DataFrame) -> Dict[str, Any]:
    """Test all market analysis functions"""
    try:
        results = {
            'trend_analysis': None,
            'structure_analysis': None,
            'status': 'failed'
        }

        # Test trend analysis
        trend, explanation = await analyze_market_with_gemini(df)
        results['trend_analysis'] = {
            'trend': trend,
            'explanation': explanation
        }
        
        # Test structure analysis
        structure = await analyze_market_structure_with_gemini(df)
        results['structure_analysis'] = structure
        
        if trend != "sideways" and validate_gemini_response(structure):
            results['status'] = 'success'
            
        return results

    except Exception as e:
        st.error(f"Analysis test failed: {str(e)}")
        return {
            'status': 'error',
            'message': str(e)
        }
async def display_market_analysis():
    """Display market analysis results in Streamlit"""
    try:
        if 'candles' not in st.session_state:
            st.warning("No market data available")
            return
            
        with st.spinner("Analyzing market..."):
            results = await test_market_analysis(st.session_state.candles)
            
            if results['status'] == 'success':
                col1, col2 = st.columns(2)
                
                with col1:
                    st.subheader("Trend Analysis")
                    trend = results['trend_analysis']['trend']
                    st.metric("Trend", trend.upper())
                    st.info(results['trend_analysis']['explanation'])
                    
                with col2:
                    st.subheader("Structure Analysis")
                    swing_points = results['structure_analysis']['swing_points']
                    st.metric("Higher Highs", len(swing_points['higher_highs']))
                    st.metric("Lower Lows", len(swing_points['lower_lows']))
                    st.info(results['structure_analysis']['explanation'])
            else:
                st.error("Analysis failed. Please try again.")
                
    except Exception as e:
        st.error(f"Display error: {str(e)}")