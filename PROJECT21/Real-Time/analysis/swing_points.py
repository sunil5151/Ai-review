import pandas as pd
import numpy as np
from scipy.signal import argrelextrema
import plotly.graph_objects as go
from plotly.subplots import make_subplots

def find_swing_points_improved(df, lookback=5, min_pct_change=0.5):
    """
    Improved swing point detection with minimum significance filter
    """
    if df.empty or len(df) < lookback * 2:
        return {
            'swing_highs': [],
            'swing_lows': [],
            'higher_highs': [],
            'lower_lows': [],
            'higher_lows': [],
            'lower_highs': []
        }
    
    # Find local maxima and minima
    high_indices = argrelextrema(df['high'].values, np.greater, order=lookback)[0]
    low_indices = argrelextrema(df['low'].values, np.less, order=lookback)[0]
    
    swing_highs = []
    swing_lows = []
    
    # Calculate average price for percentage comparison
    avg_price = df['close'].mean()
    
    for idx in high_indices:
        if idx < len(df):
            current_high = df.iloc[idx]['high']
            
            # Check if this high is significant compared to nearby prices
            start_idx = max(0, idx - lookback)
            end_idx = min(len(df), idx + lookback + 1)
            local_prices = df.iloc[start_idx:end_idx]['high']
            
            # Must be significantly higher than local average
            local_avg = local_prices.mean()
            pct_diff = ((current_high - local_avg) / local_avg) * 100
            
            if pct_diff >= min_pct_change:
                swing_highs.append({
                    'index': idx,
                    'timestamp': df.index[idx],
                    'price': current_high,
                    'type': 'swing_high',
                    'significance': pct_diff
                })
    
    for idx in low_indices:
        if idx < len(df):
            current_low = df.iloc[idx]['low']
            
            # Check if this low is significant
            start_idx = max(0, idx - lookback)
            end_idx = min(len(df), idx + lookback + 1)
            local_prices = df.iloc[start_idx:end_idx]['low']
            
            local_avg = local_prices.mean()
            pct_diff = ((local_avg - current_low) / local_avg) * 100
            
            if pct_diff >= min_pct_change:
                swing_lows.append({
                    'index': idx,
                    'timestamp': df.index[idx],
                    'price': current_low,
                    'type': 'swing_low',
                    'significance': pct_diff
                })
    
    # Sort by index
    swing_highs = sorted(swing_highs, key=lambda x: x['index'])
    swing_lows = sorted(swing_lows, key=lambda x: x['index'])
    
    return {
        'swing_highs': swing_highs,
        'swing_lows': swing_lows,
        'higher_highs': [],
        'lower_lows': [],
        'higher_lows': [],
        'lower_highs': []
    }

def identify_swing_patterns_improved(swing_data, min_bars_between=5):
    """
    IMPROVED: Identify patterns by comparing with ALL previous significant points
    """
    swing_highs = swing_data['swing_highs']
    swing_lows = swing_data['swing_lows']
    
    higher_highs = []
    lower_highs = []
    higher_lows = []
    lower_lows = []
    
    # IMPROVED: Compare with ALL previous significant swing points
    for i in range(1, len(swing_highs)):
        current_high = swing_highs[i]
        
        # Find the most recent significant high before this one
        reference_high = None
        for j in range(i-1, -1, -1):
            candidate = swing_highs[j]
            bars_between = current_high['index'] - candidate['index']
            
            if bars_between >= min_bars_between:
                reference_high = candidate
                break
        
        if reference_high:
            price_diff_pct = ((current_high['price'] - reference_high['price']) / reference_high['price']) * 100
            
            # More strict criteria for Higher High
            if price_diff_pct > 0.3:  # At least 0.3% higher
                # Check if it's higher than MOST recent significant highs
                recent_highs = [h['price'] for h in swing_highs[max(0, i-3):i]]
                if current_high['price'] > max(recent_highs) if recent_highs else True:
                    higher_highs.append({
                        **current_high,
                        'reference_point': reference_high,
                        'price_diff_pct': price_diff_pct
                    })
            elif price_diff_pct < -0.3:  # At least 0.3% lower
                lower_highs.append({
                    **current_high,
                    'reference_point': reference_high,
                    'price_diff_pct': price_diff_pct
                })
    
    # Same improved logic for lows
    for i in range(1, len(swing_lows)):
        current_low = swing_lows[i]
        
        reference_low = None
        for j in range(i-1, -1, -1):
            candidate = swing_lows[j]
            bars_between = current_low['index'] - candidate['index']
            
            if bars_between >= min_bars_between:
                reference_low = candidate
                break
        
        if reference_low:
            price_diff_pct = ((reference_low['price'] - current_low['price']) / reference_low['price']) * 100
            
            if price_diff_pct > 0.3:  # Current low is significantly lower
                recent_lows = [l['price'] for l in swing_lows[max(0, i-3):i]]
                if current_low['price'] < min(recent_lows) if recent_lows else True:
                    lower_lows.append({
                        **current_low,
                        'reference_point': reference_low,
                        'price_diff_pct': price_diff_pct
                    })
            elif price_diff_pct < -0.3:  # Current low is higher
                higher_lows.append({
                    **current_low,
                    'reference_point': reference_low,
                    'price_diff_pct': price_diff_pct
                })
    
    swing_data['higher_highs'] = higher_highs
    swing_data['lower_highs'] = lower_highs
    swing_data['higher_lows'] = higher_lows
    swing_data['lower_lows'] = lower_lows
    
    return swing_data

