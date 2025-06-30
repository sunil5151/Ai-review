import plotly.graph_objects as go
import plotly.subplots as sp
import streamlit as st
import pandas as pd

import plotly.graph_objects as go
from plotly import subplots as sp # Assuming sp is an alias for plotly.subplots
# If you use Streamlit, you might have: import streamlit as st at the top of your file.

def plot_technical_chart(df, gemini_trend=None, gemini_explanation=None, market_structure=None, trades=None):
    """Create enhanced chart with technical indicators, AI analysis, market structure, trades, and interactive Y-axis controls"""
    if df.empty:
        # st.warning("Cannot plot chart with empty data.") # Assuming st is Streamlit context
        print("Warning: Cannot plot chart with empty data.") # Fallback for non-Streamlit
        return go.Figure()

    fig = sp.make_subplots(
        rows=5, cols=1,
        row_heights=[0.4, 0.15, 0.15, 0.15, 0.15],
        vertical_spacing=0.03,
        subplot_titles=("OHLC & EMAs with Swing Points & Trades", "Volume", "RSI (14)", "MACD", "ADX"), # Updated title for clarity
        specs=[[{"secondary_y": False}],
               [{"secondary_y": False}],
               [{"secondary_y": False}],
               [{"secondary_y": False}],
               [{"secondary_y": False}]]
    )

    # OHLC Chart
    fig.add_trace(
        go.Candlestick(
            x=df.time, open=df.open, high=df.high,
            low=df.low, close=df.close, name="OHLC",
            showlegend=True
        ),
        row=1, col=1
    )

    # Add EMAs with better styling
    ema_configs = [
        ('ema12', 'blue', 2, 'EMA 12'),
        ('ema26', 'orange', 2, 'EMA 26'),
        ('ema50', 'green', 2, 'EMA 50'),
        ('ema200', 'red', 3, 'EMA 200')
    ]

    for ema, color, width, name in ema_configs:
        if ema in df.columns:
            fig.add_trace(
                go.Scatter(
                    x=df.time, y=df[ema],
                    name=name,
                    line=dict(color=color, width=width),
                    opacity=0.8,
                    showlegend=True
                ),
                row=1, col=1
            )

    # Add market structure annotations if available
    if market_structure and 'swing_points' in market_structure:
        swing_points = market_structure['swing_points']

        # Plot Higher Highs
        for hh in swing_points.get('higher_highs', []):
            fig.add_trace(
                go.Scatter(
                    x=[hh['timestamp']],
                    y=[hh['price']],
                    mode='markers+text',
                    marker=dict(
                        symbol='triangle-up',
                        size=15,
                        color='lime',
                        line=dict(color='darkgreen', width=2)
                    ),
                    text=['HH'],
                    textposition='top center',
                    name='Higher High',
                    showlegend=False
                ), row=1, col=1
            )

        # Plot Lower Lows
        for ll in swing_points.get('lower_lows', []):
            fig.add_trace(
                go.Scatter(
                    x=[ll['timestamp']],
                    y=[ll['price']],
                    mode='markers+text',
                    marker=dict(
                        symbol='triangle-down',
                        size=15,
                        color='red',
                        line=dict(color='darkred', width=2)
                    ),
                    text=['LL'],
                    textposition='bottom center',
                    name='Lower Low',
                    showlegend=False
                ), row=1, col=1
            )

    # Add trade entry visualization if provided
    if trades:
        for trade in trades:
            marker_color = 'green' if trade['direction'] == 'long' else 'red'
            marker_symbol = 'triangle-up' if trade['direction'] == 'long' else 'triangle-down'

            fig.add_trace(
                go.Scatter(
                    x=[df.loc[trade['idx'], 'time']],
                    y=[trade['price']],
                    mode='markers',
                    marker=dict(
                        symbol=marker_symbol,
                        size=12,
                        color=marker_color,
                        line=dict(width=2)
                    ),
                    name=f"{trade['direction'].title()} Entry",
                    showlegend=True
                ), row=1, col=1
            )

    # Add Volume with better colors
    colors_volume = ['red' if c < o else 'green' for c, o in zip(df.close, df.open)]
    fig.add_trace(
        go.Bar(
            x=df.time, y=df.volume,
            name='Volume',
            marker_color=colors_volume, # Renamed to avoid conflict with ema_configs loop variable
            opacity=0.7,
            showlegend=True
        ),
        row=2, col=1
    )

    # Add RSI with overbought/oversold zones
    if 'rsi' in df.columns:
        fig.add_trace(
            go.Scatter(
                x=df.time, y=df.rsi,
                name='RSI',
                line=dict(color='purple', width=2),
                showlegend=True
            ),
            row=3, col=1
        )

        # Add RSI levels
        fig.add_hline(y=70, line_dash="dash", line_color="red", row=3, col=1, opacity=0.7)
        fig.add_hline(y=50, line_dash="dot", line_color="gray", row=3, col=1, opacity=0.5)
        fig.add_hline(y=30, line_dash="dash", line_color="green", row=3, col=1, opacity=0.7)

        # Add RSI zones
        fig.add_hrect(y0=70, y1=100, fillcolor="red", opacity=0.1, row=3, col=1, layer="below")
        fig.add_hrect(y0=0, y1=30, fillcolor="green", opacity=0.1, row=3, col=1, layer="below")


    # Add MACD with histogram
    if all(col in df.columns for col in ['macd', 'signal_line']):
        fig.add_trace(
            go.Scatter(
                x=df.time, y=df.macd,
                name='MACD',
                line=dict(color='blue', width=2),
                showlegend=True
            ),
            row=4, col=1
        )
        fig.add_trace(
            go.Scatter(
                x=df.time, y=df.signal_line,
                name='Signal',
                line=dict(color='orange', width=2),
                showlegend=True
            ),
            row=4, col=1
        )

        # Add MACD histogram if available
        if 'macd_hist' in df.columns:
            colors_macd_hist = ['green' if val >= 0 else 'red' for val in df.macd_hist] # Renamed
            fig.add_trace(
                go.Bar(
                    x=df.time, y=df.macd_hist,
                    name='MACD Histogram',
                    marker_color=colors_macd_hist, # Use renamed variable
                    opacity=0.6,
                    showlegend=True
                ),
                row=4, col=1
            )

        # Add zero line
        fig.add_hline(y=0, line_dash="dot", line_color="gray", row=4, col=1, opacity=0.7)

    # Add ADX with directional indicators
    if 'adx' in df.columns:
        fig.add_trace(
            go.Scatter(
                x=df.time, y=df.adx,
                name='ADX',
                line=dict(color='black', width=3),
                showlegend=True
            ),
            row=5, col=1
        )

        if 'plus_di' in df.columns:
            fig.add_trace(
                go.Scatter(
                    x=df.time, y=df.plus_di,
                    name='+DI',
                    line=dict(color='green', width=2),
                    showlegend=True
                ),
                row=5, col=1
            )
        if 'minus_di' in df.columns:
            fig.add_trace(
                go.Scatter(
                    x=df.time, y=df.minus_di,
                    name='-DI',
                    line=dict(color='red', width=2),
                    showlegend=True
                ),
                row=5, col=1
            )

        # Add ADX strength levels
        fig.add_hline(y=25, line_dash="dash", line_color="orange", row=5, col=1, opacity=0.7)
        fig.add_hline(y=50, line_dash="dash", line_color="red", row=5, col=1, opacity=0.7)

    # Add AI analysis annotations if available (Gemini Trend)
    if gemini_trend:
        trend_colors = {
            'uptrend': 'green',
            'downtrend': 'red',
            'sideways': 'orange'
        }

        fig.add_annotation(
            x=df.iloc[-1].time,
            y=df.iloc[-1].close * 1.02, # Position above the last close price
            text=f"🤖 AI Trend: {gemini_trend.upper()}",
            showarrow=True,
            arrowhead=2,
            arrowcolor=trend_colors.get(gemini_trend.lower(), 'blue'), # Use .lower() for case-insensitivity
            bgcolor='rgba(0,0,0,0.8)',
            font=dict(color="white", size=12),
            row=1, col=1,
            ax=0, # Horizontal arrow
            ay=-40 # Adjust vertical position of arrow tail
        )

    # Enhanced layout with improved interactivity
    fig.update_layout(
        height=900,
        showlegend=True,
        template='plotly_white',
        xaxis_rangeslider_visible=False,
        title={
            'text': f"Technical Analysis Dashboard - {df.iloc[-1].time if not df.empty else 'No Data'}",
            'x': 0.5,
            'xanchor': 'center'
        },
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1
        ),
        dragmode='pan',
        selectdirection='any',
        modebar=dict(
            bgcolor='rgba(255,255,255,0.8)',
            color='rgba(0,0,0,0.8)',
            activecolor='rgba(0,100,200,0.8)'
        )
    )

    # Configure interactive features for all subplots
    for i in range(1, 6):
        fig.update_xaxes(
            showgrid=True,
            gridwidth=1,
            gridcolor='lightgray',
            fixedrange=False,
            showspikes=True,
            spikecolor="gray",
            spikesnap="cursor",
            spikemode="across",
            spikethickness=1,
            row=i, col=1
        )

        y_axis_config = dict(
            showgrid=True,
            gridwidth=1,
            gridcolor='lightgray',
            fixedrange=False,
            showspikes=True,
            spikecolor="gray",
            spikesnap="cursor",
            spikemode="across", # Changed from 'marker' for y-axis spikes
            spikethickness=1,
            autorange=True, # Default to autorange
            row=i, col=1
        )
        if i == 1 and not df.empty: # Specific range for the main OHLC chart
            min_low = df['low'].min()
            max_high = df['high'].max()
            padding = (max_high - min_low) * 0.05 # Add some padding
            y_axis_config['range'] = [min_low - padding, max_high + padding]
            y_axis_config['autorange'] = False # Disable autorange if range is set

        fig.update_yaxes(**y_axis_config)


    # Add custom configuration for better chart interaction
    config = {
        'displayModeBar': True,
        'displaylogo': False,
        'modeBarButtonsToAdd': [
            'drawline',
            'drawopenpath',
            'drawclosedpath',
            'drawcircle',
            'drawrect',
            'eraseshape'
        ],
        'modeBarButtonsToRemove': [],
        'toImageButtonOptions': {
            'format': 'png',
            'filename': 'technical_chart',
            'height': 900,
            'width': 1200,
            'scale': 1
        },
        'scrollZoom': True,
        'doubleClick': 'reset+autosize',
        'showTips': True
    }

    # Store config in figure for use in Streamlit or direct plotting
    # fig.show(config=config) # If you want to show it directly
    fig._config = config # For Streamlit st.plotly_chart(fig, config=fig._config)

    return fig

