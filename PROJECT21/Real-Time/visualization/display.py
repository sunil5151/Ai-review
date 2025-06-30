import streamlit as st
import pandas as pd
from .charts import plot_technical_chart
from analysis.trading import find_entries, backtest
from analysis.swing_points import analyze_swing_points, add_swing_annotations_to_chart
from visualization.charts import add_trade_entries_to_chart
from datetime import datetime

def display_market_analysis_results(candles: pd.DataFrame,
                                  gemini_trend: str,
                                  gemini_explanation: str,
                                  market_structure: dict,
                                  trades: list = None):
    """Display market analysis results in an organized layout"""
    
    # Create columns for layout
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.subheader("🤖 AI Market Analysis")
        
        # Display trend with color coding
        trend_colors = {
            "uptrend": "🟢",
            "downtrend": "🔴",
            "sideways": "🟡"
        }
        trend_emoji = trend_colors.get(gemini_trend.lower(), "⚪")
        st.write(f"**Trend:** {trend_emoji} {gemini_trend.upper()}")
        
        # Display explanation in info box
        st.info(f"💡 {gemini_explanation}")
        
    with col2:
        st.subheader("📊 Market Structure")
        
        if market_structure and 'swing_points' in market_structure:
            swing_points = market_structure['swing_points']
            
            # Create metrics for swing points
            metrics = {
                "Higher Highs": len(swing_points.get('higher_highs', [])),
                "Lower Lows": len(swing_points.get('lower_lows', [])),
                "Higher Lows": len(swing_points.get('higher_lows', [])),
                "Lower Highs": len(swing_points.get('lower_highs', []))
            }
            
            # Display metrics in columns
            mc1, mc2 = st.columns(2)
            with mc1:
                st.metric("🔼 Higher Highs", metrics["Higher Highs"])
                st.metric("🔽 Lower Lows", metrics["Lower Lows"])
            with mc2:
                st.metric("📈 Higher Lows", metrics["Higher Lows"])
                st.metric("📉 Lower Highs", metrics["Lower Highs"])

def display_trade_signals(trades: list, backtest_results: dict = None):
    """Display trade signals and backtest results"""
    if not trades:
        st.info("No trade signals generated yet.")
        return
        
    st.subheader("📈 Trade Signals")
    
    # Create a DataFrame for better display
    trades_df = pd.DataFrame(trades)
    trades_df['time'] = pd.to_datetime(trades_df['time'])
    trades_df['direction'] = trades_df['direction'].str.upper()
    
    # Style the DataFrame
    styled_df = trades_df.style.apply(lambda x: [
        'background-color: rgba(0,255,0,0.2)' if x == 'LONG' else 'background-color: rgba(255,0,0,0.2)'
        for x in x
    ], subset=['direction'])
    
    # Display trades table
    st.dataframe(styled_df)
    
    # Display backtest results if available
    if backtest_results:
        st.subheader("🎯 Backtest Results")
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Win Rate", f"{backtest_results['win_rate']:.1%}")
        with col2:
            st.metric("Total Trades", len(trades))
        with col3:
            st.metric("Profit Factor", f"{backtest_results.get('profit_factor', 0):.2f}")

def display_technical_indicators(df: pd.DataFrame):
    """Display current technical indicator values"""
    if df.empty:
        return
        
    st.subheader("📊 Technical Indicators")
    
    # Get latest values
    latest = df.iloc[-1]
    
    # Create columns for different indicator groups
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown("### Momentum")
        st.metric("RSI", f"{latest['rsi']:.1f}")
        st.metric("MACD", f"{latest['macd']:.2f}")
        st.metric("Signal", f"{latest['signal_line']:.2f}")
        
    with col2:
        st.markdown("### Trend")
        st.metric("ADX", f"{latest['adx']:.1f}")
        if 'plus_di' in df.columns:
            st.metric("+DI", f"{latest['plus_di']:.1f}")
        if 'minus_di' in df.columns:
            st.metric("-DI", f"{latest['minus_di']:.1f}")
            
    with col3:
        st.markdown("### Moving Averages")
        st.metric("EMA12", f"{latest['ema12']:.2f}")
        st.metric("EMA26", f"{latest['ema26']:.2f}")
        if 'ema50' in df.columns:
            st.metric("EMA50", f"{latest['ema50']:.2f}")
