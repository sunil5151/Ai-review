"""
Main Streamlit app for the Stock Market Dashboard.
"""
import streamlit as st
import pandas as pd
import time
import sys
import os

# Add parent directory to path to import modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.analysis import get_current_analysis
from utils.helpers import format_percentage
from utils.config import REFRESH_INTERVAL_SECONDS

# Set page config
st.set_page_config(
    page_title="Stock Market Dashboard",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Add custom CSS
st.markdown("""
<style>
    .positive { color: green; }
    .negative { color: red; }
    .neutral { color: gray; }
    .main-header { font-size: 2.5rem; font-weight: bold; margin-bottom: 1rem; }
    .sub-header { font-size: 1.5rem; font-weight: bold; margin-bottom: 0.5rem; }
    .disclaimer { font-size: 0.8rem; color: gray; font-style: italic; }
</style>
""", unsafe_allow_html=True)

# Sidebar
st.sidebar.title("Stock Market Dashboard")
st.sidebar.markdown("---")

# Add navigation in sidebar
page = st.sidebar.radio("Navigation", ["Current Analysis", "Live Market Insights", "Settings"])

# Add refresh button and auto-refresh option in sidebar
refresh = st.sidebar.button("Refresh Data")
auto_refresh = st.sidebar.checkbox("Auto-refresh", value=False)
refresh_interval = st.sidebar.slider("Refresh interval (seconds)", 
                                    min_value=30, 
                                    max_value=600, 
                                    value=REFRESH_INTERVAL_SECONDS,
                                    step=30,
                                    disabled=not auto_refresh)

# Add disclaimer in sidebar
st.sidebar.markdown("---")
st.sidebar.markdown("""
<div class="disclaimer">
    <strong>Disclaimer:</strong> This dashboard is for informational purposes only. 
    Always conduct your own research before making investment decisions.
</div>
""", unsafe_allow_html=True)

# Main content
if page == "Current Analysis":
    st.markdown('<div class="main-header">Current Market Analysis</div>', unsafe_allow_html=True)
    
    # Initialize session state for data
    if 'last_refresh' not in st.session_state:
        st.session_state.last_refresh = time.time()
        st.session_state.analysis_data = None
    
    # Check if we need to refresh data
    current_time = time.time()
    if (refresh or 
        st.session_state.analysis_data is None or 
        (auto_refresh and current_time - st.session_state.last_refresh > refresh_interval)):
        
        with st.spinner("Fetching latest market data..."):
            st.session_state.analysis_data = get_current_analysis()
            st.session_state.last_refresh = current_time
    
    # Display last refresh time
    st.markdown(f"Last updated: {pd.to_datetime(st.session_state.last_refresh, unit='s').strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Get data from session state
    analysis_data = st.session_state.analysis_data
    
    if analysis_data:
        # Create columns for layout
        col1, col2 = st.columns([2, 3])
        
        with col1:
            # Market Status
            market_status = analysis_data.get("market_status", "Unknown")
            status_color = "green" if market_status == "Open" else "red"
            st.markdown(f'<div class="sub-header">Market Status: <span style="color:{status_color}">{market_status}</span></div>', 
                        unsafe_allow_html=True)
            
            # Overall Sentiment
            overall_sentiment = analysis_data.get("overall_sentiment", "NEUTRAL")
            sentiment_color = "green" if overall_sentiment == "POSITIVE" else "red" if overall_sentiment == "NEGATIVE" else "gray"
            st.markdown(f'<div class="sub-header">Overall Sentiment: <span style="color:{sentiment_color}">{overall_sentiment}</span></div>', 
                        unsafe_allow_html=True)
            
            # Display indices
            st.markdown('<div class="sub-header">Market Indices</div>', unsafe_allow_html=True)
            indices_df = analysis_data.get("indices", pd.DataFrame())
            
            if not indices_df.empty:
                # Format the percentage change column
                indices_df_display = indices_df.copy()
                indices_df_display['Change (%)'] = indices_df_display['Change (%)'].apply(
                    lambda x: f'<span class="{"positive" if x > 0 else "negative" if x < 0 else "neutral"}">{x:.2f}%</span>'
                )
                
                # Group by region
                for region, group in indices_df.groupby('Region'):
                    st.markdown(f"**{region} Markets**")
                    group_display = group.drop('Region', axis=1).copy()
                    group_display['Change (%)'] = group['Change (%)'].apply(
                        lambda x: f'<span class="{"positive" if x > 0 else "negative" if x < 0 else "neutral"}">{x:.2f}%</span>'
                    )
                    st.write(group_display.to_html(escape=False, index=False), unsafe_allow_html=True)
            else:
                st.info("No indices data available. Please check your API configuration.")
        
        with col2:
            # Display news with sentiment
            st.markdown('<div class="sub-header">Latest Market News</div>', unsafe_allow_html=True)
            news_df = analysis_data.get("news", pd.DataFrame())
            
            if not news_df.empty:
                for idx, row in news_df.iterrows():
                    headline = row['Headline']
                    source = row['Source']
                    sentiment = row.get('Sentiment', 'NEUTRAL')
                    explanation = row.get('Explanation', '')
                    
                    sentiment_color = "green" if sentiment == "POSITIVE" else "red" if sentiment == "NEGATIVE" else "gray"
                    
                    st.markdown(f"""
                    <div style="margin-bottom: 15px; padding: 10px; border-left: 3px solid {sentiment_color};">
                        <div style="font-weight: bold;">{headline}</div>
                        <div style="font-size: 0.8rem; color: gray;">{source}</div>
                        <div style="margin-top: 5px;">
                            <span style="color: {sentiment_color}; font-weight: bold;">{sentiment}</span>: {explanation}
                        </div>
                    </div>
                    """, unsafe_allow_html=True)
            else:
                st.info("No news data available. Please check your API configuration.")
    else:
        st.warning("No data available. Please refresh the dashboard.")

elif page == "Live Market Insights":
    st.markdown('<div class="main-header">Live Market Insights</div>', unsafe_allow_html=True)
    st.info("This feature will be available in Phase 2 of the project.")
    
    # Placeholder for future implementation
    st.markdown("""
    Coming soon:
    - Sector Performance Analysis
    - Top Stock Movers
    - High-Volume Alerts
    """)

elif page == "Settings":
    st.markdown('<div class="main-header">Dashboard Settings</div>', unsafe_allow_html=True)
    
    # API Configuration
    st.subheader("API Configuration")
    st.markdown("""
    To use this dashboard with real data, you need to set up the following API keys:
    
    1. **Gemini API Key** - For sentiment analysis
    2. **News API Key** - For fetching financial news
    3. **Angel One API Key** - For Indian market data (optional)
    
    You can set these keys in the `utils/config.py` file or as environment variables.
    """)
    
    # Display Settings
    st.subheader("Display Settings")
    st.markdown("Customize how data is displayed in the dashboard.")
    
    # Placeholder settings
    st.checkbox("Show charts for indices", value=True)
    st.checkbox("Show sentiment explanations", value=True)
    st.select_slider("Number of news items to display", options=[5, 10, 15, 20], value=10)

# Auto-refresh logic
if auto_refresh:
    time_to_refresh = refresh_interval - (time.time() - st.session_state.last_refresh)
    if time_to_refresh > 0:
        st.markdown(f"Next refresh in: {int(time_to_refresh)} seconds")
        time.sleep(min(time_to_refresh, 1))  # Sleep for at most 1 second to keep UI responsive
        st.experimental_rerun()