def add_zoom_controls_to_chart(fig, df):
    """Add custom zoom controls and price range buttons"""
    if df.empty:
        return fig
    
    # Calculate price ranges for quick zoom buttons
    price_data = df['close'].dropna()
    if len(price_data) == 0:
        return fig
        
    current_price = price_data.iloc[-1]
    price_min = price_data.min()
    price_max = price_data.max()
    price_range = price_max - price_min
    
    # Add range buttons for different price zoom levels
    fig.update_layout(
        updatemenus=[
            dict(
                type="buttons",
                direction="left",
                buttons=list([
                    dict(
                        args=[{"yaxis.range": [price_min, price_max]}],
                        label="Full Range",
                        method="relayout"
                    ),
                    dict(
                        args=[{"yaxis.range": [current_price - price_range*0.1, current_price + price_range*0.1]}],
                        label="±10%",
                        method="relayout"
                    ),
                    dict(
                        args=[{"yaxis.range": [current_price - price_range*0.05, current_price + price_range*0.05]}],
                        label="±5%",
                        method="relayout"
                    ),
                    dict(
                        args=[{"yaxis.range": [current_price - price_range*0.02, current_price + price_range*0.02]}],
                        label="±2%",
                        method="relayout"
                    ),
                ]),
                pad={"r": 10, "t": 10},
                showactive=True,
                x=0.01,
                xanchor="left",
                y=0.95,
                yanchor="top"
            ),
        ]
    )
    
    return fig