def display_swing_analysis_section():
    """Display swing point analysis controls and results"""
    with st.expander("📈 Swing Point Analysis", expanded=True):
        st.subheader("Swing Point Settings")
        
        col1, col2 = st.columns(2)
        
        with col1:
            lookback_period = st.slider("Lookback Period", 3, 15, 5, 
                                      help="Number of bars to look back for swing points")
            show_trend_lines = st.checkbox("Show Trend Lines", True)
        
        with col2:
            show_swing_indicator = st.checkbox("Show Swing Strength Indicator", False)
            auto_analyze_swing = st.checkbox("Auto Analyze Swing Points", True)
        
        return {
            'lookback_period': lookback_period,
            'show_trend_lines': show_trend_lines,
            'show_swing_indicator': show_swing_indicator,
            'auto_analyze_swing': auto_analyze_swing
        }

def display_swing_results(swing_analysis):
    """Display swing point analysis results"""
    if not swing_analysis:
        return
    
    summary = swing_analysis['summary']
    swing_data = swing_analysis['swing_data']
    
    st.subheader("🎯 Swing Point Analysis Results")
    
    # Main metrics
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Higher Highs", summary['higher_highs_count'], 
                 delta="📈" if summary['higher_highs_count'] > 0 else None)
    
    with col2:
        st.metric("Lower Lows", summary['lower_lows_count'],
                 delta="📉" if summary['lower_lows_count'] > 0 else None)
    
    with col3:
        st.metric("Higher Lows", summary['higher_lows_count'],
                 delta="🔵" if summary['higher_lows_count'] > 0 else None)
    
    with col4:
        st.metric("Lower Highs", summary['lower_highs_count'],
                 delta="🔶" if summary['lower_highs_count'] > 0 else None)
    
    # Trend analysis
    col1, col2 = st.columns(2)
    
    with col1:
        trend_colors = {
            'strong_uptrend': '🟢',
            'uptrend': '🟢',
            'strong_downtrend': '🔴', 
            'downtrend': '🔴',
            'ranging': '🟡',
            'neutral': '⚪'
        }
        
        trend_descriptions = {
            'strong_uptrend': 'Strong Uptrend (HH + HL)',
            'uptrend': 'Uptrend',
            'strong_downtrend': 'Strong Downtrend (LL + LH)',
            'downtrend': 'Downtrend', 
            'ranging': 'Range-bound Market',
            'neutral': 'Neutral/Sideways'
        }
        
        trend = summary['trend_analysis']
        st.metric("Trend Analysis", 
                 trend_descriptions.get(trend, 'Unknown'),
                 delta=trend_colors.get(trend, '⚪'))
    
    with col2:
        total_swing_points = summary['total_swing_highs'] + summary['total_swing_lows']
        st.metric("Total Swing Points", total_swing_points)
    
    # Detailed breakdown
    with st.expander("📊 Detailed Swing Point Data", expanded=False):
        if swing_data['higher_highs']:
            st.write("**Higher Highs:**")
            hh_df = pd.DataFrame([
                {
                    'Time': point['timestamp'],
                    'Price': f"{point['price']:.2f}",
                    'Index': point['index']
                } for point in swing_data['higher_highs']
            ])
            st.dataframe(hh_df, use_container_width=True)
        
        if swing_data['lower_lows']:
            st.write("**Lower Lows:**")
            ll_df = pd.DataFrame([
                {
                    'Time': point['timestamp'],
                    'Price': f"{point['price']:.2f}",
                    'Index': point['index']
                } for point in swing_data['lower_lows']
            ])
            st.dataframe(ll_df, use_container_width=True)
        
        if swing_data['higher_lows']:
            st.write("**Higher Lows:**")
            hl_df = pd.DataFrame([
                {
                    'Time': point['timestamp'],
                    'Price': f"{point['price']:.2f}",
                    'Index': point['index']
                } for point in swing_data['higher_lows']
            ])
            st.dataframe(hl_df, use_container_width=True)
        
        if swing_data['lower_highs']:
            st.write("**Lower Highs:**")
            lh_df = pd.DataFrame([
                {
                    'Time': point['timestamp'],
                    'Price': f"{point['price']:.2f}",
                    'Index': point['index']
                } for point in swing_data['lower_highs']
            ])
            st.dataframe(lh_df, use_container_width=True)