def analyze_swing_points(df, lookback=8, min_pct_change=0.8, min_bars_between=10):
    """
    Complete swing point analysis with improved accuracy
    """
    # Find swing points with improved filtering
    swing_data = find_swing_points_improved(df, lookback, min_pct_change)
    
    # Identify patterns with improved logic
    swing_data = identify_swing_patterns_improved(swing_data, min_bars_between)
    
    # Get enhanced summary
    summary = get_swing_analysis_summary_improved(swing_data)
    
    return {
        'swing_data': swing_data,
        'summary': summary
    }

def get_swing_analysis_summary_improved(swing_data):
    """Enhanced summary with additional metrics"""
    summary = {
        'total_swing_highs': len(swing_data['swing_highs']),
        'total_swing_lows': len(swing_data['swing_lows']),
        'higher_highs_count': len(swing_data['higher_highs']),
        'lower_lows_count': len(swing_data['lower_lows']),
        'higher_lows_count': len(swing_data['higher_lows']),
        'lower_highs_count': len(swing_data['lower_highs']),
        'trend_analysis': 'neutral',
        'trend_strength': 'weak'
    }
    
    # Enhanced trend analysis
    hh_count = summary['higher_highs_count']
    ll_count = summary['lower_lows_count']
    hl_count = summary['higher_lows_count']
    lh_count = summary['lower_highs_count']
    
    # Calculate trend strength
    bullish_signals = hh_count + hl_count
    bearish_signals = ll_count + lh_count
    total_signals = bullish_signals + bearish_signals
    
    if total_signals > 0:
        bullish_ratio = bullish_signals / total_signals
        
        if bullish_ratio >= 0.7:
            summary['trend_analysis'] = 'strong_uptrend'
            summary['trend_strength'] = 'strong'
        elif bullish_ratio >= 0.6:
            summary['trend_analysis'] = 'uptrend'
            summary['trend_strength'] = 'moderate'
        elif bullish_ratio <= 0.3:
            summary['trend_analysis'] = 'strong_downtrend'
            summary['trend_strength'] = 'strong'
        elif bullish_ratio <= 0.4:
            summary['trend_analysis'] = 'downtrend'
            summary['trend_strength'] = 'moderate'
        else:
            summary['trend_analysis'] = 'sideways'
            summary['trend_strength'] = 'weak'
    
    # Add additional metrics
    if swing_data['higher_highs']:
        avg_hh_strength = np.mean([point.get('price_diff_pct', 0) for point in swing_data['higher_highs']])
        summary['avg_higher_high_strength'] = avg_hh_strength
    
    if swing_data['lower_lows']:
        avg_ll_strength = np.mean([point.get('price_diff_pct', 0) for point in swing_data['lower_lows']])
        summary['avg_lower_low_strength'] = avg_ll_strength
    
    return summary