def create_interactive_chart_with_controls(df, gemini_trend=None, gemini_explanation=None, code_trend=None):
    """Create chart with enhanced interactive controls"""
    
    # Create base chart
    fig = plot_technical_chart(df, gemini_trend, gemini_explanation, code_trend)
    
    # Add zoom controls
    fig = add_zoom_controls_to_chart(fig, df)
    
    # Add additional interactive features
    fig.update_layout(
        # Add range slider at the bottom (hidden by default, can be toggled)
        xaxis=dict(
            rangeslider=dict(
                visible=False,  # Hidden by default
                thickness=0.1
            ),
            type='date'
        ),
        # Enable crossfilter interactions
        hovermode='x unified',
        # Add annotations for user guidance
        annotations=[
            dict(
                text="💡 Use mouse wheel to zoom Y-axis | Drag to pan | Double-click to reset",
                showarrow=False,
                xref="paper", yref="paper",
                x=0.5, y=-0.1,
                xanchor='center', yanchor='top',
                font=dict(size=12, color="gray")
            )
        ]
    )
    
    return fig

def add_trade_entries_to_chart(fig, df, trades):
    """Add trade entry points to the existing chart"""
    if not trades or df.empty:
        return fig
    
    # Separate long and short entries
    long_entries = [t for t in trades if t['direction'] == 'long']
    short_entries = [t for t in trades if t['direction'] == 'short']
    
    # Add long entry markers
    if long_entries:
        long_times = [df.loc[t['idx'], 'time'] for t in long_entries if t['idx'] in df.index]
        long_prices = [t['price'] for t in long_entries if t['idx'] in df.index]
        
        fig.add_trace(
            go.Scatter(
                x=long_times,
                y=long_prices,
                mode='markers',
                marker=dict(
                    symbol='triangle-up',
                    size=12,
                    color='green',
                    line=dict(width=2, color='darkgreen')
                ),
                name='Long Entry',
                hovertemplate='<b>Long Entry</b><br>Time: %{x}<br>Price: %{y}<extra></extra>'
            ),
            row=1, col=1
        )
    
    # Add short entry markers
    if short_entries:
        short_times = [df.loc[t['idx'], 'time'] for t in short_entries if t['idx'] in df.index]
        short_prices = [t['price'] for t in short_entries if t['idx'] in df.index]
        
        fig.add_trace(
            go.Scatter(
                x=short_times,
                y=short_prices,
                mode='markers',
                marker=dict(
                    symbol='triangle-down',
                    size=12,
                    color='red',
                    line=dict(width=2, color='darkred')
                ),
                name='Short Entry',
                hovertemplate='<b>Short Entry</b><br>Time: %{x}<br>Price: %{y}<extra></extra>'
            ),
            row=1, col=1
        )
    
    return fig

