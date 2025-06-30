import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.io as pio
from collections import Counter

# Render Plotly charts in your default browser
pio.renderers.default = 'browser'

class EnhancedSRDetector:
    def __init__(self, df, lookback_window=8, merge_threshold=0.002):
        self.df = df.copy()
        self.lookback_window = lookback_window
        self.merge_threshold = merge_threshold
        self.sr_levels = []
        
    def detect_fractal_pivots(self):
        """
        Enhanced fractal detection using Bill Williams method
        with volume confirmation
        """
        window = self.lookback_window
        swing_highs = []
        swing_lows = []
        
        for i in range(window, len(self.df) - window):
            # Get the window of data around current bar
            window_data = self.df.iloc[i - window : i + window + 1]
            current_high = self.df['High'].iat[i]
            current_low = self.df['Low'].iat[i]
            current_vol = self.df['Volume'].iat[i]
            
            # Fractal High: current high is highest in the window
            if current_high == window_data['High'].max():
                # Volume confirmation: current volume should be above average
                avg_vol = window_data['Volume'].mean()
                volume_strength = current_vol / avg_vol if avg_vol > 0 else 1
                
                swing_highs.append({
                    'price': float(current_high),
                    'index': i,
                    'timestamp': self.df.index[i],
                    'volume_strength': volume_strength,
                    'type': 'resistance'
                })
            
            # Fractal Low: current low is lowest in the window  
            if current_low == window_data['Low'].min():
                avg_vol = window_data['Volume'].mean()
                volume_strength = current_vol / avg_vol if avg_vol > 0 else 1
                
                swing_lows.append({
                    'price': float(current_low),
                    'index': i,
                    'timestamp': self.df.index[i],
                    'volume_strength': volume_strength,
                    'type': 'support'
                })
        
        return swing_highs + swing_lows
    
    def calculate_pivot_points(self):
        """
        Calculate traditional pivot points for additional S/R levels
        """
        # Use last complete day/period for pivot calculation
        last_high = self.df['High'].iloc[-1]
        last_low = self.df['Low'].iloc[-1]
        last_close = self.df['Close'].iloc[-1]
        
        # Traditional Pivot Point formula
        pivot = (last_high + last_low + last_close) / 3
        
        # Support and Resistance levels
        r1 = (2 * pivot) - last_low
        r2 = pivot + (last_high - last_low)
        r3 = last_high + 2 * (pivot - last_low)
        
        s1 = (2 * pivot) - last_high
        s2 = pivot - (last_high - last_low)
        s3 = last_low - 2 * (last_high - pivot)
        
        pivot_levels = [
            {'price': float(r3), 'type': 'resistance', 'strength': 3, 'source': 'pivot_r3'},
            {'price': float(r2), 'type': 'resistance', 'strength': 2, 'source': 'pivot_r2'},
            {'price': float(r1), 'type': 'resistance', 'strength': 1, 'source': 'pivot_r1'},
            {'price': float(pivot), 'type': 'pivot', 'strength': 4, 'source': 'pivot'},
            {'price': float(s1), 'type': 'support', 'strength': 1, 'source': 'pivot_s1'},
            {'price': float(s2), 'type': 'support', 'strength': 2, 'source': 'pivot_s2'},
            {'price': float(s3), 'type': 'support', 'strength': 3, 'source': 'pivot_s3'},
        ]
        
        return pivot_levels
    
    def test_level_strength(self, level_price, tolerance=0.001):
        """
        Test how many times price has tested a level and with what volume
        """
        touches = 0
        total_volume = 0
        test_details = []
        
        for i in range(len(self.df)):
            high = self.df['High'].iat[i]
            low = self.df['Low'].iat[i] 
            volume = self.df['Volume'].iat[i]
            
            # Check if price tested the level (within tolerance)
            if (low <= level_price * (1 + tolerance) and 
                high >= level_price * (1 - tolerance)):
                touches += 1
                total_volume += volume
                test_details.append({
                    'index': i,
                    'timestamp': self.df.index[i],
                    'volume': volume
                })
        
        avg_volume_at_tests = total_volume / touches if touches > 0 else 0
        overall_avg_volume = self.df['Volume'].mean()
        volume_ratio = avg_volume_at_tests / overall_avg_volume if overall_avg_volume > 0 else 1
        
        return {
            'touches': touches,
            'volume_ratio': volume_ratio,
            'test_details': test_details
        }
    
    def merge_and_score_levels(self, all_levels):
        """
        Merge nearby levels and score them based on multiple factors
        """
        # Sort levels by price
        all_levels.sort(key=lambda x: x['price'])
        
        merged_levels = []
        i = 0
        
        while i < len(all_levels):
            current_level = all_levels[i]
            cluster = [current_level]
            
            # Find all levels within merge threshold
            j = i + 1
            while j < len(all_levels):
                if (abs(all_levels[j]['price'] - current_level['price']) / 
                    current_level['price'] < self.merge_threshold):
                    cluster.append(all_levels[j])
                    j += 1
                else:
                    break
            
            # Calculate merged level properties
            avg_price = sum(level['price'] for level in cluster) / len(cluster)
            
            # Test the merged level strength
            strength_data = self.test_level_strength(avg_price)
            
            # Calculate composite strength score
            volume_score = min(strength_data['volume_ratio'], 3.0)  # Cap at 3x
            touch_score = min(strength_data['touches'], 10) / 10 * 5  # Max 5 points
            cluster_size_score = min(len(cluster), 5) / 5 * 2  # Max 2 points
            
            # Volume strength from fractals
            vol_strength_score = 0
            if cluster[0].get('volume_strength'):
                vol_strength_score = min(cluster[0]['volume_strength'], 2.0)
            
            composite_score = volume_score + touch_score + cluster_size_score + vol_strength_score
            
            merged_level = {
                'price': avg_price,
                'type': cluster[0]['type'],
                'strength_score': composite_score,
                'touches': strength_data['touches'],
                'volume_ratio': strength_data['volume_ratio'],
                'cluster_size': len(cluster),
                'test_details': strength_data['test_details']
            }
            
            merged_levels.append(merged_level)
            i = j
        
        return merged_levels
    
    def get_top_sr_levels(self, num_levels=4):
        """
        Get top support and resistance levels based on comprehensive analysis
        """
        # Get fractal pivots
        fractal_levels = self.detect_fractal_pivots()
        
        # Get pivot point levels  
        pivot_levels = self.calculate_pivot_points()
        
        # Combine all levels
        all_levels = fractal_levels + pivot_levels
        
        if not all_levels:
            raise RuntimeError("No support/resistance levels detected")
        
        # Merge and score levels
        merged_levels = self.merge_and_score_levels(all_levels)
        
        # Separate by type and sort by strength
        supports = [l for l in merged_levels if l['type'] == 'support']
        resistances = [l for l in merged_levels if l['type'] == 'resistance']
        
        supports.sort(key=lambda x: x['strength_score'], reverse=True)
        resistances.sort(key=lambda x: x['strength_score'], reverse=True)
        
        return {
            'supports': supports[:num_levels],
            'resistances': resistances[:num_levels],
            'all_levels': merged_levels
        }