def add_swing_annotations_to_chart(fig, swing_data, df):
    """
    Add swing point annotations to existing plotly chart
    
    Parameters:
    fig: Plotly figure object
    swing_data: Dictionary with swing point data
    df: DataFrame with OHLC data
    
    Returns:
    Updated plotly figure
    """
    
    # Add Higher Highs
    if swing_data['higher_highs']:
        hh_x = [point['timestamp'] for point in swing_data['higher_highs']]
        hh_y = [point['price'] for point in swing_data['higher_highs']]
        
        fig.add_trace(go.Scatter(
            x=hh_x,
            y=hh_y,
            mode='markers+text',
            marker=dict(
                symbol='triangle-up',
                size=12,
                color='green',
                line=dict(color='darkgreen', width=2)
            ),
            text=['HH'] * len(hh_x),
            textposition='top center',
            textfont=dict(color='green', size=10, family='Arial Black'),
            name='Higher Highs',
            showlegend=True,
            hovertemplate='<b>Higher High</b><br>Price: %{y}<br>Time: %{x}<extra></extra>'
        ))
    
    # Add Lower Lows
    if swing_data['lower_lows']:
        ll_x = [point['timestamp'] for point in swing_data['lower_lows']]
        ll_y = [point['price'] for point in swing_data['lower_lows']]
        
        fig.add_trace(go.Scatter(
            x=ll_x,
            y=ll_y,
            mode='markers+text',
            marker=dict(
                symbol='triangle-down',
                size=12,
                color='red',
                line=dict(color='darkred', width=2)
            ),
            text=['LL'] * len(ll_x),
            textposition='bottom center',
            textfont=dict(color='red', size=10, family='Arial Black'),
            name='Lower Lows',
            showlegend=True,
            hovertemplate='<b>Lower Low</b><br>Price: %{y}<br>Time: %{x}<extra></extra>'
        ))
    
    # Add Higher Lows
    if swing_data['higher_lows']:
        hl_x = [point['timestamp'] for point in swing_data['higher_lows']]
        hl_y = [point['price'] for point in swing_data['higher_lows']]
        
        fig.add_trace(go.Scatter(
            x=hl_x,
            y=hl_y,
            mode='markers+text',
            marker=dict(
                symbol='circle',
                size=10,
                color='blue',
                line=dict(color='darkblue', width=2)
            ),
            text=['HL'] * len(hl_x),
            textposition='bottom center',
            textfont=dict(color='blue', size=8, family='Arial'),
            name='Higher Lows',
            showlegend=True,
            hovertemplate='<b>Higher Low</b><br>Price: %{y}<br>Time: %{x}<extra></extra>'
        ))
    
    # Add Lower Highs
    if swing_data['lower_highs']:
        lh_x = [point['timestamp'] for point in swing_data['lower_highs']]
        lh_y = [point['price'] for point in swing_data['lower_highs']]
        
        fig.add_trace(go.Scatter(
            x=lh_x,
            y=lh_y,
            mode='markers+text',
            marker=dict(
                symbol='circle',
                size=10,
                color='orange',
                line=dict(color='darkorange', width=2)
            ),
            text=['LH'] * len(lh_x),
            textposition='top center',
            textfont=dict(color='orange', size=8, family='Arial'),
            name='Lower Highs',
            showlegend=True,
            hovertemplate='<b>Lower High</b><br>Price: %{y}<br>Time: %{x}<extra></extra>'
        ))
    
    # Add trend lines for higher highs and lower lows if there are enough points
    if len(swing_data['higher_highs']) >= 2:
        hh_points = swing_data['higher_highs']
        fig.add_trace(go.Scatter(
            x=[point['timestamp'] for point in hh_points],
            y=[point['price'] for point in hh_points],
            mode='lines',
            line=dict(color='green', width=2, dash='dot'),
            name='HH Trend Line',
            showlegend=False,
            hoverinfo='skip'
        ))
    
    if len(swing_data['lower_lows']) >= 2:
        ll_points = swing_data['lower_lows']
        fig.add_trace(go.Scatter(
            x=[point['timestamp'] for point in ll_points],
            y=[point['price'] for point in ll_points],
            mode='lines',
            line=dict(color='red', width=2, dash='dot'),
            name='LL Trend Line',
            showlegend=False,
            hoverinfo='skip'
        ))
    
    return fig

def create_swing_indicator_subplot(swing_data, df):
    """
    Create a subplot showing swing point strength indicator
    
    Parameters:
    swing_data: Dictionary with swing point data
    df: DataFrame with OHLC data
    
    Returns:
    Plotly trace for swing strength indicator
    """
    
    # Create swing strength indicator
    swing_strength = np.zeros(len(df))
    
    # Mark swing points
    for point in swing_data['higher_highs']:
        if point['index'] < len(swing_strength):
            swing_strength[point['index']] = 2  # Strong bullish
    
    for point in swing_data['higher_lows']:
        if point['index'] < len(swing_strength):
            swing_strength[point['index']] = 1  # Mild bullish
    
    for point in swing_data['lower_highs']:
        if point['index'] < len(swing_strength):
            swing_strength[point['index']] = -1  # Mild bearish
    
    for point in swing_data['lower_lows']:
        if point['index'] < len(swing_strength):
            swing_strength[point['index']] = -2  # Strong bearish
    
    return go.Scatter(
        x=df.index,
        y=swing_strength,
        mode='lines+markers',
        line=dict(color='purple', width=2),
        marker=dict(size=4),
        name='Swing Strength',
        yaxis='y2',
        hovertemplate='<b>Swing Strength</b><br>Value: %{y}<br>Time: %{x}<extra></extra>'
    )