def add_swing_annotations_to_chart(fig, swing_data, df):
    """Add swing point annotations to existing plotly chart"""
    
    # Add Higher Highs (Green triangles pointing up)
    if swing_data['higher_highs']:
        hh_x = [point['timestamp'] for point in swing_data['higher_highs']]
        hh_y = [point['price'] for point in swing_data['higher_highs']]
        
        fig.add_trace(go.Scatter(
            x=hh_x,
            y=hh_y,
            mode='markers+text',
            marker=dict(
                symbol='triangle-up',
                size=15,
                color='lime',
                line=dict(color='darkgreen', width=2)
            ),
            text=['HH'] * len(hh_x),
            textposition='top center',
            textfont=dict(color='darkgreen', size=12, family='Arial Black'),
            name=f'Higher Highs ({len(hh_x)})',
            showlegend=True,
            hovertemplate='<b>Higher High</b><br>Price: ₹%{y:.2f}<br>Time: %{x}<extra></extra>'
        ), row=1, col=1)
    
    # Add Lower Lows (Red triangles pointing down)
    if swing_data['lower_lows']:
        ll_x = [point['timestamp'] for point in swing_data['lower_lows']]
        ll_y = [point['price'] for point in swing_data['lower_lows']]
        
        fig.add_trace(go.Scatter(
            x=ll_x,
            y=ll_y,
            mode='markers+text',
            marker=dict(
                symbol='triangle-down',
                size=15,
                color='red',
                line=dict(color='darkred', width=2)
            ),
            text=['LL'] * len(ll_x),
            textposition='bottom center',
            textfont=dict(color='darkred', size=12, family='Arial Black'),
            name=f'Lower Lows ({len(ll_x)})',
            showlegend=True,
            hovertemplate='<b>Lower Low</b><br>Price: ₹%{y:.2f}<br>Time: %{x}<extra></extra>'
        ), row=1, col=1)
    
    # Add Higher Lows (Blue circles)
    if swing_data['higher_lows']:
        hl_x = [point['timestamp'] for point in swing_data['higher_lows']]
        hl_y = [point['price'] for point in swing_data['higher_lows']]
        
        fig.add_trace(go.Scatter(
            x=hl_x,
            y=hl_y,
            mode='markers+text',
            marker=dict(
                symbol='circle',
                size=12,
                color='lightblue',
                line=dict(color='blue', width=2)
            ),
            text=['HL'] * len(hl_x),
            textposition='bottom center',
            textfont=dict(color='blue', size=10, family='Arial Bold'),
            name=f'Higher Lows ({len(hl_x)})',
            showlegend=True,
            hovertemplate='<b>Higher Low</b><br>Price: ₹%{y:.2f}<br>Time: %{x}<extra></extra>'
        ), row=1, col=1)
    
    # Add Lower Highs (Orange circles)
    if swing_data['lower_highs']:
        lh_x = [point['timestamp'] for point in swing_data['lower_highs']]
        lh_y = [point['price'] for point in swing_data['lower_highs']]
        
        fig.add_trace(go.Scatter(
            x=lh_x,
            y=lh_y,
            mode='markers+text',
            marker=dict(
                symbol='circle',
                size=12,
                color='orange',
                line=dict(color='darkorange', width=2)
            ),
            text=['LH'] * len(lh_x),
            textposition='top center',
            textfont=dict(color='darkorange', size=10, family='Arial Bold'),
            name=f'Lower Highs ({len(lh_x)})',
            showlegend=True,
            hovertemplate='<b>Lower High</b><br>Price: ₹%{y:.2f}<br>Time: %{x}<extra></extra>'
        ), row=1, col=1)
    
    # Add trend lines for better visualization
    add_swing_trend_lines(fig, swing_data)
    
    return fig