def display_trade_entry_section():
    """Display trade entry detection and backtesting section"""
    with st.expander("🎯 Trade Entry Detection & Backtesting", expanded=False):
        st.subheader("Trade Parameters")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.write("**Entry Conditions**")
            rsi_low = st.slider("RSI Low Threshold", 20, 50, 30)
            rsi_high = st.slider("RSI High Threshold", 50, 80, 70)
            tick_req = st.slider("Required Ticks", 2, 5, 3)
            lookback_period = st.slider("Lookback Period", 5, 20, 10)
        
        with col2:
            st.write("**Risk Management**")
            target = st.slider("Target %", 0.5, 5.0, 2.0) / 100
            stop_loss = st.slider("Stop Loss %", 0.5, 3.0, 1.5) / 100
            duration = st.slider("Max Hold Duration (bars)", 10, 100, 50)
        
        with col3:
            st.write("**Filters**")
            use_volume = st.checkbox("Use Volume Filter", True)
            volume_threshold = st.slider("Volume Multiplier", 1.2, 3.0, 1.5)
            adx_threshold = st.slider("ADX Threshold", 15, 35, 25)
            trend_filter = st.checkbox("Use Trend Filter", True)
        
        return {
            'rsi_low': rsi_low,
            'rsi_high': rsi_high,
            'tick_req': tick_req,
            'lookback_period': lookback_period,
            'target': target,
            'stop_loss': stop_loss,
            'duration': duration,
            'use_volume': use_volume,
            'volume_threshold': volume_threshold,
            'adx_threshold': adx_threshold,
            'trend_filter': trend_filter
        }

def display_ai_insights():
    """Display AI analysis insights section"""
    with st.expander("🤖 AI Analysis Insights", expanded=True):
        if st.session_state.gemini_trend and st.session_state.code_trend:
            col1, col2 = st.columns(2)
            
            with col1:
                st.write("**🤖 Gemini AI Analysis:**")
                trend_color = {"uptrend": "🟢", "downtrend": "🔴", "sideways": "🟡"}
                st.write(f"{trend_color.get(st.session_state.gemini_trend, '⚪')} **{st.session_state.gemini_trend.upper()}**")
                if st.session_state.gemini_explanation:
                    st.write(f"*{st.session_state.gemini_explanation}*")
            
            with col2:
                st.write("**📊 Code Logic Analysis:**")
                st.write(f"{trend_color.get(st.session_state.code_trend, '⚪')} **{st.session_state.code_trend.upper()}**")
                
                agreement = st.session_state.gemini_trend == st.session_state.code_trend
                if agreement:
                    st.success("✅ Both analyses agree - Higher confidence!")
                else:
                    st.warning("⚠️ Analyses disagree - Consider manual review")
        else:
            st.info("Run AI analysis to see insights here.")