# === MAIN EXECUTION ===
def create_enhanced_chart(file_path):
    # Load data
    df = pd.read_csv(file_path)
    
    # Find datetime column and set as index
    date_col = None
    for col in ['Timestamp', 'Date', 'Datetime', 'Time']:
        if col in df.columns:
            df[col] = pd.to_datetime(df[col])
            df.set_index(col, inplace=True)
            date_col = col
            break
    
    if date_col is None:
        raise ValueError("No suitable date column found")
    
    # Keep only OHLCV columns
    required_cols = ['Open', 'High', 'Low', 'Close', 'Volume']
    missing_cols = [c for c in required_cols if c not in df.columns]
    if missing_cols:
        raise ValueError(f"Missing required columns: {missing_cols}")
    
    df = df[required_cols].copy()
    
    # Calculate EMAs
    df['EMA9'] = df['Close'].ewm(span=9, adjust=False).mean()
    df['EMA15'] = df['Close'].ewm(span=15, adjust=False).mean()
    
    # Enhanced S/R Detection
    sr_detector = EnhancedSRDetector(df)
    sr_data = sr_detector.get_top_sr_levels(num_levels=4)
    
    # Create Plotly chart
    fig = go.Figure()
    
    # Candlesticks
    fig.add_trace(go.Candlestick(
        x=df.index,
        open=df['Open'],
        high=df['High'],
        low=df['Low'],
        close=df['Close'],
        name='Price',
        increasing_line_color='black',
        decreasing_line_color='gray'
    ))
    
    # EMAs
    fig.add_trace(go.Scatter(
        x=df.index, y=df['EMA9'],
        mode='lines', line=dict(color='orange', width=1),
        name='EMA 9'
    ))
    fig.add_trace(go.Scatter(
        x=df.index, y=df['EMA15'],
        mode='lines', line=dict(color='green', width=1),
        name='EMA 15'
    ))
    
    # Enhanced Support Lines
    for i, level in enumerate(sr_data['supports'], 1):
        line_width = max(1, min(4, level['strength_score'] / 2))  # Width based on strength
        opacity = max(0.3, min(1.0, level['strength_score'] / 10))
        
        fig.add_hline(
            y=level['price'],
            line=dict(color='blue', dash='dash', width=line_width),
            annotation_text=f"S{i}: {level['price']:.2f} (Score: {level['strength_score']:.1f}, Tests: {level['touches']})",
            annotation_position='bottom left',
            opacity=opacity
        )
    
    # Enhanced Resistance Lines  
    for i, level in enumerate(sr_data['resistances'], 1):
        line_width = max(1, min(4, level['strength_score'] / 2))
        opacity = max(0.3, min(1.0, level['strength_score'] / 10))
        
        fig.add_hline(
            y=level['price'],
            line=dict(color='red', dash='dash', width=line_width),
            annotation_text=f"R{i}: {level['price']:.2f} (Score: {level['strength_score']:.1f}, Tests: {level['touches']})",
            annotation_position='top left',
            opacity=opacity
        )
    
    fig.update_layout(
        title="Enhanced S/R Detection: Fractal Pivots + Volume + Touch Analysis",
        xaxis_title="Date",
        yaxis_title="Price", 
        legend=dict(orientation='h', yanchor='bottom', y=1.02, xanchor='right', x=1),
        margin=dict(l=40, r=40, t=80, b=40),
        height=700
    )
    
    return fig, sr_data

# Usage example:
file_path = r'C:\Users\sunil\Desktop\project1\PROJECT21\Real-Time\2025-06-02T06-05_export.csv'
fig, sr_levels = create_enhanced_chart(file_path)
fig.show()

# Print level analysis
# for level in sr_levels['supports']:
#     print(f"Support {level['price']:.2f}: Score={level['strength_score']:.1f}, Tests={level['touches']}, Vol Ratio={level['volume_ratio']:.2f}")