def add_swing_trend_lines(fig, swing_data):
    """Add trend lines connecting swing points"""
    
    # Add Higher Highs trend line
    if len(swing_data['higher_highs']) >= 2:
        hh_points = swing_data['higher_highs']
        fig.add_trace(go.Scatter(
            x=[point['timestamp'] for point in hh_points],
            y=[point['price'] for point in hh_points],
            mode='lines',
            line=dict(color='green', width=2, dash='dot'),
            name='HH Trend Line',
            showlegend=False,
            hoverinfo='skip',
            opacity=0.7
        ), row=1, col=1)
    
    # Add Lower Lows trend line
    if len(swing_data['lower_lows']) >= 2:
        ll_points = swing_data['lower_lows']
        fig.add_trace(go.Scatter(
            x=[point['timestamp'] for point in ll_points],
            y=[point['price'] for point in ll_points],
            mode='lines',
            line=dict(color='red', width=2, dash='dot'),
            name='LL Trend Line',
            showlegend=False,
            hoverinfo='skip',
            opacity=0.7
        ), row=1, col=1)

def add_ai_analysis_annotations(fig, df, gemini_trend, gemini_explanation, code_trend):
    """Add AI analysis results as annotations on the chart"""
    
    if not df.empty:
        latest_price = df.iloc[-1]['close']
        latest_time = df.iloc[-1]['time']
        
        # Determine annotation color based on trend
        trend_colors = {
            'uptrend': 'green',
            'downtrend': 'red', 
            'sideways': 'orange'
        }
        
        # Add Gemini AI annotation
        if gemini_trend:
            fig.add_annotation(
                x=latest_time,
                y=latest_price * 1.02,
                text=f"🤖 AI: {gemini_trend.upper()}",
                showarrow=True,
                arrowhead=2,
                arrowcolor=trend_colors.get(gemini_trend, 'blue'),
                bgcolor=trend_colors.get(gemini_trend, 'blue'),
                bordercolor="white",
                borderwidth=2,
                font=dict(color="white", size=12),
                row=1, col=1
            )
        
        # Add Code Logic annotation
        if code_trend:
            fig.add_annotation(
                x=latest_time,
                y=latest_price * 0.98,
                text=f"📊 Code: {code_trend.upper()}",
                showarrow=True,
                arrowhead=2,
                arrowcolor=trend_colors.get(code_trend, 'purple'),
                bgcolor=trend_colors.get(code_trend, 'purple'),
                bordercolor="white",
                borderwidth=2,
                font=dict(color="white", size=12),
                row=1, col=1
            )

def create_swing_summary_chart(swing_analysis):
    """Create a separate chart showing swing point summary"""
    
    if not swing_analysis:
        return go.Figure()
    
    summary = swing_analysis['summary']
    
    # Create bar chart of swing point counts
    categories = ['Higher Highs', 'Lower Lows', 'Higher Lows', 'Lower Highs']
    values = [
        summary['higher_highs_count'],
        summary['lower_lows_count'], 
        summary['higher_lows_count'],
        summary['lower_highs_count']
    ]
    colors = ['green', 'red', 'blue', 'orange']
    
    fig = go.Figure(data=[
        go.Bar(
            x=categories,
            y=values,
            marker_color=colors,
            text=values,
            textposition='auto',
            name='Swing Point Counts'
        )
    ])
    
    fig.update_layout(
        title='Swing Point Analysis Summary',
        xaxis_title='Swing Point Type',
        yaxis_title='Count',
        height=400,
        template='plotly_white'
    )
    
    return fig