def display_analysis_results():
    """Display the analysis results and charts with enhanced features"""
    try:
        # Swing Point Analysis Section
        swing_params = display_swing_analysis_section()
        
        # Initialize swing analysis in session state
        if 'swing_analysis' not in st.session_state:
            st.session_state.swing_analysis = None
        
        # Run swing analysis if auto-enabled or button clicked
        run_swing_analysis = False
        
        if swing_params['auto_analyze_swing'] and st.session_state.candles is not None:
            run_swing_analysis = True
        
        if st.button("🔍 Analyze Swing Points", type="secondary"):
            run_swing_analysis = True
        
        if run_swing_analysis and st.session_state.candles is not None:
            with st.spinner("Analyzing swing points..."):
                swing_analysis = analyze_swing_points(
                    st.session_state.candles, 
                    lookback=swing_params['lookback_period']
                )
                st.session_state.swing_analysis = swing_analysis
        
        # Display swing analysis results
        if st.session_state.swing_analysis:
            display_swing_results(st.session_state.swing_analysis)
        
        # AI Analysis Comparison Section
        if st.session_state.gemini_trend or st.session_state.code_trend:
            st.subheader("🧠 AI vs Code Analysis Comparison")
            
            col1, col2, col3 = st.columns(3)
            
            with col1:
                if st.session_state.gemini_trend:
                    trend_emoji = {"uptrend": "📈", "downtrend": "📉", "sideways": "➡️"}
                    st.metric(
                        "🤖 Gemini AI Prediction", 
                        st.session_state.gemini_trend.upper(),
                        delta=trend_emoji.get(st.session_state.gemini_trend, "")
                    )
                    if st.session_state.gemini_explanation:
                        st.caption(f"💭 {st.session_state.gemini_explanation}")
            
            with col2:
                if st.session_state.code_trend:
                    st.metric(
                        "📊 Code Logic Result", 
                        st.session_state.code_trend.upper(),
                        delta=trend_emoji.get(st.session_state.code_trend, "")
                    )
            
            with col3:
                if st.session_state.gemini_trend and st.session_state.code_trend:
                    match = st.session_state.gemini_trend == st.session_state.code_trend
                    st.metric(
                        "🎯 Analysis Match", 
                        "AGREE" if match else "DISAGREE",
                        delta="✅" if match else "❌"
                    )

        # CONSOLIDATED CHART DISPLAY - Single location for all chart rendering
        st.subheader("📈 Technical Analysis Chart")
        
        try:
            # Build the base chart with AI trends
            chart = plot_technical_chart(
                st.session_state.candles,
                gemini_trend=st.session_state.gemini_trend,
                gemini_explanation=st.session_state.gemini_explanation,
                code_trend=st.session_state.code_trend
            )
            
            # Add swing point annotations if analysis exists
            if st.session_state.swing_analysis:
                swing_data = st.session_state.swing_analysis['swing_data']
                chart = add_swing_annotations_to_chart(
                    chart, 
                    swing_data, 
                    st.session_state.candles
                )
            
            # Add trade entries to chart if they exist
            if hasattr(st.session_state, 'trades') and st.session_state.trades:
                chart = add_trade_entries_to_chart(chart, st.session_state.candles, st.session_state.trades)
            
            # Display the fully annotated chart
            st.plotly_chart(chart, use_container_width=True, key="main_chart")
            
        except Exception as chart_error:
            st.error(f"⚠️ Enhanced chart failed to load: {str(chart_error)[:100]}")
            
            # Fallback: Try to display basic chart without annotations
            try:
                st.info("🔄 Loading basic chart...")
                basic_chart = plot_technical_chart(st.session_state.candles)
                st.plotly_chart(basic_chart, use_container_width=True, key="fallback_chart")
            except Exception as fallback_error:
                st.error(f"❌ Chart display completely failed: {str(fallback_error)[:100]}")
                st.warning("Please check your data format or refresh the page.")
        
        # Trade Entry Section
        trade_params = display_trade_entry_section()
        
        if st.button("🔍 Find Trade Entries", type="secondary"):
            with st.spinner("Detecting trade entries..."):
                try:
                    trades = find_entries(st.session_state.candles, trade_params)
                    st.session_state.trades = trades
                    
                    if trades:
                        st.success(f"✅ Found {len(trades)} potential trade entries!")
                        
                        # Run backtest
                        with st.spinner("Running backtest..."):
                            backtest_results, win_rate = backtest(
                                st.session_state.candles, 
                                trades, 
                                trade_params
                            )
                            st.session_state.backtest_results = backtest_results
                            st.session_state.win_rate = win_rate
                        
                        # Display backtest summary
                        col1, col2, col3, col4 = st.columns(4)
                        with col1:
                            st.metric("Total Trades", len(trades))
                        with col2:
                            st.metric("Win Rate", f"{win_rate:.1%}")
                        with col3:
                            wins = sum(1 for r in backtest_results if r['result'] == 'win')
                            st.metric("Wins", wins)
                        with col4:
                            losses = len(backtest_results) - wins
                            st.metric("Losses", losses)
                        
                        # Display Trade Results Table
                        if st.session_state.backtest_results:
                            st.subheader("📊 Trade Results")
                            results_df = pd.DataFrame(st.session_state.backtest_results)
                            st.dataframe(results_df, use_container_width=True)
                    else:
                        st.info("No trade entries found with current parameters.")
                        
                except Exception as trade_error:
                    st.error(f"❌ Trade analysis failed: {str(trade_error)[:100]}")
        
        # Display AI Analysis Insights
        display_ai_insights()
        
    except Exception as e:
        st.error(f"❌ Analysis display error: {str(e)[:100]}")
        st.info("Please check your data and try refreshing the page.")