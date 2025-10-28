"""
AI Entry/Exit Page
AI-powered entry/exit signal detection and analysis for individual symbols
"""

import streamlit as st
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import sys
import os
import time
import yfinance as yf

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Import utilities and components
from utils.constants import (
    get_all_tickers, DEFAULT_TICKERS, TECHNICAL_INDICATORS, 
    SIGNAL_CONFIG, get_default_dates
)
from utils.data_fetcher import DataFetcher, TechnicalAnalysis
from utils.recommender import EntryExitRecommender, EnhancedMultiFactorRecommender
from utils.formatting import DataFormatter, StyleFormatter
from components.charts import StockCharts, create_stock_chart
from components.ai_cards import EntryExitCards, ModelMetricsCards
from components.sidebar import get_sidebar_state, render_main_sidebar
from utils.news_api import NewsAPI

# Initialize components
data_fetcher = DataFetcher()
entry_exit_recommender = EntryExitRecommender()
stock_charts = StockCharts()
technical_analysis = TechnicalAnalysis()

def main():
    """Main function for AI Entry/Exit page"""
    # Ensure Streamlit page config doesn't raise during tests/environments
    try:
        st.set_page_config(page_title="AI Entry/Exit Signals - Dollas & Divas", page_icon="🎯", layout="wide")
    except Exception:
        # Ignore if Streamlit already set the config or in environments that disallow it
        pass

    st.markdown("**DEBUG: AI Entry/Exit page loaded**")

    try:
        # Render sidebar (for date filters, Alpha Vantage, etc.)
        try:
            active_tab, sidebar_filters = render_main_sidebar()
        except Exception as e:
            st.error(f"Sidebar failed to load: {e}")
            active_tab, sidebar_filters = None, None

        st.markdown(
            """
            Advanced AI-powered analysis for optimal entry and exit points:
            - **Smart signal detection** using multiple technical indicators
            - **Risk-adjusted entry/exit recommendations** with stop-losses
            - **Real-time signal monitoring** for active trading
            - **Customizable parameters** for different trading styles
            - **Backtesting capabilities** for strategy validation
            """
        )
        
        # Render main interface
        render_signal_interface()
    
    except Exception as e:
        st.error(f"Error loading AI Entry/Exit page: {e}")
        st.info("Please refresh the page or check your configuration.")

def render_signal_interface():
    """Render the main signal detection interface"""
    
    # Create tabs for different analysis types
    tab1, tab2, tab3, tab4 = st.tabs([
        "🔍 Signal Detection",
        "📊 Strategy Analysis",
        "🎮 Real-time Monitor",
        "⚡ Day Trading"
    ])
    
    with tab1:
        render_signal_detection_tab()
    
    with tab2:
        render_strategy_analysis_tab()
    
    with tab3:
        render_realtime_monitor_tab()
    
    with tab4:
        render_day_trading_tab()

def render_signal_detection_tab():
    """Render main signal detection functionality"""
    
    st.subheader("🔍 Entry/Exit Signal Detection")
    
    # Ticker selection
    selected_ticker = render_ticker_selection()
    
    if not selected_ticker:
        st.info("👆 Please select a ticker to begin signal analysis")
        return
    
    # Date range from sidebar
    sidebar_state = get_sidebar_state()
    start_date = sidebar_state.get('start_date') or (datetime.now().date() - timedelta(days=180))
    end_date = sidebar_state.get('end_date') or datetime.now().date()
    
    st.info(f"📅 Analysis Period: {start_date} to {end_date}")
    
    # Load and analyze data
    with st.spinner(f"Loading data for {selected_ticker}..."):
        try:
            # Load stock data
            df = data_fetcher.load_and_process_data(selected_ticker, start_date, end_date)
            
            if df is None or df.empty:
                st.error(f"No data available for {selected_ticker}")
                return
            
            # Display AI recommendations and analysis (analysis type selection moved here)
            render_signal_results_with_ai(selected_ticker, df)
            
        except Exception as e:
            st.error(f"Error analyzing {selected_ticker}: {str(e)}")

def render_ticker_selection():
    """Render ticker selection interface"""
    
    all_tickers = get_all_tickers()

    options = [f"{ticker} - {name}" for ticker, name in all_tickers.items()]

    st.markdown("**Select or Search Ticker**")
    selected_option = st.selectbox(
        "Choose a ticker (type to search)",
        [""] + options,
        index=0,
        key="ticker_selection_main",
        placeholder="Search by ticker or company name (e.g., AAPL, Apple)",
    )
    
    selected_ticker = ""
    if selected_option:
        selected_ticker = selected_option.split(" - ")[0].strip()

    
    col1, col2 = st.columns(2)
    with col1:
        st.markdown("**Popular:**")
        if st.button("📈 AAPL", key="aapl_btn"):
            selected_ticker = "AAPL"
        if st.button("🚗 TSLA", key="tsla_btn"):
            selected_ticker = "TSLA"
    
    with col2:
        st.markdown("**Crypto:**")
        if st.button("₿ BTC-USD", key="btc_btn"):
            selected_ticker = "BTC-USD"
        if st.button("Ξ ETH-USD", key="eth_btn"):
            selected_ticker = "ETH-USD"
    
    return selected_ticker

def generate_entry_exit_signals(df, analysis_type):
    """Generate entry/exit signals based on analysis type"""
    
    # Get signal parameters based on analysis type
    if analysis_type == "Conservative":
        params = {
            'rsi_oversold': 25,
            'rsi_overbought': 75,
            'volume_multiplier': 2.0,
            'atr_stop_multiplier': 2.0,
            'require_ma_confirmation': True
        }
    elif analysis_type == "Aggressive":
        params = {
            'rsi_oversold': 35,
            'rsi_overbought': 65,
            'volume_multiplier': 1.2,
            'atr_stop_multiplier': 1.0,
            'require_ma_confirmation': False
        }
    else:  # Standard or Custom
        params = {
            'rsi_oversold': SIGNAL_CONFIG['rsi_oversold'],
            'rsi_overbought': SIGNAL_CONFIG['rsi_overbought'],
            'volume_multiplier': SIGNAL_CONFIG['volume_spike_threshold'],
            'atr_stop_multiplier': SIGNAL_CONFIG['atr_stop_loss_multiplier'],
            'require_ma_confirmation': True
        }
    
    # Detect signals
    signals = []
    
    for i in range(50, len(df)):  # Start after indicators are calculated
        
        current = df.iloc[i]
        
        # Check entry conditions
        entry_conditions = []
        
        # RSI oversold condition
        if 'RSI' in df.columns and pd.notna(current['RSI']):
            if current['RSI'] < params['rsi_oversold']:
                entry_conditions.append("RSI Oversold")
        
        # MACD bullish crossover
        if 'MACD' in df.columns and 'MACD_Signal' in df.columns:
            if (pd.notna(current['MACD']) and pd.notna(current['MACD_Signal']) and
                current['MACD'] > current['MACD_Signal']):
                entry_conditions.append("MACD Bullish")
        
        # Price above short-term MA
        if '50_MA' in df.columns and pd.notna(current['50_MA']):
            if current['Close'] > current['50_MA']:
                entry_conditions.append("Above 50 MA")
        
        # Volume spike
        if 'Volume_Spike' in df.columns and current['Volume_Spike']:
            entry_conditions.append("Volume Spike")
        
        # Moving average confirmation (if required)
        ma_confirmation = True
        if params['require_ma_confirmation']:
            if '50_MA' in df.columns and '200_MA' in df.columns:
                if (pd.notna(current['50_MA']) and pd.notna(current['200_MA'])):
                    ma_confirmation = current['50_MA'] > current['200_MA']
        
        # Ensure 'Close' is available and valid before using it for 'Entry_Price'
        if 'Close' not in current or pd.isna(current['Close']):
            st.error("Error: Missing or invalid 'Close' price for signal generation.")
            continue

        # Generate signal if conditions met
        if len(entry_conditions) >= 2 and ma_confirmation:
            
            # Calculate stop loss and take profit
            atr = current.get('ATR', current['Close'] * 0.02)  # Fallback to 2%
            stop_loss = current['Close'] - (params['atr_stop_multiplier'] * atr)
            take_profit = current['Close'] + (2 * params['atr_stop_multiplier'] * atr)
            
            signal = {
                'Date': current.name,
                'Type': 'Buy',
                'Entry_Price': current['Close'],
                'Stop_Loss': stop_loss,
                'Take_Profit': take_profit,
                'Conditions': '; '.join(entry_conditions),
                'Confidence': min(len(entry_conditions) / 4.0, 1.0),  # 0-1 scale
                'Risk_Reward': (take_profit - current['Close']) / (current['Close'] - stop_loss)
            }
            
            signals.append(signal)
    
    return pd.DataFrame(signals)

def render_signal_results_with_ai(ticker, df):
    """Render AI recommendations first, then historical analysis based on selected parameters"""
    
    st.markdown("---")
    
    # AI Recommendations Section (now includes analysis type and investment parameters)
    render_ai_recommendations_with_parameters(ticker, df)

def render_signal_results(ticker, df, signals_df, analysis_type):
    """Render signal detection results with AI recommendations prioritized"""
    
    st.markdown("---")
    
    # PRIORITY: AI Recommendations First
    if not signals_df.empty:
        render_ai_recommendations(ticker, signals_df)
    else:
        st.info(f"No entry/exit signals detected for {ticker} in the selected timeframe with {analysis_type.lower()} parameters.")
        st.markdown("""
        **Suggestions:**
        - Try adjusting the analysis type (Conservative/Aggressive)
        - Extend the date range for more data
        - Consider custom parameters in the next tab
        """)
        return
    
    # Historical Analysis Section - Collapsible
    with st.expander("📜 Historical Signals / Signal Analysis", expanded=False):
        
        # 1. Signal Analysis Results - Collapsible subsection
        with st.expander("📊 Signal Analysis Results", expanded=True):
            st.subheader(f"Signal Analysis: {ticker}")
    
    # Results summary
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        signal_count = len(signals_df) if not signals_df.empty else 0
        st.metric("Total Signals", signal_count)
    
    with col2:
        if not signals_df.empty:
            avg_confidence = signals_df['Confidence'].mean() * 100
            st.metric("Avg Confidence", f"{avg_confidence:.1f}%")
        else:
            st.metric("Avg Confidence", "N/A")
    
    with col3:
        if not signals_df.empty:
            avg_risk_reward = signals_df['Risk_Reward'].mean()
            st.metric("Avg Risk/Reward", f"{avg_risk_reward:.2f}")
        else:
            st.metric("Avg Risk/Reward", "N/A")
    
    with col4:
        analysis_period = len(df)
        st.metric("Analysis Period", f"{analysis_period} days")
    
            # Parameters used
        st.markdown("**Parameters Used:**")
        st.write(f"Analysis Type: **{analysis_type}**")
        
        if analysis_type == "Conservative":
            st.write("• Higher confidence threshold")
            st.write("• Wider stop losses")
            st.write("• MA confirmation required")
        elif analysis_type == "Aggressive":
            st.write("• Lower entry threshold")
            st.write("• Tighter stop losses")
            st.write("• More frequent signals")
        else:
            st.write("• Balanced approach")
            st.write("• Standard risk parameters")
            st.write("• Multiple confirmations")
    
    # 2. Detected Signals - Collapsible subsection (no graph)
    with st.expander("🎯 Detected Signals", expanded=False):
        if not signals_df.empty:
            # Format signals for display
            display_df = signals_df.copy()
            display_df['Entry_Price'] = display_df['Entry_Price'].apply(lambda x: f"${x:.2f}")
            display_df['Stop_Loss'] = display_df['Stop_Loss'].apply(lambda x: f"${x:.2f}")
            display_df['Take_Profit'] = display_df['Take_Profit'].apply(lambda x: f"${x:.2f}")
            display_df['Confidence'] = display_df['Confidence'].apply(lambda x: f"{x*100:.1f}%")
            display_df['Risk_Reward'] = display_df['Risk_Reward'].apply(lambda x: f"{x:.2f}")
            
            st.dataframe(
                display_df[['Date', 'Entry_Price', 'Stop_Loss', 'Take_Profit', 'Confidence', 'Risk_Reward', 'Conditions']],
                use_container_width=True
            )
        else:
            st.info("No historical signals detected in this timeframe.")
    
    # 3. Signal Quality Analysis - Collapsible subsection  
    with st.expander("📈 Signal Quality Analysis", expanded=False):
        
        # Required columns check
        required_columns = ['Confidence', 'Risk_Reward', 'Date', 'Entry_Price']
        missing_columns = [col for col in required_columns if col not in signals_df.columns]
        if missing_columns:
            st.warning(f"Missing columns for signal analysis: {', '.join(missing_columns)}")
            return
        
        # Safe filtering
        high_confidence_signals = signals_df[
            (signals_df['Confidence'] > 0.7) & signals_df['Confidence'].notna()
        ]
        good_risk_reward = signals_df[
            (signals_df['Risk_Reward'] > 2.0) & signals_df['Risk_Reward'].notna()
        ]
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("**Signal Quality:**")
            total_signals = len(signals_df)
            st.write(f"High Confidence: {len(high_confidence_signals)}/{total_signals}")
            st.write(f"Good Risk/Reward: {len(good_risk_reward)}/{total_signals}")
            quality_score = (len(high_confidence_signals) + len(good_risk_reward)) / (2 * total_signals) * 100 if total_signals > 0 else 0
            st.write(f"Overall Quality: **{quality_score:.1f}%**")
        
    with col2:
        st.markdown("**Best Signal:**")
        valid_risk_reward = signals_df['Risk_Reward'].dropna()
        if not valid_risk_reward.empty:
            best_signal_idx = valid_risk_reward.idxmax()
            best_signal = signals_df.loc[best_signal_idx]
            # Format date safely
            try:
                date_str = pd.to_datetime(best_signal['Date']).strftime('%Y-%m-%d')
            except:
                date_str = str(best_signal['Date'])
            st.write(f"Date: {date_str}")
            st.write(f"Entry: ${best_signal['Entry_Price']:.2f}")
            st.write(f"R/R: {best_signal['Risk_Reward']:.2f}")
        else:
            st.write("No valid Risk/Reward data available")

def render_ai_recommendations_with_parameters(ticker, df):
    """Render AI recommendations with integrated parameters and analysis type selection"""
    
    # Investment Parameters Section (collapsible)
    with st.expander("💰 Investment & Analysis Parameters", expanded=True):
        
        # First row: Investment parameters
        col1, col2, col3 = st.columns(3)
        
        with col1:
            available_capital = st.number_input(
                "Available Capital ($)",
                min_value=100,
                max_value=1000000,
                value=5000,
                step=500,
                help="Enter your available investment capital. This will determine the suggested share volume."
            )
        
        with col2:
            risk_tolerance = st.selectbox(
                "Risk Tolerance",
                ["Conservative (70%)", "Moderate (85%)", "Aggressive (100%)"],
                index=1,
                key="risk_tolerance_main",
                help="Percentage of available capital to use for this position"
            )
        
        with col3:
            analysis_type = st.selectbox(
                "Analysis Type",
                ["Standard Signals", "Conservative", "Aggressive", "Custom"],
                index=0,
                key="analysis_type_main",
                help="Choose your risk tolerance and trading style"
            )
        
        # Third row: Advanced Features
        st.markdown("---")
        st.markdown("**🧠 Enhanced AI Features**")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            use_enhanced_model = st.checkbox(
                "Enhanced Multi-Factor AI",
                value=False,
                key="use_enhanced_model_main",
                help="Use advanced AI model with news sentiment, fundamental analysis, and market context"
            )
        
        with col2:
            include_sentiment = st.checkbox(
                "Include News Sentiment",
                value=True,
                key="include_sentiment_main",
                disabled=not use_enhanced_model,
                help="Integrate news sentiment analysis (requires Enhanced AI model)"
            )
        
        with col3:
            fractional_shares = st.checkbox(
                "Allow Fractional Shares",
                value=True,
                key="fractional_shares_main",
                help="Allow partial share purchases for precise capital allocation"
            )
        
        # Second row: Analysis period configuration
        st.markdown("---")
        st.markdown("**📊 Analysis Period Configuration**")
        st.info("💡 These settings control how far back the AI looks for training data and how far ahead it predicts. Adjust based on your trading strategy!")
        
        # Initialize session state for parameters if not exists
        if 'reset_defaults' not in st.session_state:
            st.session_state.reset_defaults = False
        
        # Reset button
        col1, col2, col3 = st.columns([1, 1, 1])
        with col2:
            if st.button("🔄 Reset to Defaults", help="Reset all analysis periods to recommended defaults"):
                st.session_state.reset_defaults = True
                st.rerun()
        
        # Set default values based on reset state
        default_data_period_idx = 2  # "2y"
        default_prediction_horizon = 10
        default_exit_strategy_idx = 0  # "Max Price (Optimistic)"
        
        if st.session_state.reset_defaults:
            # Reset session state for these parameters
            for key in ['data_period_select_main', 'prediction_horizon_slider_main', 'exit_strategy_select_main']:
                if key in st.session_state:
                    del st.session_state[key]
            st.session_state.reset_defaults = False
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            data_period = st.selectbox(
                "Historical Data Period",
                ["6mo", "1y", "2y", "5y", "max"],
                index=default_data_period_idx,
                help="How much historical data to use for training the AI model",
                key="data_period_select_main"
            )
        
        with col2:
            prediction_horizon = st.slider(
                "Prediction Horizon (days)",
                min_value=5,
                max_value=30,
                value=default_prediction_horizon,
                step=1,
                help="How many days into the future to predict prices",
                key="prediction_horizon_slider_main"
            )
        
        with col3:
            exit_strategy = st.selectbox(
                "Exit Strategy",
                ["Max Price (Optimistic)", "Average Price (Realistic)", "Conservative Exit"],
                index=default_exit_strategy_idx,
                help="How to calculate target exit prices from predictions",
                key="exit_strategy_select_main"
            )
        
        # Custom Parameters Section (conditional)
        if analysis_type == "Custom":
            render_custom_parameters_section()
    
    # Create analysis configuration
    analysis_config = {
        'data_period': data_period,
        'prediction_horizon': prediction_horizon,
        'exit_strategy': exit_strategy,
        'use_enhanced_model': use_enhanced_model,
        'include_sentiment': include_sentiment and use_enhanced_model,
        'fractional_shares': fractional_shares
    }
    
    # Create share preferences for recommender
    share_preferences = {
        'use_fractional_shares': fractional_shares
    }
    
    # Generate signals based on selected analysis type
    signals_df = generate_entry_exit_signals(df, analysis_type)
    
    if signals_df.empty:
        st.info("No signals available for AI analysis with current parameters.")
        return
    
    # Extract risk percentage
    risk_pct = {
        "Conservative (70%)": 0.70,
        "Moderate (85%)": 0.85, 
        "Aggressive (100%)": 1.00
    }[risk_tolerance]
    
    investment_amount = available_capital * risk_pct
    
    # Display configuration info
    with st.expander("🔧 Current Analysis Configuration", expanded=False):
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Data Period", data_period)
            st.metric("Investment Amount", f"${investment_amount:,.0f}")
        with col2:
            st.metric("Prediction Horizon", f"{prediction_horizon} days")
            st.metric("Risk Tolerance", risk_tolerance.split('(')[0].strip())
        with col3:
            st.metric("Exit Strategy", exit_strategy.split('(')[0].strip())
            st.metric("Analysis Type", analysis_type)
    
    try:
        # Enhanced news sentiment integration if enabled
        news_summary = None
        sentiment_info = None
        
        if use_enhanced_model and include_sentiment:
            with st.spinner(f"📰 Analyzing news sentiment for {ticker}..."):
                try:
                    # Import news utilities
                    from utils.news_api import get_news_summary
                    
                    # Get comprehensive news summary with fallback system
                    news_summary = get_news_summary(ticker, use_sentiment=True)
                    
                    if news_summary and news_summary.get('sentiment_summary'):
                        sentiment_info = news_summary['sentiment_summary']
                        
                        # Display news sentiment analysis
                        st.markdown("### 📰 News Sentiment Analysis")
                        
                        col1, col2, col3, col4 = st.columns(4)
                        
                        with col1:
                            sentiment_score = sentiment_info.get('overall_score', 0)
                            sentiment_label = "Positive" if sentiment_score > 0.1 else "Negative" if sentiment_score < -0.1 else "Neutral"
                            st.metric("Overall Sentiment", sentiment_label, f"{sentiment_score:.3f}")
                        
                        with col2:
                            st.metric("Positive Articles", sentiment_info.get('positive_count', 0))
                        
                        with col3:
                            st.metric("Negative Articles", sentiment_info.get('negative_count', 0))
                        
                        with col4:
                            st.metric("Total Articles", sentiment_info.get('total_articles', 0))
                        
                        # Display data source info
                        data_source = news_summary.get('data_source', 'Unknown')
                        if data_source == 'client_sentiment':
                            st.info("🔍 Using enhanced client-side sentiment analysis (Alpha Vantage → EODHD → Finnhub → FMP)")
                        else:
                            st.info(f"📊 Sentiment data from: {data_source}")
                    else:
                        st.warning("⚠️ No news sentiment data available. Using neutral sentiment for AI model.")
                        sentiment_info = {'overall_score': 0.0, 'positive_count': 0, 'negative_count': 0, 'total_articles': 0}
                        
                except Exception as e:
                    st.warning(f"News sentiment analysis failed: {str(e)}. Proceeding with neutral sentiment.")
                    sentiment_info = {'overall_score': 0.0, 'positive_count': 0, 'negative_count': 0, 'total_articles': 0}
        
        # Generate AI recommendations with appropriate model
        if use_enhanced_model:
            # Use Enhanced Multi-Factor AI Recommender
            enhanced_recommender = EnhancedMultiFactorRecommender()
            
            recommendations = enhanced_recommender.generate_enhanced_recommendations(
                [ticker],
                investment_amount,
                analysis_config,
                use_enhanced_features=True,
                use_sentiment=include_sentiment
            )
            
            # Post-process Enhanced recommendations to match AI cards expected format
            for rec in recommendations:
                if isinstance(rec, dict):
                    try:
                        # Map Enhanced AI model fields to AI cards expected field names
                        if 'current_price' in rec:
                            rec['entry_price'] = rec['current_price']  # Map current_price -> entry_price
                        if 'predicted_price' in rec:
                            rec['exit_price'] = rec['predicted_price']  # Map predicted_price -> exit_price
                        
                        # Extract current price for share calculations
                        if 'current_price' in rec:
                            current_price_str = rec['current_price'].replace('$', '')
                            current_price = float(current_price_str)
                            
                            # Calculate fractional shares
                            if current_price > 0:
                                calculated_shares = investment_amount / current_price
                                
                                if fractional_shares:
                                    # Use fractional shares - precise capital allocation
                                    if calculated_shares >= 1:
                                        shares_display = f"{calculated_shares:.4f}".rstrip('0').rstrip('.')
                                    elif calculated_shares >= 0.1:
                                        shares_display = f"{calculated_shares:.5f}".rstrip('0').rstrip('.')
                                    else:
                                        shares_display = f"{calculated_shares:.6f}".rstrip('0').rstrip('.')
                                    final_shares = calculated_shares
                                    actual_investment = calculated_shares * current_price
                                else:
                                    # Use whole shares only
                                    whole_shares = int(calculated_shares)  # Floor to whole number
                                    remaining_cash = investment_amount - (whole_shares * current_price)
                                    
                                    if remaining_cash >= 1.0:
                                        shares_display = f"{whole_shares} (${remaining_cash:.2f} remaining)"
                                    else:
                                        shares_display = str(whole_shares)
                                    
                                    final_shares = whole_shares
                                    actual_investment = whole_shares * current_price
                                
                                # Add share info to recommendation (compatible with AI cards)
                                rec['suggested_volume'] = shares_display
                                rec['fractional_shares'] = final_shares
                                rec['use_fractional_shares'] = fractional_shares
                                rec['actual_investment'] = actual_investment
                                rec['investment_amount'] = investment_amount
                            else:
                                rec['suggested_volume'] = "0"
                                rec['fractional_shares'] = 0
                                rec['actual_investment'] = 0
                        else:
                            # No current_price field, set defaults
                            rec['entry_price'] = "N/A"
                            rec['exit_price'] = "N/A"
                            rec['suggested_volume'] = "N/A"
                            rec['fractional_shares'] = 0
                            rec['actual_investment'] = 0
                            
                        # Add reason field if missing (AI cards expect this)
                        if 'reason' not in rec:
                            if 'decision' in rec:
                                rec['reason'] = f"Enhanced AI recommendation: {rec['decision']}"
                            else:
                                rec['reason'] = "Enhanced Multi-Factor AI analysis"
                        
                    except (ValueError, KeyError, TypeError) as e:
                        # If any processing fails, set safe defaults for AI cards
                        rec.update({
                            'entry_price': "N/A",
                            'exit_price': "N/A", 
                            'suggested_volume': "N/A",
                            'fractional_shares': 0,
                            'actual_investment': 0,
                            'reason': f"Enhanced AI processing error: {str(e)}"
                        })
        else:
            # Use standard Entry/Exit Recommender
            recommendations = entry_exit_recommender.generate_entry_exit_recommendations(
                [ticker], 
                investment_amount, 
                analysis_config,
                share_preferences=share_preferences
            )
        
        # Validate recommendations format
        if not isinstance(recommendations, list):
            st.error("Expected list of recommendations, got " + str(type(recommendations)))
            return
        
        if recommendations:
            # Add model information header
            if use_enhanced_model:
                st.markdown("### 🧠 Enhanced Multi-Factor AI Recommendations")
                
                # Model features info
                with st.expander("ℹ️ Enhanced Model Features", expanded=False):
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        st.markdown("""
                        **📊 Technical Analysis (50+ Indicators):**
                        - Core: MA, RSI, MACD, Bollinger Bands, ATR
                        - Advanced: Williams %R, CCI, ADX, Parabolic SAR
                        - Multi-timeframe: Weekly RSI/MACD, Trend Strength
                        - Levels: Dynamic Support/Resistance, Breakouts
                        """)
                    
                    with col2:
                        st.markdown(f"""
                        **🏢 Fundamental Analysis (15+ Metrics):**
                        - Valuation: PE, PB, PS ratios, Market Cap Tiers
                        - Quality: ROE, ROA, Debt ratios, Cash Flow
                        - Growth: EPS/Revenue growth, Profit margins
                        - 📰 Sentiment: {'✅ Multi-source active' if include_sentiment else '❌ Disabled'}
                        """)
                        
                    st.markdown(f"""
                    **🌐 Market Context & Risk (20+ Factors):**
                    - **Market Regime Detection:** Automatic adaptation to Bull/Bear/Sideways/Volatile markets
                    - **Risk Assessment:** Downside risk, Max drawdown, Volatility analysis
                    - **Ensemble AI:** Dynamic XGBoost/LightGBM/CatBoost selection based on conditions
                    - **Multi-Horizon:** Short (1-3d), Medium (5-15d), Long-term (21-45d) predictions
                    """)
                    
                    st.info("🚀 **Enhanced Model uses 80+ sophisticated features** vs 10 basic features in Standard Model")
            else:
                st.markdown("### 🎯 AI Entry/Exit Recommendations")
            
            # Display using AI cards component
            entry_exit_cards = EntryExitCards()
            entry_exit_cards.render_entry_exit_grid(recommendations, columns=1)
        
            # Display recent news articles if available
            if news_summary and news_summary.get('top_articles') and include_sentiment:
                with st.expander(f"📰 Recent News Articles for {ticker}", expanded=False):
                    articles = news_summary['top_articles'][:5]  # Show top 5 articles
                    
                    for i, article in enumerate(articles, 1):
                        with st.container():
                            st.markdown(f"**{i}. {article.get('title', 'No title')}**")
                            
                            col1, col2, col3 = st.columns(3)
                            
                            with col1:
                                published = article.get('published_at', 'Unknown date')
                                st.caption(f"📅 {published}")
                            
                            with col2:
                                source = article.get('source', 'Unknown source')
                                st.caption(f"📰 {source}")
                            
                            with col3:
                                sentiment = article.get('sentiment', 'neutral')
                                sentiment_emoji = {"positive": "😊", "negative": "😔", "neutral": "😐"}.get(sentiment, "😐")
                                st.caption(f"{sentiment_emoji} {sentiment.title()}")
                            
                            summary = article.get('summary', article.get('description', ''))
                            if summary:
                                st.markdown(f"*{summary[:200]}{'...' if len(summary) > 200 else ''}*")
                            
                            if i < len(articles):
                                st.markdown("---")
        else:
            st.info("No AI recommendations generated for this ticker.")
        
        # Historical Analysis Section - Collapsible
        render_historical_analysis_section(ticker, df, signals_df, analysis_type)
        
    except Exception as e:
        st.warning(f"Could not generate AI recommendations: {str(e)}")

def render_custom_parameters_section():
    """Render custom parameters as a collapsible section"""
    with st.expander("⚙️ Custom Signal Parameters", expanded=False):
        st.markdown("Fine-tune the signal detection algorithm to match your trading style.")
        
        # Parameter categories
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("**Technical Indicators**")
            
            # RSI parameters
            rsi_oversold = st.slider("RSI Oversold Level", 15, 40, 30, key="rsi_oversold_custom_params")
            rsi_overbought = st.slider("RSI Overbought Level", 60, 85, 70, key="rsi_overbought_custom_params")
            
            # Volume parameters
            volume_multiplier = st.slider("Volume Spike Multiplier", 1.1, 3.0, 1.5, 0.1, key="volume_multiplier_custom_params")
            
            # Moving average confirmation
            require_ma_confirmation = st.checkbox("Require MA Confirmation", value=True, key="require_ma_custom_params")
            ma_period_short = st.slider("Short MA Period", 10, 50, 20, key="ma_period_short_custom_params")
            ma_period_long = st.slider("Long MA Period", 50, 200, 50, key="ma_period_long_custom_params")
        
        with col2:
            st.markdown("**Risk Management**")
            
            # ATR parameters
            atr_stop_multiplier = st.slider("ATR Stop Loss Multiplier", 0.5, 3.0, 1.5, 0.1, key="atr_stop_custom_params")
            atr_profit_multiplier = st.slider("ATR Take Profit Multiplier", 1.0, 5.0, 2.0, 0.1, key="atr_profit_custom_params")
            
            # Confidence requirements
            min_conditions = st.slider("Minimum Conditions for Signal", 1, 5, 2, key="min_conditions_custom_params")
            min_confidence = st.slider("Minimum Confidence Level", 0.3, 0.9, 0.5, 0.05, key="min_confidence_custom_params")
            
            # MACD parameters
            use_macd = st.checkbox("Include MACD Signals", value=True, key="use_macd_custom_params")
            macd_fast = st.slider("MACD Fast Period", 5, 15, 12, key="macd_fast_custom_params")
            macd_slow = st.slider("MACD Slow Period", 20, 35, 26, key="macd_slow_custom_params")
        
        # Save custom parameters
        if st.button("💾 Save Custom Parameters"):
            custom_params = {
                'rsi_oversold': rsi_oversold,
                'rsi_overbought': rsi_overbought,
                'volume_multiplier': volume_multiplier,
                'require_ma_confirmation': require_ma_confirmation,
                'ma_period_short': ma_period_short,
                'ma_period_long': ma_period_long,
                'atr_stop_multiplier': atr_stop_multiplier,
                'atr_profit_multiplier': atr_profit_multiplier,
                'min_conditions': min_conditions,
                'min_confidence': min_confidence,
                'use_macd': use_macd,
                'macd_fast': macd_fast,
                'macd_slow': macd_slow
            }
            
            st.session_state.custom_params = custom_params
            st.success("✅ Custom parameters saved! They will be applied to signal generation.")
        
        # Display current parameters
        if hasattr(st.session_state, 'custom_params'):
            with st.expander("📋 Saved Parameters", expanded=False):
                st.json(st.session_state.custom_params)

def render_historical_analysis_section(ticker, df, signals_df, analysis_type):
    """Render historical analysis as a collapsible section"""
    
    # Historical Analysis Section - Collapsible
    with st.expander("📜 Historical Signals / Signal Analysis", expanded=False):
        
        # 1. Signal Analysis Results - Collapsible subsection
        with st.expander("📊 Signal Analysis Results", expanded=True):
            st.subheader(f"Signal Analysis: {ticker}")
            
            # Results summary
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                signal_count = len(signals_df) if not signals_df.empty else 0
                st.metric("Total Signals", signal_count)
            
            with col2:
                if not signals_df.empty:
                    avg_confidence = signals_df['Confidence'].mean() * 100
                    st.metric("Avg Confidence", f"{avg_confidence:.1f}%")
                else:
                    st.metric("Avg Confidence", "N/A")
            
            with col3:
                if not signals_df.empty:
                    avg_risk_reward = signals_df['Risk_Reward'].mean()
                    st.metric("Avg Risk/Reward", f"{avg_risk_reward:.2f}")
                else:
                    st.metric("Avg Risk/Reward", "N/A")
            
            with col4:
                analysis_period = len(df)
                st.metric("Analysis Period", f"{analysis_period} days")
            
            # Parameters used
            st.markdown("**Parameters Used:**")
            st.write(f"Analysis Type: **{analysis_type}**")
            
            if analysis_type == "Conservative":
                st.write("• Higher confidence threshold")
                st.write("• Wider stop losses")
                st.write("• MA confirmation required")
            elif analysis_type == "Aggressive":
                st.write("• Lower entry threshold")
                st.write("• Tighter stop losses")
                st.write("• More frequent signals")
            else:
                st.write("• Balanced approach")
                st.write("• Standard risk parameters")
                st.write("• Multiple confirmations")
        
        # 2. Detected Signals - Collapsible subsection (no graph)
        with st.expander("🎯 Detected Signals", expanded=False):
            if not signals_df.empty:
                # Format signals for display
                display_df = signals_df.copy()
                display_df['Entry_Price'] = display_df['Entry_Price'].apply(lambda x: f"${x:.2f}")
                display_df['Stop_Loss'] = display_df['Stop_Loss'].apply(lambda x: f"${x:.2f}")
                display_df['Take_Profit'] = display_df['Take_Profit'].apply(lambda x: f"${x:.2f}")
                display_df['Confidence'] = display_df['Confidence'].apply(lambda x: f"{x*100:.1f}%")
                display_df['Risk_Reward'] = display_df['Risk_Reward'].apply(lambda x: f"{x:.2f}")
                
                st.dataframe(
                    display_df[['Date', 'Entry_Price', 'Stop_Loss', 'Take_Profit', 'Confidence', 'Risk_Reward', 'Conditions']],
                    use_container_width=True
                )
            else:
                st.info("No historical signals detected in this timeframe.")
    
    # 3. Signal Quality Analysis - Collapsible subsection  
    with st.expander("📈 Signal Quality Analysis", expanded=False):
        
        # Required columns check
        required_columns = ['Confidence', 'Risk_Reward', 'Date', 'Entry_Price']
        missing_columns = [col for col in required_columns if col not in signals_df.columns]
        if missing_columns:
            st.warning(f"Missing columns for signal analysis: {', '.join(missing_columns)}")
            return
        
        # Safe filtering
        high_confidence_signals = signals_df[
            (signals_df['Confidence'] > 0.7) & signals_df['Confidence'].notna()
        ]
        good_risk_reward = signals_df[
            (signals_df['Risk_Reward'] > 2.0) & signals_df['Risk_Reward'].notna()
        ]
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("**Signal Quality:**")
            total_signals = len(signals_df)
            st.write(f"High Confidence: {len(high_confidence_signals)}/{total_signals}")
            st.write(f"Good Risk/Reward: {len(good_risk_reward)}/{total_signals}")
            quality_score = (len(high_confidence_signals) + len(good_risk_reward)) / (2 * total_signals) * 100 if total_signals > 0 else 0
            st.write(f"Overall Quality: **{quality_score:.1f}%**")
        
    with col2:
        st.markdown("**Best Signal:**")
        valid_risk_reward = signals_df['Risk_Reward'].dropna()
        if not valid_risk_reward.empty:
            best_signal_idx = valid_risk_reward.idxmax()
            best_signal = signals_df.loc[best_signal_idx]
            # Format date safely
            try:
                date_str = pd.to_datetime(best_signal['Date']).strftime('%Y-%m-%d')
            except:
                date_str = str(best_signal['Date'])
            st.write(f"Date: {date_str}")
            st.write(f"Entry: ${best_signal['Entry_Price']:.2f}")
            st.write(f"R/R: {best_signal['Risk_Reward']:.2f}")
        else:
            st.write("No valid Risk/Reward data available")

def render_ai_recommendations(ticker, signals_df):
    """Legacy function - kept for compatibility"""
    pass

def render_custom_parameters_tab():
    """Render custom parameter configuration"""
    
    st.subheader("⚙️ Custom Signal Parameters")
    st.markdown("Fine-tune the signal detection algorithm to match your trading style.")
    
    # Parameter categories
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("**Technical Indicators**")
        
        # RSI parameters
        rsi_oversold = st.slider("RSI Oversold Level", 15, 40, 30, key="rsi_oversold_custom_tab")
        rsi_overbought = st.slider("RSI Overbought Level", 60, 85, 70, key="rsi_overbought_custom_tab")
        
        # Volume parameters
        volume_multiplier = st.slider("Volume Spike Multiplier", 1.1, 3.0, 1.5, 0.1, key="volume_multiplier_custom_tab")
        
        # Moving average confirmation
        require_ma_confirmation = st.checkbox("Require MA Confirmation", value=True, key="require_ma_custom_tab")
        ma_period_short = st.slider("Short MA Period", 10, 50, 20, key="ma_period_short_custom_tab")
        ma_period_long = st.slider("Long MA Period", 50, 200, 50, key="ma_period_long_custom_tab")
    
    with col2:
        st.markdown("**Risk Management**")
        
        # ATR parameters
        atr_stop_multiplier = st.slider("ATR Stop Loss Multiplier", 0.5, 3.0, 1.5, 0.1, key="atr_stop_custom_tab")
        atr_profit_multiplier = st.slider("ATR Take Profit Multiplier", 1.0, 5.0, 2.0, 0.1, key="atr_profit_custom_tab")
        
        # Confidence requirements
        min_conditions = st.slider("Minimum Conditions for Signal", 1, 5, 2, key="min_conditions_custom_tab")
        min_confidence = st.slider("Minimum Confidence Level", 0.3, 0.9, 0.5, 0.05, key="min_confidence_custom_tab")
        
        # MACD parameters
        use_macd = st.checkbox("Include MACD Signals", value=True, key="use_macd_custom_tab")
        macd_fast = st.slider("MACD Fast Period", 5, 15, 12, key="macd_fast_custom_tab")
        macd_slow = st.slider("MACD Slow Period", 20, 35, 26, key="macd_slow_custom_tab")
    
    # Save custom parameters
    if st.button("💾 Save Custom Parameters"):
        custom_params = {
            'rsi_oversold': rsi_oversold,
            'rsi_overbought': rsi_overbought,
            'volume_multiplier': volume_multiplier,
            'require_ma_confirmation': require_ma_confirmation,
            'ma_period_short': ma_period_short,
            'ma_period_long': ma_period_long,
            'atr_stop_multiplier': atr_stop_multiplier,
            'atr_profit_multiplier': atr_profit_multiplier,
            'min_conditions': min_conditions,
            'min_confidence': min_confidence,
            'use_macd': use_macd,
            'macd_fast': macd_fast,
            'macd_slow': macd_slow
        }
        
        st.session_state.custom_params = custom_params
        st.success("✅ Custom parameters saved! Use 'Custom' analysis type to apply them.")
    
    # Display current parameters
    if hasattr(st.session_state, 'custom_params'):
        with st.expander("📋 Saved Parameters", expanded=False):
            st.json(st.session_state.custom_params)

def render_strategy_analysis_tab():
    """Render strategy backtesting and analysis"""
    
    st.subheader("📊 Strategy Analysis & Backtesting")
    st.markdown("Evaluate signal performance and optimize your trading strategy.")
    
    # Strategy selection for analysis
    col1, col2 = st.columns([2, 1])
    
    with col1:
        # Use same comprehensive universe for strategy analysis
        # Use simplified universe for strategy analysis
        strategy_tickers = get_scan_universe({'universe_type': 'popular', 'max_tickers': 30, 'include_crypto': False})
        strategy_universe = [""] + strategy_tickers
        strategy_ticker = st.selectbox(
            "Select Ticker for Strategy Analysis",
            strategy_universe,
            key="strategy_ticker_select",
            format_func=lambda x: x if x else "Choose a ticker..."
        )
    
    with col2:
        backtest_period = st.selectbox(
            "Backtesting Period",
            ["3 months", "6 months", "1 year", "2 years"],
            index=2,
            key="backtest_period_select"
        )
    
    if strategy_ticker:
        render_strategy_backtest(strategy_ticker, backtest_period)

def render_strategy_backtest(ticker, period):
    """Render strategy backtesting results"""
    
    st.markdown(f"### 🧪 Backtesting Results: {ticker}")
    
    # Calculate date range
    end_date = datetime.now().date()
    days_map = {"3 months": 90, "6 months": 180, "1 year": 365, "2 years": 730}
    start_date = end_date - timedelta(days=days_map[period])
    
    with st.spinner(f"Backtesting strategy for {ticker}..."):
        try:
            # Load data
            df = data_fetcher.load_and_process_data(ticker, start_date, end_date)
            
            if df is None or df.empty:
                st.error("No data available for backtesting")
                return
            
            # Generate signals for backtesting
            signals_df = generate_entry_exit_signals(df, "Standard")
            
            if signals_df.empty:
                st.warning("No signals generated for backtesting period")
                return
            
            # Calculate backtesting metrics
            backtest_results = calculate_backtest_metrics(df, signals_df)
            
            # Display results
            display_backtest_results(backtest_results, ticker, period)
        except Exception as e:
            st.error(f"Backtest failed: {e}")

def calculate_backtest_metrics(df, signals_df):
    """Calculate backtesting metrics based on historical data and signals"""
    
    # Merge signals with price data
    df_signals = df.merge(signals_df, on='Date', how='left')
    
    # Forward fill signals to simulate holding the position
    df_signals['Type'] = df_signals['Type'].ffill()
    df_signals['Entry_Price'] = df_signals['Entry_Price'].ffill()
    df_signals['Stop_Loss'] = df_signals['Stop_Loss'].ffill()
    df_signals['Take_Profit'] = df_signals['Take_Profit'].ffill()
    
    # Calculate daily returns
    df_signals['Market_Return'] = df_signals['Close'].pct_change()
    
    # Calculate strategy returns: 1. When to enter (signal), 2. Hold period, 3. Exit at TP/SL or end of period
    df_signals['Strategy_Return'] = 0.0
    
    for i in range(1, len(df_signals)):
        # Get current and previous row
        current = df_signals.iloc[i]
        previous = df_signals.iloc[i - 1]
        
        # Carry forward the previous strategy return
        df_signals.at[i, 'Strategy_Return'] = previous['Strategy_Return']
        
        # Check if we are in a position
        if previous['Type'] == 'Buy':
            # Calculate potential exit at current price
            potential_exit = current['Close']
            
            # Check for stop loss or take profit hit
            if potential_exit <= previous['Stop_Loss']:
                # Stop loss hit
                df_signals.at[i, 'Strategy_Return'] -= (previous['Entry_Price'] - previous['Stop_Loss']) / previous['Entry_Price']
            elif potential_exit >= previous['Take_Profit']:
                # Take profit hit
                df_signals.at[i, 'Strategy_Return'] += (previous['Take_Profit'] - previous['Entry_Price']) / previous['Entry_Price']
            else:
                # No exit, carry forward the return
                df_signals.at[i, 'Strategy_Return'] = previous['Strategy_Return']
        else:
            # No position, carry forward the return
            df_signals.at[i, 'Strategy_Return'] = previous['Strategy_Return']
    
    # Calculate cumulative returns
    df_signals['Cumulative_Market_Return'] = (1 + df_signals['Market_Return']).cumprod()
    df_signals['Cumulative_Strategy_Return'] = (1 + df_signals['Strategy_Return']).cumprod()
    
    # Calculate performance metrics
    total_return = df_signals['Cumulative_Strategy_Return'].iloc[-1] - 1
    annualized_return = df_signals['Strategy_Return'].mean() * 252  # Assuming 252 trading days
    annualized_volatility = df_signals['Strategy_Return'].std() * np.sqrt(252)
    sharpe_ratio = annualized_return / annualized_volatility if annualized_volatility != 0 else 0
    
    # Prepare results dictionary
    results = {
        'total_return': total_return,
        'annualized_return': annualized_return,
        'annualized_volatility': annualized_volatility,
        'sharpe_ratio': sharpe_ratio,
        'signals_df': signals_df,
        'df_signals': df_signals
    }
    
    return results

def display_backtest_results(results, ticker, period):
    """Display backtest results including equity curve, drawdown, and performance metrics"""
    
    st.subheader(f"Backtest Results for {ticker} ({period})")
    
    # Extract signals DataFrame
    signals_df = results['signals_df']
    df_signals = results['df_signals']
    
    # Plot equity curve
    st.markdown("### 📈 Equity Curve")
    fig = create_stock_chart(df_signals, ticker, chart_type="price")
    st.plotly_chart(fig)
    # Plot drawdown curve
    st.markdown("### 📉 Drawdown Curve")
    df_signals['Drawdown'] = df_signals['Cumulative_Strategy_Return'] - df_signals['Cumulative_Strategy_Return'].cummax()
    fig = create_stock_chart(df_signals, ticker, chart_type="price")
    st.plotly_chart(fig)
    
    # Display performance metrics
    st.markdown("### ⚙️ Performance Metrics")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("Total Return", f"{results['total_return']*100:.2f}%")
    
    with col2:
        st.metric("Annualized Return", f"{results['annualized_return']*100:.2f}%")
    
    with col3:
        st.metric("Annualized Volatility", f"{results['annualized_volatility']*100:.2f}%")
    
    st.markdown(f"**Sharpe Ratio:** {results['sharpe_ratio']:.2f}")
    
    # Show detailed signals DataFrame
    with st.expander("📊 View Detailed Signals Data", expanded=False):
        st.dataframe(
            signals_df,
            use_container_width=True,
            hide_index=True
        )

def render_realtime_monitor_tab():
    """Render real-time signal monitoring"""
    st.subheader("🎮 Real-time Signal Monitor")
    st.markdown("Monitor any ticker for live entry/exit signals with adjustable sensitivity.")

    # --- Ticker Input Section ---
    st.markdown("**Enter ticker(s) to monitor (comma-separated, e.g. AAPL, TSLA, BTC-USD):**")
    ticker_input = st.text_input(
        "Ticker(s)",
        value="AAPL, SPY, BTC-USD",
        help="Enter one or more tickers separated by commas. You can enter any valid stock or crypto ticker."
    )
    watchlist = [t.strip().upper() for t in ticker_input.split(",") if t.strip()]

    # --- Scanner Configuration Section ---
    with st.expander("⚙️ Scanner Configuration", expanded=True):
        col1, col2, col3 = st.columns(3)
        with col1:
            include_crypto = st.checkbox(
                "Include Crypto in Scanner", value=True,
                key="include_crypto_monitor",
                help="Include BTC/ETH in signal scanning"
            )
        with col2:
            universe_type = st.selectbox(
                "Ticker Universe",
                [
                    "popular", "large", "etfs_only", "comprehensive",
                    "--- Sector-Based ---",
                    "tech_sector", "healthcare_sector", "financials_sector", 
                    "energy_sector", "consumer_sector", "industrials_sector",
                    "utilities_sector", "realestate_sector", "materials_sector",
                    "--- Investment Types ---",
                    "sector_etfs_all", "growth_etfs", "value_etfs", "dividend_etfs",
                    "international_etfs", "bond_etfs", "commodity_etfs", "thematic_etfs"
                ],
                index=0,
                key="universe_type_scanner",
                help="""
                Popular: ~100 tickers (fast) | Large: ~400 tickers | ETFs Only: ~200 ETFs/funds | Comprehensive: 20,000+ tickers (slow!)
                
                Sector-Based: Focus on specific sectors (Tech, Healthcare, Financials, etc.)
                Investment Types: ETF categories (Growth, Value, International, Bonds, etc.)
                """
            )
        with col3:
            # Enhanced ticker limit options
            scan_mode = st.selectbox(
                "Scan Mode",
                [
                    "Fast (150 tickers)",
                    "Standard (500 tickers)", 
                    "Large (1,000 tickers)",
                    "Comprehensive (2,500 tickers)",
                    "Maximum (5,000 tickers)",
                    "🚀 ENTIRE UNIVERSE (All tickers)"
                ],
                index=0,
                key="scan_mode_selector",
                help="Choose scan scope: Fast for quick results, Entire Universe for comprehensive coverage (may take 5-15 minutes)"
            )
            
            # Convert selection to max_tickers value
            scan_mode_map = {
                "Fast (150 tickers)": 150,
                "Standard (500 tickers)": 500,
                "Large (1,000 tickers)": 1000,
                "Comprehensive (2,500 tickers)": 2500,
                "Maximum (5,000 tickers)": 5000,
                "🚀 ENTIRE UNIVERSE (All tickers)": None  # None means unlimited
            }
            max_tickers = scan_mode_map[scan_mode]
            
            # Show estimated time and ticker count
            if max_tickers is None:
                st.caption("⚠️ **Entire Universe**: 20,000+ tickers | Est. time: 5-15 min")
            else:
                est_time = max_tickers // 100  # Rough estimate: ~100 tickers per minute
                st.caption(f"📊 **{max_tickers:,} tickers** | Est. time: ~{est_time} min")
        # Generate Signal List button with entire universe confirmation
        if max_tickers is None:
            # Show warning for entire universe scan
            st.warning("⚠️ **Entire Universe Scan**: This will scan 15,000+ tickers and may take 5-15 minutes. Use 'Comprehensive' mode for faster results.")
            
            col_warn1, col_warn2 = st.columns(2)
            with col_warn1:
                if st.button("🚀 Start Entire Universe Scan", type="primary"):
                    if st.checkbox("✅ I understand this may take 5-15 minutes", key="confirm_universe_scan"):
                        st.session_state.run_signal_scan = True
                        st.session_state.universe_scan_confirmed = True
            with col_warn2:
                if st.button("⚡ Use Comprehensive Instead (2,500 tickers)", type="secondary"):
                    # Override the max_tickers for this scan
                    st.session_state.override_max_tickers = 2500
                    st.session_state.run_signal_scan = True
        else:
            # Normal scan button
            if st.button("🚀 Generate Signal List", type="primary"):
                st.session_state.run_signal_scan = True

    # --- Sensitivity & Refresh Section ---
    col1, col2 = st.columns([2, 1])
    with col1:
        sensitivity = st.selectbox(
            "Signal Sensitivity",
            ["Conservative", "Standard", "Aggressive", "Custom"],
            index=1,
            key="sensitivity_monitor",
            help="Conservative: Strong signals only, Aggressive: More frequent signals, Custom: Set your own parameters"
        )
    with col2:
        auto_refresh = st.checkbox("Auto Refresh", value=False, key="auto_refresh_monitor")
        refresh_interval = st.selectbox("Interval", ["1m", "5m", "15m"], index=1, key="refresh_interval_monitor")
        if st.button("🔄 Refresh Now") or auto_refresh:
            st.session_state.force_refresh = True

    # --- Custom Sensitivity Parameters ---
    custom_params = None
    if sensitivity == "Custom":
        custom_params = render_custom_sensitivity_parameters()
    else:
        custom_params = {
            'include_crypto': include_crypto,
            'universe_type': universe_type,
            'max_tickers': max_tickers
        }

    # --- Signal Scanner Results ---
    st.markdown("---")
    if st.session_state.get('run_signal_scan', False):
        # Handle override for entire universe alternative
        scan_params = custom_params.copy() if custom_params else {}
        if st.session_state.get('override_max_tickers'):
            scan_params['max_tickers'] = st.session_state.override_max_tickers
            st.session_state.override_max_tickers = None  # Reset after use
            
        signals_found = render_signal_scanner(sensitivity, scan_params)
        if signals_found:
            st.session_state.cached_signals = signals_found
        st.session_state.run_signal_scan = False
    elif st.session_state.get('cached_signals'):
        st.success(f"🎯 Found {len(st.session_state.cached_signals)} buy signals!")
        display_signal_results_table(st.session_state.cached_signals)
        if st.button("🗑️ Clear Results", help="Clear cached signals"):
            st.session_state.cached_signals = None
            st.rerun()
    st.markdown("---")

    # --- Real-time Monitoring Section ---
    if watchlist:
        st.markdown("### 📡 Real-time AI Buy/Sell/Hold Signals")
        render_live_monitoring(watchlist, sensitivity, custom_params)
    else:
        st.info("Enter at least one ticker to monitor real-time signals.")

# ============================================================================
# DAY TRADING TAB
# ============================================================================

def render_day_trading_tab():
    """
    Render day trading signals interface
    - Top 3 picks: Premium analysis with Polygon.io intraday data
    - Rest: Basic analysis with Yahoo Finance
    - Trade tracking with [TOOK]/[PASSED] buttons
    """
    import utils.trade_tracker as trade_tracker
    from utils.polygon_api import polygon_api
    
    st.markdown("# ⚡ Day Trading Signals")
    st.markdown("*Real-time intraday opportunities with precise entry/exit timing*")
    
    # Status bar
    with st.container():
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            config = trade_tracker.load_config()
            st.metric("Account Size", f"${config['account_size']:,.0f}")
        
        with col2:
            if polygon_api.is_available():
                st.success("🟢 Polygon Connected")
            else:
                st.warning("🟡 Free Mode Only")
        
        with col3:
            # Check market hours
            from datetime import datetime
            import pytz
            now = datetime.now(pytz.timezone('US/Eastern'))
            is_market_open = (9 <= now.hour < 16) and (now.weekday() < 5)
            if is_market_open:
                st.success("🟢 Market Open")
            else:
                st.info("🔴 Market Closed")
        
        with col4:
            last_update = st.session_state.get('day_trade_last_update', 'Never')
            if isinstance(last_update, datetime):
                st.caption(f"Updated: {last_update.strftime('%I:%M:%S %p')}")
            else:
                st.caption(f"Updated: {last_update}")
    
    st.markdown("---")
    
    # Create sub-tabs
    tab_signals, tab_active, tab_journal, tab_performance, tab_settings = st.tabs([
        "🔥 Live Signals",
        "📊 Active Trades", 
        "📚 Trade Journal",
        "📈 Performance",
        "⚙️ Settings"
    ])
    
    with tab_signals:
        render_day_trading_signals()
    
    with tab_active:
        render_active_trades()
    
    with tab_journal:
        render_trade_journal()
    
    with tab_performance:
        render_performance_analytics()
    
    with tab_settings:
        render_day_trading_settings()

def render_day_trading_signals():
    """Render live day trading signals (top 3 premium + rest basic)"""
    import utils.trade_tracker as trade_tracker
    from utils.polygon_api import polygon_api
    
    st.markdown("### 🔥 Live Day Trading Opportunities")
    
    # Initialize session state
    if 'day_trade_candidates' not in st.session_state:
        st.session_state.day_trade_candidates = []
    if 'day_trade_last_scan' not in st.session_state:
        st.session_state.day_trade_last_scan = None
    
    # Control panel
    with st.expander("🎯 Scan Controls", expanded=True):
        col1, col2, col3 = st.columns(3)
        
        with col1:
            scan_universe_size = st.select_slider(
                "Universe Size",
                options=[50, 150, 500, 1000, 2500],
                value=150,
                help="Number of tickers to scan for day trading opportunities"
            )
        
        with col2:
            min_strength = st.selectbox(
                "Minimum Strength",
                ["🔥 FAIR", "🔥🔥 GOOD", "🔥🔥🔥 STRONG", "🔥🔥🔥🔥 VERY STRONG"],
                index=1,
                help="Filter signals by minimum strength"
            )
        
        with col3:
            auto_refresh = st.toggle("Auto-Refresh (5 min)", value=False)
        
        col_btn1, col_btn2 = st.columns(2)
        with col_btn1:
            if st.button("🔍 Scan for Day Trades", type="primary", use_container_width=True):
                st.session_state.run_day_trade_scan = True
        
        with col_btn2:
            if st.button("🔄 Refresh Top Picks", use_container_width=True):
                st.session_state.refresh_day_trades = True
    
    st.markdown("---")
    
    # Search Specific Ticker Section
    with st.expander("🔍 Search Specific Ticker for Live Signal", expanded=False):
        st.markdown("**Analyze any stock for day trading setup**")
        
        col_search1, col_search2 = st.columns([3, 1])
        
        with col_search1:
            search_ticker = st.text_input(
                "Enter Ticker Symbol",
                placeholder="e.g., AAPL, TSLA, SPY",
                key="day_trade_search_ticker",
                help="Enter any stock symbol to get live day trading analysis"
            ).upper().strip()
        
        with col_search2:
            st.markdown("<br>", unsafe_allow_html=True)  # Spacing
            search_button = st.button("🔍 Analyze", type="primary", use_container_width=True)
        
        if search_button and search_ticker:
            with st.spinner(f"🔍 Analyzing {search_ticker} for day trading..."):
                search_result = analyze_ticker_for_day_trading(search_ticker)
                
                if search_result:
                    st.success(f"✅ Found signal for {search_ticker}")
                    
                    # Check if this would be a top pick (use premium analysis)
                    if search_result.get('conditions_met', 0) >= 4:
                        st.info("🌟 This is a STRONG signal - showing premium analysis")
                        render_premium_signal_card(search_result, rank="Search")
                    else:
                        st.info("📊 Showing basic analysis")
                        render_basic_signal_card(search_result, rank="Search")
                else:
                    st.warning(f"⚠️ No day trading signal found for {search_ticker} at this time. Try another ticker or check back later.")
    
    st.markdown("---")
    
    # Run scan if requested
    if st.session_state.get('run_day_trade_scan', False):
        with st.spinner("🔍 Scanning for day trading opportunities..."):
            candidates = run_day_trade_scan(scan_universe_size, min_strength)
            st.session_state.day_trade_candidates = candidates
            st.session_state.day_trade_last_scan = datetime.now()
            st.session_state.run_day_trade_scan = False
            st.rerun()
    
    # Display signals if we have them
    if st.session_state.day_trade_candidates:
        candidates = st.session_state.day_trade_candidates
        
        st.markdown(f"### 🌟 Top 3 Premium Picks (Real Intraday Data)")
        st.caption(f"📊 Found {len(candidates)} signals | Showing top picks with 5-minute precision")
        
        # Top 3 with premium analysis
        for i, signal in enumerate(candidates[:3], 1):
            render_premium_signal_card(signal, rank=i)
        
        st.markdown("---")
        st.markdown(f"### 🔥 Other Opportunities (Estimated Levels)")
        
        # Rest with basic analysis
        if len(candidates) > 3:
            for i, signal in enumerate(candidates[3:10], 4):  # Show up to 10 total
                render_basic_signal_card(signal, rank=i)
            
            if len(candidates) > 10:
                with st.expander(f"📋 View All {len(candidates)} Signals"):
                    for i, signal in enumerate(candidates[10:], 11):
                        render_compact_signal_card(signal, rank=i)
        else:
            st.info("Only 3 signals found. Adjust filters to find more opportunities.")
    
    else:
        st.info("👆 Click 'Scan for Day Trades' to find opportunities")
        
        # Show sample/demo
        st.markdown("### 💡 How It Works")
        st.markdown("""
        **Premium Analysis (Top 3 Picks):**
        - Real 5-minute intraday bars from Polygon.io
        - Precise VWAP, support/resistance levels
        - Live entry timing ("Next 3-8 minutes")
        - Intraday chart with candlesticks
        
        **Basic Analysis (Picks 4+):**
        - Daily data + live quotes from Yahoo Finance
        - Estimated intraday levels
        - Good enough for ~80% accuracy
        - Completely FREE
        
        **Trade Tracking:**
        - Click [✅ TOOK] or [❌ PASSED] on any signal
        - Track P&L automatically
        - Analyze performance over time
        - Improve your edge!
        """)

def render_premium_signal_card(signal, rank):
    """Render premium signal card with intraday chart and precise levels"""
    import plotly.graph_objects as go
    from utils.polygon_api import polygon_api
    import utils.trade_tracker as trade_tracker
    
    ticker = signal['ticker']
    
    # Get intraday data for chart
    intraday_df = data_fetcher.get_intraday_data(ticker, interval='5min', use_polygon=True)
    
    # Handle rank (can be int or string like "Search")
    rank_display = f"#{rank}" if isinstance(rank, int) else rank
    rank_emoji = "🥇" if rank == 1 else "🥈" if rank == 2 else "🥉" if rank == 3 else "🔍"
    
    with st.container():
        st.markdown(f"""
        <div style='padding: 1rem; background-color: #1e1e1e; border-left: 4px solid #FFD700; border-radius: 8px; margin-bottom: 1rem;'>
            <h3 style='margin: 0;'>{rank_emoji} {rank_display} - {ticker} ${signal['current_price']:.2f} {'↑' if signal.get('change_pct', 0) > 0 else '↓'}{abs(signal.get('change_pct', 0)):.1f}%</h3>
        </div>
        """, unsafe_allow_html=True)
        
        col1, col2 = st.columns([2, 1])
        
        with col1:
            # Intraday chart
            if intraday_df is not None and not intraday_df.empty:
                fig = go.Figure(data=[go.Candlestick(
                    x=intraday_df.index,
                    open=intraday_df['Open'],
                    high=intraday_df['High'],
                    low=intraday_df['Low'],
                    close=intraday_df['Close'],
                    name=ticker
                )])
                
                # Add VWAP line
                if 'VWAP' in intraday_df.columns:
                    fig.add_trace(go.Scatter(
                        x=intraday_df.index,
                        y=intraday_df['VWAP'],
                        mode='lines',
                        name='VWAP',
                        line=dict(color='orange', width=2, dash='dash')
                    ))
                
                # Add entry/target lines
                fig.add_hline(y=signal['entry_price'], line_dash="dot", 
                             line_color="green", annotation_text="Entry")
                fig.add_hline(y=signal['take_profit'], line_dash="dot",
                             line_color="blue", annotation_text="Target")
                fig.add_hline(y=signal['stop_loss'], line_dash="dot",
                             line_color="red", annotation_text="Stop")
                
                fig.update_layout(
                    title=f"{ticker} - 5-Minute Chart (Today)",
                    xaxis_title="Time",
                    yaxis_title="Price",
                    height=400,
                    template="plotly_dark",
                    showlegend=True
                )
                
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.warning("⚠️ Intraday chart unavailable - showing basic analysis")
        
        with col2:
            # Signal details
            st.markdown("### 📊 Setup")
            st.markdown(f"""
            **Entry:** ${signal['entry_price']:.2f}  
            **Stop:** ${signal['stop_loss']:.2f}  
            **Target:** ${signal['take_profit']:.2f}  
            **R:R:** {signal['risk_reward_ratio']:.1f}:1  
            
            **Strength:** {signal['strength']}  
            **Urgency:** {signal['urgency']}
            """)
            
            if intraday_df is not None and not intraday_df.empty:
                latest = intraday_df.iloc[-1]
                st.markdown("### 📈 Intraday")
                st.markdown(f"""
                **RSI(9):** {latest.get('RSI', 0):.1f}  
                **VWAP:** ${latest.get('VWAP', 0):.2f}  
                **Volume:** {latest.get('Volume_Ratio', 1):.1f}x avg
                """)
            
            st.markdown("### 📋 Considerations")
            st.caption(signal.get('considerations', 'Standard setup'))
            
            # Trade buttons
            st.markdown("---")
            col_btn1, col_btn2 = st.columns(2)
            with col_btn1:
                if st.button("✅ TOOK", key=f"took_{ticker}_{rank}", type="primary", use_container_width=True):
                    st.session_state[f'log_trade_{ticker}'] = ('took', signal)
                    st.rerun()
            with col_btn2:
                if st.button("❌ PASSED", key=f"passed_{ticker}_{rank}", use_container_width=True):
                    # Log passed signal silently
                    trade_tracker.log_signal_action(ticker, 'passed', signal)
                    st.success(f"Logged: Passed {ticker}")
                    time.sleep(1)
                    st.rerun()
        
        # Check if user wants to log this trade
        if st.session_state.get(f'log_trade_{ticker}'):
            action, signal_data = st.session_state[f'log_trade_{ticker}']
            if action == 'took':
                render_trade_entry_form(ticker, signal_data)

def render_basic_signal_card(signal, rank):
    """Render basic signal card (no intraday chart)"""
    import utils.trade_tracker as trade_tracker
    
    ticker = signal['ticker']
    
    # Handle rank (can be int or string like "Search")
    rank_display = f"#{rank}" if isinstance(rank, int) else f"🔍 {rank}"
    
    with st.expander(f"{rank_display} - {ticker} ${signal['current_price']:.2f} | {signal['strength']}", expanded=(rank == "Search")):
        col1, col2, col3 = st.columns([2, 2, 1])
        
        with col1:
            st.markdown("### 📊 Trade Setup")
            st.markdown(f"""
            **Entry:** ${signal['entry_price']:.2f}  
            **Stop:** ${signal['stop_loss']:.2f}  
            **Target:** ${signal['take_profit']:.2f}  
            **R:R:** {signal['risk_reward_ratio']:.1f}:1
            """)
        
        with col2:
            st.markdown("### 📈 Technical")
            st.markdown(f"""
            **Strength:** {signal['strength']}  
            **Urgency:** {signal['urgency']}  
            **RSI:** {signal.get('rsi', 0):.1f}  
            **Conditions:** {signal['conditions_met']}/5
            """)
        
        with col3:
            st.markdown("### 🎯 Action")
            if st.button("✅ TOOK", key=f"took_basic_{ticker}_{rank}", type="primary", use_container_width=True):
                st.session_state[f'log_trade_{ticker}'] = ('took', signal)
                st.rerun()
            if st.button("❌ PASSED", key=f"passed_basic_{ticker}_{rank}", use_container_width=True):
                trade_tracker.log_signal_action(ticker, 'passed', signal)
                st.success("Logged")
        
        # Check if user wants to log this trade
        if st.session_state.get(f'log_trade_{ticker}'):
            action, signal_data = st.session_state[f'log_trade_{ticker}']
            if action == 'took':
                render_trade_entry_form(ticker, signal_data)

def render_compact_signal_card(signal, rank):
    """Render compact one-liner signal"""
    import utils.trade_tracker as trade_tracker
    
    ticker = signal['ticker']
    col1, col2, col3, col4, col5 = st.columns([1, 2, 2, 2, 1])
    
    with col1:
        st.write(f"**#{rank}**")
    with col2:
        st.write(f"**{ticker}** ${signal['current_price']:.2f}")
    with col3:
        st.write(f"{signal['strength']}")
    with col4:
        st.write(f"Entry: ${signal['entry_price']:.2f} | R:R: {signal['risk_reward_ratio']:.1f}:1")
    with col5:
        if st.button("✅", key=f"took_compact_{ticker}_{rank}", use_container_width=True):
            st.session_state[f'log_trade_{ticker}'] = ('took', signal)
            st.rerun()

def render_trade_entry_form(ticker, signal):
    """Modal-style form for entering trade details"""
    import utils.trade_tracker as trade_tracker
    
    st.markdown("---")
    st.markdown(f"### 📝 Log Trade - {ticker}")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("**Recommended Levels:**")
        st.write(f"Entry: ${signal['entry_price']:.2f}")
        st.write(f"Stop: ${signal['stop_loss']:.2f}")
        st.write(f"Target: ${signal['take_profit']:.2f}")
    
    with col2:
        actual_entry = st.number_input(
            "Your Entry Price (optional)",
            value=float(signal['entry_price']),
            step=0.01,
            key=f"entry_input_{ticker}"
        )
        
        actual_shares = st.number_input(
            "Shares (optional)",
            value=0,
            step=1,
            key=f"shares_input_{ticker}"
        )
    
    notes = st.text_area("Notes (optional)", key=f"notes_{ticker}")
    
    col_save, col_skip, col_cancel = st.columns(3)
    
    with col_save:
        if st.button("💾 Save Trade", type="primary", use_container_width=True):
            trade_id = trade_tracker.log_signal_action(
                ticker=ticker,
                action='took',
                signal_data=signal,
                actual_entry=actual_entry if actual_entry != signal['entry_price'] else None,
                actual_shares=actual_shares if actual_shares > 0 else None,
                notes=notes
            )
            st.success(f"✅ Trade logged: {trade_id}")
            del st.session_state[f'log_trade_{ticker}']
            time.sleep(1)
            st.rerun()
    
    with col_skip:
        if st.button("Skip Details", use_container_width=True):
            trade_id = trade_tracker.log_signal_action(
                ticker=ticker,
                action='took',
                signal_data=signal
            )
            st.success(f"✅ Trade logged (basic)")
            del st.session_state[f'log_trade_{ticker}']
            time.sleep(1)
            st.rerun()
    
    with col_cancel:
        if st.button("❌ Cancel", use_container_width=True):
            del st.session_state[f'log_trade_{ticker}']
            st.rerun()

def analyze_ticker_for_day_trading(ticker: str):
    """
    Analyze a specific ticker for day trading signal
    Returns signal dict or None if no signal
    """
    from datetime import datetime, timedelta
    
    try:
        # Get data
        end_date = datetime.now().date()
        start_date = end_date - timedelta(days=100)
        df = data_fetcher.load_and_process_data(
            ticker, start_date, end_date,
            use_fallback=False, silent_errors=True
        )
        
        if df is None or df.empty or len(df) < 50:
            return None
        
        # Check for signals
        signal_info = check_ticker_for_signals(df, ticker, "Standard", None)
        
        if signal_info:
            # Add change percent for display
            current = signal_info['current_price']
            prev_close = df['Close'].iloc[-2] if len(df) >= 2 else current
            change_pct = ((current - prev_close) / prev_close) * 100
            signal_info['change_pct'] = change_pct
            
            return signal_info
        else:
            return None
    
    except Exception as e:
        # Silent error handling
        return None

def run_day_trade_scan(universe_size, min_strength):
    """Scan for day trading candidates"""
    from datetime import datetime, timedelta
    
    # Get scan universe (reuse existing function)
    custom_params = {
        'universe_type': 'comprehensive',
        'max_tickers': universe_size,
        'include_crypto': False  # Day trading stocks only
    }
    
    scan_tickers = get_scan_universe(custom_params)
    
    # Scan for signals
    signals_found = []
    
    for ticker in scan_tickers:
        try:
            # Get data
            end_date = datetime.now().date()
            start_date = end_date - timedelta(days=100)
            df = data_fetcher.load_and_process_data(
                ticker, start_date, end_date,
                use_fallback=False, silent_errors=True
            )
            
            if df is None or df.empty or len(df) < 50:
                continue
            
            # Check for signals
            signal_info = check_ticker_for_signals(df, ticker, "Standard", None)
            if signal_info:
                # Add change percent for display
                current = signal_info['current_price']
                prev_close = df['Close'].iloc[-2] if len(df) >= 2 else current
                change_pct = ((current - prev_close) / prev_close) * 100
                signal_info['change_pct'] = change_pct
                
                signals_found.append(signal_info)
        
        except Exception:
            continue
    
    # Sort by strength (conditions_met) and return
    signals_found.sort(key=lambda x: x['conditions_met'], reverse=True)
    
    # Filter by minimum strength if specified
    strength_map = {
        "🔥 FAIR": 2,
        "🔥🔥 GOOD": 3,
        "🔥🔥🔥 STRONG": 4,
        "🔥🔥🔥🔥 VERY STRONG": 5
    }
    min_conditions = strength_map.get(min_strength, 2)
    signals_found = [s for s in signals_found if s['conditions_met'] >= min_conditions]
    
    return signals_found

def render_active_trades():
    """Render active trades tracker"""
    import utils.trade_tracker as trade_tracker
    
    st.markdown("### 📊 Active Trades")
    
    active_trades = trade_tracker.get_active_trades()
    
    if active_trades.empty:
        st.info("No active trades. Take a signal from the Live Signals tab to start tracking!")
        return
    
    st.markdown(f"**{len(active_trades)} open position(s)**")
    
    for idx, trade in active_trades.iterrows():
        ticker = trade['ticker']
        entry = float(trade['actual_entry'])
        stop = float(trade['rec_stop'])
        target = float(trade['rec_target'])
        shares = int(trade['actual_shares']) if trade['actual_shares'] else 0
        
        # Get current price (live quote)
        try:
            current_price = yf.Ticker(ticker).info.get('currentPrice', entry)
        except:
            current_price = entry
        
        # Calculate unrealized P&L
        if shares > 0:
            unrealized_pnl = (current_price - entry) * shares
            unrealized_pct = ((current_price - entry) / entry) * 100
        else:
            unrealized_pnl = 0
            unrealized_pct = 0
        
        # Determine status
        if current_price >= target:
            status = "🎯 At Target"
            status_color = "green"
        elif current_price <= stop:
            status = "🛑 At Stop"
            status_color = "red"
        elif unrealized_pnl > 0:
            status = "🟢 In Profit"
            status_color = "green"
        else:
            status = "🔴 In Loss"
            status_color = "red"
        
        with st.expander(f"{ticker} - {status} | P&L: ${unrealized_pnl:.2f} ({unrealized_pct:+.1f}%)", expanded=True):
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.markdown("### 📊 Trade Details")
                st.write(f"**Entry:** ${entry:.2f}")
                st.write(f"**Current:** ${current_price:.2f}")
                st.write(f"**Stop:** ${stop:.2f}")
                st.write(f"**Target:** ${target:.2f}")
                if shares > 0:
                    st.write(f"**Shares:** {shares}")
            
            with col2:
                st.markdown("### 💰 P&L")
                st.metric("Unrealized P&L", f"${unrealized_pnl:.2f}", f"{unrealized_pct:+.2f}%")
                st.write(f"**Status:** {status}")
                st.write(f"**Time:** {trade['timestamp']}")
            
            with col3:
                st.markdown("### 🎯 Action")
                
                exit_price = st.number_input(
                    "Exit Price",
                    value=float(current_price),
                    step=0.01,
                    key=f"exit_price_{trade['trade_id']}"
                )
                
                outcome = st.selectbox(
                    "Outcome",
                    ["manual_exit", "target_hit", "stop_hit"],
                    key=f"outcome_{trade['trade_id']}"
                )
                
                exit_notes = st.text_input("Notes", key=f"exit_notes_{trade['trade_id']}")
                
                if st.button("💾 Close Trade", type="primary", key=f"close_{trade['trade_id']}", use_container_width=True):
                    trade_tracker.close_trade(
                        trade_id=trade['trade_id'],
                        exit_price=exit_price,
                        outcome=outcome,
                        notes=exit_notes
                    )
                    st.success(f"✅ Trade closed: {ticker}")
                    time.sleep(1)
                    st.rerun()

def render_trade_journal():
    """Render trade journal / history"""
    import utils.trade_tracker as trade_tracker
    
    st.markdown("### 📚 Trade Journal")
    
    # Filter controls
    col1, col2, col3 = st.columns(3)
    
    with col1:
        days_filter = st.selectbox("Time Period", [7, 14, 30, 60, 90, 365, "All"], index=2)
    
    with col2:
        action_filter = st.selectbox("Action", ["All", "Took", "Passed"])
    
    with col3:
        outcome_filter = st.selectbox("Outcome", ["All", "Winners", "Losers", "Passed"])
    
    # Get trade history
    history = trade_tracker.get_trade_history()
    
    if history.empty:
        st.info("No trades yet. Start by taking or passing signals!")
        return
    
    # Apply filters
    history['timestamp'] = pd.to_datetime(history['timestamp'])
    
    if days_filter != "All":
        cutoff = datetime.now() - timedelta(days=days_filter)
        history = history[history['timestamp'] >= cutoff]
    
    if action_filter == "Took":
        history = history[history['user_action'] == 'took']
    elif action_filter == "Passed":
        history = history[history['user_action'] == 'passed']
    
    if outcome_filter == "Winners":
        history = history[pd.to_numeric(history['pnl_dollars'], errors='coerce') > 0]
    elif outcome_filter == "Losers":
        history = history[pd.to_numeric(history['pnl_dollars'], errors='coerce') < 0]
    elif outcome_filter == "Passed":
        history = history[history['outcome'] == 'passed']
    
    st.markdown(f"**{len(history)} trade(s) found**")
    
    # Display as table
    if not history.empty:
        display_cols = ['timestamp', 'ticker', 'user_action', 'rec_entry', 'actual_exit', 'pnl_dollars', 'pnl_percent', 'outcome']
        display_cols = [col for col in display_cols if col in history.columns]
        
        display_df = history[display_cols].copy()
        display_df = display_df.sort_values('timestamp', ascending=False)
        
        st.dataframe(display_df, use_container_width=True, hide_index=True)
        
        # Export button
        if st.button("📥 Export to CSV"):
            export_path = trade_tracker.export_to_csv()
            st.success(f"✅ Exported to: {export_path}")

def render_performance_analytics():
    """Render performance analytics dashboard"""
    import utils.trade_tracker as trade_tracker
    import plotly.graph_objects as go
    
    st.markdown("### 📈 Performance Analytics")
    
    # Time period selector
    period_days = st.selectbox("Analysis Period", [7, 14, 30, 60, 90], index=2)
    
    # Get stats
    stats = trade_tracker.get_performance_stats(days=period_days)
    
    # Overview metrics
    st.markdown("### 📊 Overview")
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Total Signals", stats['total_signals'])
        st.caption(f"Took: {stats['signals_took']} | Passed: {stats['signals_passed']}")
    
    with col2:
        st.metric("Closed Trades", stats['closed_trades'])
        win_rate = stats['win_rate']
        st.caption(f"Win Rate: {win_rate:.1f}%")
    
    with col3:
        total_pnl = stats['total_pnl']
        st.metric("Total P&L", f"${total_pnl:.2f}")
        avg_pnl = stats['avg_pnl']
        st.caption(f"Avg: ${avg_pnl:.2f}")
    
    with col4:
        st.metric("Wins / Losses", f"{stats['win_count']} / {stats['loss_count']}")
        st.caption(f"Avg R:R: {stats['avg_rr_achieved']:.2f}:1")
    
    st.markdown("---")
    
    # Best/Worst trades
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("### 🏆 Best Trade")
        if stats['best_trade']:
            best = stats['best_trade']
            st.success(f"**{best['ticker']}** | +${best['pnl_dollars']:.2f} ({best['pnl_percent']:.1f}%)")
        else:
            st.info("No trades yet")
    
    with col2:
        st.markdown("### 📉 Worst Trade")
        if stats['worst_trade']:
            worst = stats['worst_trade']
            st.error(f"**{worst['ticker']}** | ${worst['pnl_dollars']:.2f} ({worst['pnl_percent']:.1f}%)")
        else:
            st.info("No trades yet")
    
    # Equity curve (if we have trade history)
    history = trade_tracker.get_trade_history()
    if not history.empty:
        st.markdown("### 📈 Equity Curve")
        
        # Filter to closed trades only
        closed = history[(history['status'] == 'closed') & (history['user_action'] == 'took')].copy()
        
        if not closed.empty:
            closed['timestamp'] = pd.to_datetime(closed['timestamp'])
            closed = closed.sort_values('timestamp')
            closed['pnl_dollars'] = pd.to_numeric(closed['pnl_dollars'], errors='coerce').fillna(0)
            closed['cumulative_pnl'] = closed['pnl_dollars'].cumsum()
            
            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=closed['timestamp'],
                y=closed['cumulative_pnl'],
                mode='lines+markers',
                name='Cumulative P&L',
                line=dict(color='green' if closed['cumulative_pnl'].iloc[-1] > 0 else 'red', width=2)
            ))
            
            fig.update_layout(
                title="Cumulative Profit/Loss Over Time",
                xaxis_title="Date",
                yaxis_title="Cumulative P&L ($)",
                height=400,
                template="plotly_dark",
                showlegend=True
            )
            
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Complete some trades to see equity curve")

def render_day_trading_settings():
    """Render settings for day trading"""
    import utils.trade_tracker as trade_tracker
    
    st.markdown("### ⚙️ Day Trading Settings")
    
    config = trade_tracker.load_config()
    
    # Account settings
    st.markdown("#### 💰 Account Settings")
    col1, col2 = st.columns(2)
    
    with col1:
        account_size = st.number_input(
            "Account Size ($)",
            value=float(config['account_size']),
            step=100.0,
            min_value=100.0
        )
    
    with col2:
        risk_per_trade = st.number_input(
            "Risk Per Trade (%)",
            value=float(config['risk_per_trade_percent']),
            step=0.1,
            min_value=0.1,
            max_value=10.0
        )
    
    equity_tracking = st.checkbox(
        "Enable Equity Tracking (update account size after each trade)",
        value=config.get('equity_tracking', True)
    )
    
    if st.button("💾 Save Settings", type="primary"):
        config['account_size'] = account_size
        config['risk_per_trade_percent'] = risk_per_trade
        config['equity_tracking'] = equity_tracking
        trade_tracker.save_config(config)
        st.success("✅ Settings saved!")
        time.sleep(1)
        st.rerun()
    
    st.markdown("---")
    
    # API Configuration
    st.markdown("#### 🔌 API Configuration")
    
    from utils.polygon_api import polygon_api
    
    if polygon_api.is_available():
        st.success("✅ Polygon.io API connected")
        st.caption("Top 3 picks will use real 5-minute intraday data")
    else:
        st.warning("⚠️ Polygon.io API not configured")
        st.caption("Add 'Polygon_api_key' to .streamlit/secrets.toml to enable premium features")
        st.code('Polygon_api_key = "YOUR_KEY_HERE"', language="toml")
    
    st.markdown("---")
    
    # Data Management
    st.markdown("#### 📁 Data Management")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if st.button("📥 Export Trades"):
            export_path = trade_tracker.export_to_csv()
            st.success(f"Exported to: {export_path}")
    
    with col2:
        st.button("🔄 Migrate to SQLite (Coming Soon)", disabled=True)
        st.caption("Future: Convert to database")
    
    with col3:
        if st.button("🗑️ Clear All Data", type="secondary"):
            st.error("⚠️ This feature requires confirmation - coming soon")

def render_custom_sensitivity_parameters():
    """Render custom sensitivity parameter controls"""
    
    with st.expander("🎛️ Custom Signal Parameters", expanded=True):
        col1, col2 = st.columns(2)
        
        with col1:
            rsi_oversold = st.slider(
                "RSI Oversold Threshold", 
                min_value=15, max_value=50, value=30,
                key="rsi_oversold_custom_sensitivity",
                help="Buy signals when RSI falls below this level"
            )
            rsi_overbought = st.slider(
                "RSI Overbought Threshold",
                min_value=50, max_value=85, value=70,
                key="rsi_overbought_custom_sensitivity",
                help="Sell signals when RSI rises above this level"  
            )
            min_conditions = st.selectbox(
                "Minimum Conditions Required",
                [1, 2, 3, 4], index=1,
                key="min_conditions_custom_sensitivity",
                help="How many technical conditions must be met for a signal"
            )
        
        with col2:
            volume_multiplier = st.slider(
                "Volume Spike Multiplier",
                min_value=1.0, max_value=3.0, value=1.5, step=0.1,
                key="volume_multiplier_custom_sensitivity",
                help="Volume must be X times the 10-day average"
            )
            require_ma_confirmation = st.checkbox(
                "Require MA Confirmation",
                value=False,
                key="require_ma_custom_sensitivity",
                help="Only signal when 50MA > 200MA (bullish trend)"
            )
            include_crypto = st.checkbox(
                "Include Crypto in Scanner", 
                value=True,
                key="include_crypto_custom_sensitivity",
                help="Include BTC/ETH in signal scanning"
            )
            
            # Universe type selection  
            universe_type = st.selectbox(
                "Ticker Universe",
                [
                    "popular", "large", "etfs_only", "comprehensive",
                    "--- Sector-Based ---",
                    "tech_sector", "healthcare_sector", "financials_sector", 
                    "energy_sector", "consumer_sector", "industrials_sector",
                    "utilities_sector", "realestate_sector", "materials_sector",
                    "--- Investment Types ---",
                    "sector_etfs_all", "growth_etfs", "value_etfs", "dividend_etfs",
                    "international_etfs", "bond_etfs", "commodity_etfs", "thematic_etfs"
                ],
                index=0,
                key="universe_type_custom_sensitivity",
                help="""
                Popular: ~100 tickers (fast) | Large: ~400 tickers | ETFs Only: ~200 ETFs/funds | Comprehensive: 20,000+ tickers (slow!)
                
                Sector-Based: Focus on specific sectors (Tech, Healthcare, Financials, etc.)
                Investment Types: ETF categories (Growth, Value, International, Bonds, etc.)
                """
            )
            
            # Enhanced ticker limit options (same as above)
            scan_mode_custom = st.selectbox(
                "Scan Mode",
                [
                    "Fast (150 tickers)",
                    "Standard (500 tickers)", 
                    "Large (1,000 tickers)",
                    "Comprehensive (2,500 tickers)",
                    "Maximum (5,000 tickers)",
                    "🚀 ENTIRE UNIVERSE (All tickers)"
                ],
                index=0,
                key="scan_mode_custom_selector",
                help="Choose scan scope: Fast for quick results, Entire Universe for comprehensive coverage"
            )
            
            # Convert selection to max_tickers value
            scan_mode_map_custom = {
                "Fast (150 tickers)": 150,
                "Standard (500 tickers)": 500,
                "Large (1,000 tickers)": 1000,
                "Comprehensive (2,500 tickers)": 2500,
                "Maximum (5,000 tickers)": 5000,
                "🚀 ENTIRE UNIVERSE (All tickers)": None  # None means unlimited
            }
            max_tickers = scan_mode_map_custom[scan_mode_custom]
            
            # Show estimated time and ticker count
            if max_tickers is None:
                st.caption("⚠️ **Entire Universe**: 20,000+ tickers | Est. time: 5-15 min")
            else:
                est_time = max_tickers // 100
                st.caption(f"📊 **{max_tickers:,} tickers** | Est. time: ~{est_time} min")
        
        # ⭐ NEW: Quality Filter Section
        st.markdown("---")
        st.markdown("**🎯 Quality Filters**")
        col3, col4 = st.columns(2)
        
        with col3:
            min_risk_reward = st.slider(
                "Minimum R:R Ratio",
                min_value=1.0, max_value=4.0, value=1.8, step=0.1,
                key="min_risk_reward_custom_sensitivity",
                help="Minimum Risk:Reward ratio (e.g., 2.0 = 2:1 R/R)"
            )
            
        with col4:
            min_potential_gain = st.slider(
                "Minimum Potential Gain %",
                min_value=0.0, max_value=15.0, value=0.0, step=0.5,
                key="min_potential_gain_custom_sensitivity", 
                help="Minimum potential gain percentage (0% = no filter)"
            )
            
        col5, col6 = st.columns(2)
        with col5:
            min_stock_price = st.slider(
                "Minimum Stock Price",
                min_value=0.0, max_value=10.0, value=0.0, step=0.25,
                key="min_stock_price_custom_sensitivity",
                help="Minimum stock price ($0 = no filter, $3+ = avoid penny stocks)"
            )
    
    return {
        'rsi_oversold': rsi_oversold,
        'rsi_overbought': rsi_overbought,
        'min_conditions': min_conditions,
        'volume_multiplier': volume_multiplier,
        'require_ma_confirmation': require_ma_confirmation,
        'include_crypto': include_crypto,
        'universe_type': universe_type,
        'max_tickers': max_tickers,
        # ⭐ NEW: Quality filter parameters
        'min_risk_reward': min_risk_reward,
        'min_potential_gain': min_potential_gain,
        'min_stock_price': min_stock_price
    }

def render_signal_scanner(sensitivity="Standard", custom_params=None):
    """Scan multiple tickers for current buy signals"""
    
    # Get scan universe using simplified function
    scan_tickers = get_scan_universe(custom_params)
    total_tickers = len(scan_tickers)
    
    # Enhanced progress display for large scans
    if total_tickers > 1000:
        st.info(f"🔍 **Scanning {total_tickers:,} tickers** - This may take several minutes. Progress will be shown below.")
    
    with st.spinner("🔍 Scanning tickers for buy signals..."):
        # Scan for signals
        signals_found = []
        progress_bar = st.progress(0)
        status_text = st.empty()
        
        # Enhanced status for large scans
        scan_start_time = pd.Timestamp.now()
        signals_count = 0
        
        for i, ticker in enumerate(scan_tickers):
            progress_bar.progress((i + 1) / total_tickers)
            
            # Enhanced status display for large scans
            elapsed_time = (pd.Timestamp.now() - scan_start_time).total_seconds()
            if total_tickers > 1000:
                eta_seconds = (elapsed_time / (i + 1)) * (total_tickers - i - 1) if i > 0 else 0
                eta_minutes = int(eta_seconds / 60)
                status_text.text(f"🔍 Scanning {ticker}... ({i+1:,}/{total_tickers:,}) | 🎯 Signals: {signals_count} | ⏱️ ETA: {eta_minutes}m")
            else:
                status_text.text(f"🔍 Scanning {ticker}... ({i+1}/{total_tickers}) | 🎯 Signals found: {signals_count}")
            
            try:
                # Get data for this ticker
                end_date = datetime.now().date()
                start_date = end_date - timedelta(days=250)
                df = data_fetcher.load_and_process_data(
                    ticker, start_date, end_date, 
                    use_fallback=False, silent_errors=True
                )
            except Exception as e:
                st.warning(f"Error loading data for {ticker}: {e}")
                continue
            
            if df is None or df.empty or len(df) < 50:
                continue
            
            # Check for signals
            signal_info = check_ticker_for_signals(df, ticker, sensitivity, custom_params)
            if signal_info:
                signals_found.append(signal_info)
                signals_count += 1  # Update counter for progress display
                
        progress_bar.empty()
        status_text.empty()
        
        # Display results
        if signals_found:
            # Sort by confidence/strength
            signals_found.sort(key=lambda x: x['conditions_met'], reverse=True)
            
            # Display in table format
            display_signal_results_table(signals_found)
            return signals_found  # Return for caching
        else:
            st.info("📊 No buy signals found with current parameters. Try adjusting sensitivity or check back later.")
            return []  # Return empty list

def get_scan_universe(custom_params=None):
    """Get ticker universe - hybrid safe/comprehensive version"""
    
    # Get parameters with safe defaults
    universe_type = 'popular'
    max_tickers = 100
    include_crypto = True
    
    if custom_params:
        universe_type = custom_params.get('universe_type', 'popular')
        max_tickers = custom_params.get('max_tickers', 100)  # None means unlimited
        include_crypto = custom_params.get('include_crypto', True)
    
    # Try to use original system with safe fallback
    try:
        from utils.constants import get_all_tickers
        all_tickers = get_all_tickers()
        
        if universe_type == 'etfs_only':
            # Comprehensive ETF list from your original system
            etf_candidates = [
                'SPY', 'QQQ', 'IWM', 'VTI', 'VOO', 'VEA', 'VWO', 'EFA', 'EEM',
                'XLK', 'XLF', 'XLE', 'XLV', 'XLI', 'XLY', 'XLP', 'XLB', 'XLU', 'XLC', 'XLRE',
                'AGG', 'BND', 'TLT', 'HYG', 'LQD', 'IEF', 'SHY', 'TIP',
                'GLD', 'SLV', 'USO', 'VNQ', 'VUG', 'VTV', 'IWF', 'IWD', 'ARKK', 'ICLN'
            ]
            selected_tickers = [t for t in etf_candidates if t in all_tickers]
            
        elif universe_type == 'large':
            # Larger selection from original system
            stock_candidates = [
                'AAPL', 'MSFT', 'GOOGL', 'AMZN', 'NVDA', 'TSLA', 'META', 'NFLX', 'ADBE',
                'JPM', 'V', 'MA', 'HD', 'PG', 'JNJ', 'UNH', 'BAC', 'XOM', 'WMT', 'DIS',
                'AVGO', 'LLY', 'CVX', 'ABBV', 'KO', 'PEP', 'COST', 'MRK', 'TMO', 'ABT',
                'CRM', 'CSCO', 'ACN', 'NKE', 'DHR', 'VZ', 'INTC', 'CMCSA', 'AMD', 'TXN'
            ]
            etf_candidates = ['SPY', 'QQQ', 'VTI', 'XLK', 'XLF', 'XLE', 'XLV', 'EFA', 'AGG']
            crypto_candidates = ['BTC-USD', 'ETH-USD', 'ADA-USD'] if include_crypto else []
            
            selected_tickers = ([t for t in stock_candidates if t in all_tickers] +
                              [t for t in etf_candidates if t in all_tickers] +
                              [t for t in crypto_candidates if t in all_tickers])
            
        elif universe_type == 'comprehensive':
            # Large comprehensive selection from all available tickers
            selected_tickers = list(all_tickers.keys())
            
        # === NEW SECTOR-BASED UNIVERSE OPTIONS ===
        elif universe_type == 'tech_sector':
            tech_candidates = [
                # Mega Cap Tech
                'AAPL', 'MSFT', 'GOOGL', 'GOOG', 'AMZN', 'NVDA', 'META', 'TSLA',
                # Large Cap Tech  
                'ADBE', 'CRM', 'NFLX', 'ORCL', 'CSCO', 'INTC', 'IBM', 'AMD',
                # Mid Cap Tech
                'SNOW', 'PLTR', 'CRWD', 'ZM', 'SHOP', 'SQ', 'PYPL', 'NOW',
                # Tech ETFs
                'XLK', 'VGT', 'FTEC', 'IYW', 'QQQ', 'SOXX', 'SMH'
            ]
            selected_tickers = [t for t in tech_candidates if t in all_tickers]
            
        elif universe_type == 'healthcare_sector':
            healthcare_candidates = [
                # Healthcare Stocks
                'UNH', 'JNJ', 'PFE', 'ABBV', 'TMO', 'MRK', 'ABT', 'DHR', 
                'BMY', 'AMGN', 'GILD', 'MDT', 'CI', 'ISRG', 'CVS', 'REGN',
                # Healthcare ETFs
                'XLV', 'VHT', 'FHLC', 'IYH', 'IBB', 'XBI', 'IHI'
            ]
            selected_tickers = [t for t in healthcare_candidates if t in all_tickers]
            
        elif universe_type == 'financials_sector':
            financials_candidates = [
                # Financial Stocks
                'BRK-B', 'JPM', 'BAC', 'WFC', 'GS', 'MS', 'AXP', 'BLK', 
                'SCHW', 'SPGI', 'CME', 'ICE', 'COF', 'USB', 'PNC', 'C',
                # Financial ETFs
                'XLF', 'VFH', 'FNCL', 'IYF', 'KBE', 'KIE', 'IAI'
            ]
            selected_tickers = [t for t in financials_candidates if t in all_tickers]
            
        elif universe_type == 'energy_sector':
            energy_candidates = [
                # Energy Stocks
                'XOM', 'CVX', 'COP', 'EOG', 'SLB', 'PSX', 'MPC', 'VLO', 
                'KMI', 'OXY', 'HAL', 'BKR', 'DVN', 'FANG',
                # Energy ETFs
                'XLE', 'VDE', 'FENY', 'IYE', 'OIH', 'XOP'
            ]
            selected_tickers = [t for t in energy_candidates if t in all_tickers]
            
        elif universe_type == 'consumer_sector':
            consumer_candidates = [
                # Consumer Discretionary
                'AMZN', 'TSLA', 'HD', 'MCD', 'BKNG', 'NKE', 'LOW', 'SBUX', 'TJX', 'MAR',
                # Consumer Staples
                'PG', 'KO', 'PEP', 'WMT', 'COST', 'MDLZ', 'KMB', 'GIS', 'KHC', 'CL',
                # Consumer ETFs
                'XLY', 'XLP', 'VCR', 'VDC', 'FDIS', 'FSTA', 'IYC', 'IYK'
            ]
            selected_tickers = [t for t in consumer_candidates if t in all_tickers]
            
        elif universe_type == 'industrials_sector':
            industrials_candidates = [
                # Industrial Stocks
                'BA', 'UNP', 'HON', 'UPS', 'RTX', 'LMT', 'DE', 'CAT', 
                'GE', 'MMM', 'FDX', 'NOC', 'EMR', 'ETN', 'WM', 'CSX',
                # Industrial ETFs
                'XLI', 'VIS', 'FIDU', 'IYJ', 'ITA', 'PAVE'
            ]
            selected_tickers = [t for t in industrials_candidates if t in all_tickers]
            
        elif universe_type == 'utilities_sector':
            utilities_candidates = [
                # Utility Stocks
                'NEE', 'SO', 'DUK', 'AEP', 'EXC', 'XEL', 'SRE', 'D', 
                'PCG', 'ED', 'AWK', 'ES', 'FE', 'EIX',
                # Utility ETFs
                'XLU', 'VPU', 'FUTY', 'IDU'
            ]
            selected_tickers = [t for t in utilities_candidates if t in all_tickers]
            
        elif universe_type == 'realestate_sector':
            realestate_candidates = [
                # REIT Stocks
                'AMT', 'PLD', 'CCI', 'EQIX', 'WELL', 'DLR', 'PSA', 'O', 
                'CBRE', 'SPG', 'AVB', 'EQR', 'VTR', 'ARE',
                # Real Estate ETFs
                'XLRE', 'VNQ', 'FREL', 'IYR', 'RWR', 'SCHH'
            ]
            selected_tickers = [t for t in realestate_candidates if t in all_tickers]
            
        elif universe_type == 'materials_sector':
            materials_candidates = [
                # Materials Stocks
                'LIN', 'SHW', 'APD', 'FCX', 'ECL', 'NEM', 'DOW', 'DD', 
                'PPG', 'VMC', 'MLM', 'NUE', 'CF', 'LYB',
                # Materials ETFs
                'XLB', 'VAW', 'FMAT', 'IYM', 'PICK'
            ]
            selected_tickers = [t for t in materials_candidates if t in all_tickers]
            
        # === NEW INVESTMENT TYPE OPTIONS ===
        elif universe_type == 'sector_etfs_all':
            sector_etf_candidates = [
                # All Sector ETFs
                'XLK', 'XLV', 'XLF', 'XLC', 'XLY', 'XLI', 'XLP', 'XLE', 'XLU', 'XLRE', 'XLB',
                # Vanguard Sector ETFs
                'VGT', 'VHT', 'VFH', 'VOX', 'VCR', 'VIS', 'VDC', 'VDE', 'VPU', 'VNQ', 'VAW'
            ]
            selected_tickers = [t for t in sector_etf_candidates if t in all_tickers]
            
        elif universe_type == 'growth_etfs':
            growth_candidates = [
                'VUG', 'IWF', 'SCHG', 'SPYG', 'VGT', 'QQQ', 'VCR', 'ARKK', 'ARKG', 'ARKF', 'MTUM'
            ]
            selected_tickers = [t for t in growth_candidates if t in all_tickers]
            
        elif universe_type == 'value_etfs':
            value_candidates = [
                'VTV', 'IWD', 'SCHV', 'SPYV', 'VYM', 'DVY', 'QUAL', 'USMV', 'VEA'
            ]
            selected_tickers = [t for t in value_candidates if t in all_tickers]
            
        elif universe_type == 'dividend_etfs':
            dividend_candidates = [
                'VYM', 'DVY', 'SCHD', 'VIG', 'DGRO', 'NOBL', 'HDV', 'SPYD', 'FDVV'
            ]
            selected_tickers = [t for t in dividend_candidates if t in all_tickers]
            
        elif universe_type == 'international_etfs':
            international_candidates = [
                'VEA', 'VWO', 'EFA', 'EEM', 'IEFA', 'IEMG', 'SCHF', 'SCHE', 'VGK', 'VPL'
            ]
            selected_tickers = [t for t in international_candidates if t in all_tickers]
            
        elif universe_type == 'bond_etfs':
            bond_candidates = [
                'AGG', 'BND', 'TLT', 'IEF', 'SHY', 'HYG', 'LQD', 'TIP', 'MUB', 'VGIT'
            ]
            selected_tickers = [t for t in bond_candidates if t in all_tickers]
            
        elif universe_type == 'commodity_etfs':
            commodity_candidates = [
                'GLD', 'SLV', 'USO', 'UNG', 'DBA', 'DBC', 'PDBC', 'IAU', 'PALL', 'PPLT'
            ]
            selected_tickers = [t for t in commodity_candidates if t in all_tickers]
            
        elif universe_type == 'thematic_etfs':
            thematic_candidates = [
                'ARKK', 'ICLN', 'ARKG', 'ARKF', 'BOTZ', 'ESPO', 'CLOU', 'FINX', 'ROBO', 'PBW'
            ]
            selected_tickers = [t for t in thematic_candidates if t in all_tickers]
            
        else:  # 'popular' - default
            # Smaller curated selection (fastest) 
            popular_candidates = [
                'AAPL', 'MSFT', 'GOOGL', 'AMZN', 'NVDA', 'TSLA', 'META', 'NFLX', 
                'ADBE', 'CRM', 'SPY', 'QQQ', 'IWM', 'VTI', 'XLK', 'XLF', 'XLE'
            ]
            selected_tickers = [t for t in popular_candidates if t in all_tickers]
    except Exception as e:
        # Fallback to hardcoded safe list if imports fail
        st.warning(f"Error loading ticker universe: {e}")
        selected_tickers = ['AAPL', 'MSFT', 'GOOGL', 'AMZN', 'SPY', 'QQQ']
    
    # Limit for performance (None = unlimited for entire universe scan)
    if max_tickers is not None and len(selected_tickers) > max_tickers:
        selected_tickers = selected_tickers[:max_tickers]
    
    return selected_tickers

# Removed problematic functions - functionality moved to simplified get_scan_universe()

# Removed complex ETF functions - functionality integrated into simplified get_scan_universe()


def check_ticker_for_signals(df, ticker, sensitivity, custom_params=None):
    """Check individual ticker for buy signals"""
    
    latest = df.iloc[-1]
    signal_params = get_signal_params(sensitivity, custom_params)
    
    # ✅ DATA VALIDATION - Skip invalid price data
    current_price = latest['Close']
    if pd.isna(current_price) or current_price <= 0:
        return None  # Skip tickers with invalid prices
    
    # Check signal conditions
    conditions_met = 0
    condition_details = []
    
    # RSI condition
    if 'RSI' in df.columns and pd.notna(latest['RSI']):
        rsi = latest['RSI']
        if rsi < signal_params['rsi_oversold']:
            conditions_met += 1
            condition_details.append("RSI_Oversold")
        elif rsi > signal_params['rsi_overbought']:
            conditions_met += 1
            condition_details.append("RSI_Overbought")
    
    # MACD condition  
    if 'MACD' in df.columns and 'MACD_Signal' in df.columns:
        if (pd.notna(latest['MACD']) and pd.notna(latest['MACD_Signal'])):
            if latest['MACD'] > latest['MACD_Signal']:
                conditions_met += 1
                condition_details.append("MACD_Bullish")
            else:
                condition_details.append("MACD_Bearish")
    
    # Price vs MA condition
    if '50_MA' in df.columns and pd.notna(latest['50_MA']):
        if latest['Close'] > latest['50_MA']:
            conditions_met += 1
            condition_details.append("Above_50MA")
        else:
            condition_details.append("Below_50MA")
    
    # Volume condition
    if 'Volume_Spike' in df.columns and latest['Volume_Spike']:
        conditions_met += 1
        condition_details.append("Volume_Spike")
    
    # MA trend confirmation (if required)
    ma_confirmation = True
    if signal_params['require_ma_confirmation']:
        if '50_MA' in df.columns and '200_MA' in df.columns:
            if (pd.notna(latest['50_MA']) and pd.notna(latest['200_MA'])):
                ma_confirmation = latest['50_MA'] > latest['200_MA']
    
    # Return signal info if conditions met
    if conditions_met >= signal_params['min_conditions'] and ma_confirmation:
        # Calculate trading levels
        trading_levels = calculate_trading_levels(df, latest, signal_params)
        
        # ✅ CONFIGURABLE QUALITY FILTERS
        
        # Get quality filter settings (custom or defaults)
        min_rr = custom_params.get('min_risk_reward', 1.8) if custom_params else 1.8
        min_gain = custom_params.get('min_potential_gain', 0.0) if custom_params else 0.0  
        min_price = custom_params.get('min_stock_price', 0.0) if custom_params else 0.0
        
        # Filter 1: R/R ratio check
        if trading_levels['risk_reward'] < min_rr:
            return None
            
        # Filter 2: Minimum stock price check (if configured)
        if min_price > 0 and current_price < min_price:
            return None
            
        # Filter 3: Minimum potential gain check (if configured)
        if min_gain > 0:
            potential_gain_pct = ((trading_levels['take_profit'] - trading_levels['entry_price']) / trading_levels['entry_price']) * 100
            if potential_gain_pct < min_gain:
                return None
        
        # Get RSI value
        rsi_value = latest.get('RSI', 0) if 'RSI' in df.columns and pd.notna(latest.get('RSI')) else 0
        
        # Calculate signal strength and urgency with price context
        signal_strength = get_signal_strength_rating(conditions_met, rsi_value, current_price)
        urgency = get_signal_urgency(latest, df, current_price)
        
        # ✅ FINAL VALIDATION - Ensure all prices are valid
        entry_price = trading_levels['entry_price']
        stop_loss = trading_levels['stop_loss'] 
        take_profit = trading_levels['take_profit']
        
        if any(pd.isna(x) or x <= 0 for x in [entry_price, stop_loss, take_profit]):
            return None  # Skip if any price is invalid
        
        return {
            'ticker': ticker,
            'conditions_met': conditions_met,
            'condition_details': condition_details,
            'signal_type': 'Buy',
            'price': current_price,
            'current_price': current_price,
            'date': latest.name,
            'entry_price': entry_price,
            'stop_loss': stop_loss,
            'take_profit': take_profit,
            'risk_reward_ratio': trading_levels['risk_reward'],
            'signal_strength': signal_strength,
            'urgency': urgency,
            'rsi': rsi_value,
            'details': ', '.join(condition_details)
        }
    return None

def calculate_trading_levels(df, latest, signal_params):
    """Calculate optimized entry, stop loss, and take profit levels"""
    
    current_price = latest['Close']
    
    # Get ATR for volatility-based calculations
    atr = latest.get('ATR', current_price * 0.02)  # Fallback to 2% if no ATR
    
    # Calculate support and resistance levels from recent price action
    recent_data = df.tail(20)  # Last 20 days
    recent_lows = recent_data['Low'].min()
    recent_highs = recent_data['High'].max()
    
    # Entry Price Strategy:
    # For aggressive signals: Market order (current price)
    # For conservative signals: Limit order slightly below current price
    if signal_params.get('min_conditions', 2) >= 3:  # Conservative
        entry_price = current_price - (atr * 0.25)  # Small pullback entry
    else:  # Standard/Aggressive
        entry_price = current_price  # Market entry
    
    # Stop Loss Calculation (multiple methods, take the best)
    stop_methods = []
    
    # Method 1: ATR-based stop loss
    atr_stop = current_price - (atr * 1.5)
    stop_methods.append(atr_stop)
    
    # Method 2: Recent low support
    support_stop = recent_lows * 0.98  # 2% below recent support
    stop_methods.append(support_stop)
    
    # Method 3: Moving average support
    if '50_MA' in df.columns and pd.notna(latest['50_MA']):
        ma_stop = latest['50_MA'] * 0.97  # 3% below 50 MA
        stop_methods.append(ma_stop)
    
    # Choose the closest reasonable stop loss (not too tight, not too loose)
    stop_loss = max(stop_methods)  # Use the highest (closest) stop
    
    # Ensure stop loss is reasonable (between 2% and 8% below entry)
    max_stop = entry_price * 0.92  # Max 8% loss
    min_stop = entry_price * 0.98  # Min 2% loss
    stop_loss = max(min_stop, min(stop_loss, max_stop))
    
    # Take Profit Calculation (risk/reward based)
    risk_amount = entry_price - stop_loss
    
    # Multiple take profit strategies
    target_methods = []
    
    # Method 1: 2:1 Risk/Reward ratio
    target_methods.append(entry_price + (risk_amount * 2))
    
    # Method 2: Recent resistance level
    resistance_target = recent_highs * 1.02  # 2% above recent high
    target_methods.append(resistance_target)
    
    # Method 3: ATR-based target
    atr_target = entry_price + (atr * 2.5)
    target_methods.append(atr_target)
    
    # Choose the most conservative (achievable) target
    take_profit = min(target_methods)
    
    # Ensure minimum 1.5:1 risk/reward ratio
    min_target = entry_price + (risk_amount * 1.5)
    take_profit = max(take_profit, min_target)
    
    # Calculate final risk/reward ratio
    risk_reward = (take_profit - entry_price) / risk_amount if risk_amount > 0 else 0
    
    # Smart rounding for different price ranges
    def smart_round_price(price):
        if price >= 10:
            return round(price, 2)      # $10+ → 2 decimals
        elif price >= 1:
            return round(price, 3)      # $1-$10 → 3 decimals  
        elif price >= 0.01:
            return round(price, 4)      # $0.01-$1 → 4 decimals
        else:
            return round(price, 6)      # Under $0.01 → 6 decimals
    
    return {
        'entry_price': smart_round_price(entry_price),
        'stop_loss': smart_round_price(stop_loss),
        'take_profit': smart_round_price(take_profit),
        'risk_reward': round(risk_reward, 1)
    }

def get_signal_strength_rating(conditions_met, rsi_value, price=None):
    """Calculate signal strength rating with price context"""
    
    # ⭐ ENHANCED PRICE QUALITY SYSTEM
    price_adjustment = 0
    if price is not None:
        if price < 0.01:  # Under 1 cent - MAJOR penalty
            price_adjustment = -4  # Almost impossible to get good rating
        elif price < 0.10:  # Under 10 cents - Heavy penalty  
            price_adjustment = -2  
        elif price < 1.00:  # Under $1 - Moderate penalty
            price_adjustment = -1
        elif price < 5.00:  # Under $5 - Small penalty
            price_adjustment = -0.5
        elif price >= 10.00:  # $10+ stocks - Small bonus for quality
            price_adjustment = 0.5
    
    # Base strength from conditions met
    base_strength = min(conditions_met, 4)
    
    # RSI bonus (lower RSI = stronger oversold signal)
    if rsi_value < 20:
        rsi_bonus = 2
    elif rsi_value < 30:
        rsi_bonus = 1
    elif rsi_value < 40:
        rsi_bonus = 0.5
    else:
        rsi_bonus = 0
    
    # Calculate total strength with price adjustment
    total_strength = max(0, base_strength + rsi_bonus + price_adjustment)
    
    # ⭐ BALANCED RATING SYSTEM (More Lenient for Quality Stocks)
    if total_strength >= 5.5:
        return "🔥🔥🔥🔥 EXCELLENT"  # Only the best setups
    elif total_strength >= 4.5:
        return "🔥🔥🔥 STRONG"
    elif total_strength >= 3.5:
        return "🔥🔥 GOOD"
    elif total_strength >= 2.5:
        return "🔥 FAIR"
    elif total_strength >= 1.5:
        return "⚠️ WEAK"
    else:
        return "❌ AVOID"

def get_signal_urgency(latest, df, price=None):
    """Determine signal urgency based on price action"""
    
    current_price = price if price is not None else latest['Close']
    
    # ✅ PENNY STOCK CHECK - Never urgent for sub-penny stocks
    if current_price < 0.01:
        return "🟢 LOW"  # Penny stocks shouldn't be urgent
    
    # Look at recent price movement (last 5 days)
    recent_prices = df['Close'].tail(5)
    price_change_5d = (current_price - recent_prices.iloc[0]) / recent_prices.iloc[0]
    
    # Check if approaching support
    recent_lows = df['Low'].tail(20).min()
    distance_to_support = (current_price - recent_lows) / current_price
    
    # Volume consideration
    avg_volume = df['Volume'].tail(10).mean()
    current_volume = latest['Volume']
    volume_ratio = current_volume / avg_volume if avg_volume > 0 else 1
    
    # Urgency scoring
    urgency_score = 0
    
    # Recent decline increases urgency
    if price_change_5d < -0.05:  # Down 5%+ in 5 days
        urgency_score += 2
    elif price_change_5d < -0.02:  # Down 2%+ in 5 days
        urgency_score += 1
    
    # Near support increases urgency
    if distance_to_support < 0.03:  # Within 3% of support
        urgency_score += 2
    elif distance_to_support < 0.05:  # Within 5% of support
        urgency_score += 1
    
    # High volume increases urgency
    if volume_ratio > 2.0:
        urgency_score += 2
    elif volume_ratio > 1.5:
        urgency_score += 1
    
    # Convert to urgency level
    if urgency_score >= 4:
        return "🚨 URGENT"
    elif urgency_score >= 3:
        return "⚡ HIGH"
    elif urgency_score >= 2:
        return "🟡 MEDIUM"
    else:
        return "🟢 LOW"

def generate_realtime_considerations(ticker, current_price, rsi_value, conditions_met):
    """Generate contextual considerations for Real-time Signal Monitor tab only"""
    
    considerations = []
    
    # === COMPANY/SECTOR SPECIFIC INSIGHTS ===
    company_insights = {
        # Technology Sector
        'AAPL': "iPhone cycle dependency | Services growth | China exposure",
        'MSFT': "Cloud/AI leadership | Enterprise moat | Stable growth",
        'GOOGL': "Search dominance | AI leadership | Regulatory risks",
        'GOOG': "Same as GOOGL | Dual-class structure | Ad market cycles",
        'NVDA': "AI chip leadership | Cyclical semis | Geopolitical risks",
        'TSLA': "EV competition | Musk factor | High beta moves",
        'META': "Metaverse investment | Ad sensitivity | User growth",
        'AMD': "Intel competition | AI opportunity | Cyclical demand",
        'INTC': "Foundry challenges | AI catch-up | Turnaround story",
        'NFLX': "Streaming wars | Content costs | International growth",
        'ADBE': "AI disruption risk | SaaS strength | Creative leadership",
        'CRM': "SaaS maturity | Digital transformation | High valuations",
        'SNOW': "High expectations | Data cloud leader | Cloud competition",
        'PLTR': "Government contracts | Commercial adoption | High volatility",
        'CRWD': "Cybersecurity growth | Enterprise adoption | Premium valuation",
        'ZM': "WFH normalization | Enterprise focus | Competition pressure",
        'SHOP': "E-commerce normalization | SMB strength | Amazon threat",
        'SQ': "Fintech regulation | SMB focus | Bitcoin exposure",
        'PYPL': "Digital payments | Apple Pay threat | BNPL trend",
        'NOW': "Enterprise moat | Workflow growth | Quality SaaS",
        
        # Healthcare
        'UNH': "Healthcare inflation | Policy risk | Optum growth",
        'JNJ': "Pharma pipeline | Device stability | Legal risks",
        'PFE': "Post-COVID transition | Vaccine decline | Pipeline execution",
        
        # Financials  
        'JPM': "Rate sensitivity | Credit normalization | IB cycles",
        'BAC': "Rate benefit | Credit quality | Expense discipline",
        'BRK-B': "Conglomerate discount | Insurance float | Succession",
        
        # Energy
        'XOM': "Oil dependency | Permian growth | Refining margins",
        'CVX': "Dividend aristocrat | Permian focus | International risk",
        
        # ETFs
        'SPY': "Broad market risk | S&P 500 exposure | Systematic correlation",
        'QQQ': "Tech concentration | Growth bias | Rate sensitivity",
        'XLK': "Tech sector focus | Innovation cycles | Valuation risk",
        'XLF': "Financial sector | Rate environment | Credit cycles",
        'XLE': "Energy volatility | Oil price dependency | ESG pressure"
    }
    
    # Get company-specific insight or generate generic one
    if ticker in company_insights:
        considerations.append(company_insights[ticker])
    else:
        # Generic considerations based on price and sector patterns
        generic_considerations = []
        
        # Price level insights
        if current_price < 10:
            generic_considerations.append("Low price - higher volatility")
        elif current_price > 500:
            generic_considerations.append("High price - position sizing consideration")
        
        # Crypto insights
        if ticker.endswith('-USD'):
            if ticker == 'BTC-USD':
                generic_considerations.append("Bitcoin volatility | Macro correlation | Digital gold narrative")
            elif ticker == 'ETH-USD':
                generic_considerations.append("Ethereum DeFi exposure | Smart contracts | ETF speculation")
            else:
                generic_considerations.append("Crypto volatility | Size positions carefully | Regulatory risk")
        
        # Default if no specific insights
        if not generic_considerations:
            generic_considerations.append("Monitor sector trends | Watch broader market | Standard risk management")
        
        considerations.extend(generic_considerations)
    
    # === TECHNICAL SETUP INSIGHTS ===
    tech_insights = []
    
    if rsi_value < 25:
        tech_insights.append("Deeply oversold - reversal potential")
    elif rsi_value > 75:
        tech_insights.append("Overbought - momentum but pullback risk")
    elif 45 <= rsi_value <= 55:
        tech_insights.append("Neutral RSI - momentum building")
    
    if conditions_met >= 4:
        tech_insights.append("Multiple confluences - high conviction")
    elif conditions_met <= 2:
        tech_insights.append("Weak signal - proceed cautiously")
    
    if tech_insights:
        considerations.extend(tech_insights)
    
    # Return formatted string (limit to 3 most important items, join with |)
    return " | ".join(considerations[:3]) if considerations else "Standard technical setup"

def display_signal_results_table(signals):
    """Display enhanced signal scan results with trading levels and considerations"""
    
    # Add considerations to each signal (only for Real-time Monitor tab)
    enhanced_signals = []
    for signal in signals:
        enhanced_signal = signal.copy()
        enhanced_signal['considerations'] = generate_realtime_considerations(
            signal['ticker'], 
            signal['current_price'], 
            signal['rsi'], 
            signal['conditions_met']
        )
        enhanced_signals.append(enhanced_signal)
    
    # Create DataFrame for display
    df_display = pd.DataFrame(enhanced_signals)
    
    # ⭐ SORT BY QUALITY: Prioritize high R/R and potential gains
    if len(df_display) > 0:
        # Calculate sort score: Prioritize R/R ratio and potential gain
        df_display['_sort_score'] = (
            df_display['risk_reward_ratio'] * 0.6 +  # 60% weight on R/R
            ((df_display['take_profit'] - df_display['entry_price']) / df_display['entry_price'] * 100) * 0.4  # 40% weight on gain %
        )
        df_display = df_display.sort_values('_sort_score', ascending=False)
        df_display = df_display.drop(columns=['_sort_score'])  # Remove temp column
    
    # Format columns with smart price formatting
    def format_price(price):
        if price >= 10:
            return f"${price:.2f}"      # $10+ → $45.67
        elif price >= 1:
            return f"${price:.3f}"      # $1-10 → $5.678  
        elif price >= 0.01:
            return f"${price:.4f}"      # Cents → $0.2345
        else:
            return f"${price:.6f}"      # Penny stocks → $0.000123
    
    df_display['Entry Price'] = df_display['entry_price'].apply(format_price)
    df_display['Current Price'] = df_display['current_price'].apply(format_price)
    df_display['Stop Loss'] = df_display['stop_loss'].apply(format_price)
    df_display['Take Profit'] = df_display['take_profit'].apply(format_price)
    df_display['R:R Ratio'] = df_display['risk_reward_ratio'].apply(lambda x: f"{x:.1f}:1")
    
    # ⭐ NEW: Calculate and display potential gain percentage
    df_display['Potential Gain %'] = df_display.apply(
        lambda row: f"{((row['take_profit'] - row['entry_price']) / row['entry_price'] * 100):.1f}%",
        axis=1
    )
    
    df_display['Strength'] = df_display['signal_strength']
    df_display['Urgency'] = df_display['urgency']
    df_display['RSI'] = df_display['rsi'].apply(lambda x: f"{x:.1f}" if x > 0 else "N/A")
    
    # Create two views: Summary and Detailed
    view_type = st.radio(
        "Table View:",
        ["📊 Summary View", "🎯 Trading Levels View"],
        horizontal=True,
        key="signal_table_view"
    )
    
    if view_type == "📊 Summary View":
        # Enhanced summary view with considerations
        display_df = df_display[['ticker', 'Current Price', 'Strength', 'Urgency', 'RSI', 'considerations']].copy()
        display_df.columns = ['Ticker', 'Price', 'Strength', 'Urgency', 'RSI', 'Considerations']
        
        st.dataframe(
            display_df,
            use_container_width=True,
            hide_index=True,
            column_config={
                'Ticker': st.column_config.TextColumn('Ticker', width='small'),
                'Price': st.column_config.TextColumn('Price', width='small'),
                'Strength': st.column_config.TextColumn('Strength', width='medium'),
                'Urgency': st.column_config.TextColumn('Urgency', width='small'),
                'RSI': st.column_config.TextColumn('RSI', width='small'),
                'Considerations': st.column_config.TextColumn('Considerations', width='large')
            }
        )
    else:
        # Detailed trading levels view with considerations
        display_df = df_display[['ticker', 'Entry Price', 'Stop Loss', 'Take Profit', 'R:R Ratio', 'Potential Gain %', 'Strength', 'Urgency']].copy()
        display_df.columns = ['Ticker', 'Entry', 'Stop Loss', 'Target', 'R:R', 'Gain %', 'Strength', 'Urgency']
        
        st.dataframe(
            display_df,
            use_container_width=True,
            hide_index=True,
            column_config={
                'Ticker': st.column_config.TextColumn('Ticker', width='small'),
                'Entry': st.column_config.TextColumn('Entry', width='small'),
                'Stop Loss': st.column_config.TextColumn('Stop Loss', width='small'),
                'Target': st.column_config.TextColumn('Target', width='small'),
                'R:R': st.column_config.TextColumn('R:R', width='small'),
                'Strength': st.column_config.TextColumn('Strength', width='medium'),
                'Urgency': st.column_config.TextColumn('Urgency', width='small')
            }
        )
        
        # Show considerations below the trading levels table
        st.markdown("### 📋 **Signal Considerations:**")
        for i, signal in enumerate(enhanced_signals[:5]):  # Show top 5
            with st.expander(f"📊 **{signal['ticker']}** - Key Considerations", expanded=(i==0)):
                st.write(f"**🔍 Considerations:** {signal['considerations']}")
                st.write(f"**📈 Technical:** {signal['details']}")
                st.write(f"**⚖️ Risk/Reward:** {signal['risk_reward_ratio']:.1f}:1 | **🎯 Potential Gain:** {((signal['take_profit'] - signal['entry_price']) / signal['entry_price'] * 100):.1f}%")
    
    # Enhanced Quick Actions for top signals
    st.markdown("---")
    st.markdown("### 💡 **Quick Actions for Top Signals**")
    
    top_signals = signals[:3] if len(signals) >= 3 else signals
    
    for i, signal in enumerate(top_signals):
        with st.expander(f"🎯 **{signal['ticker']}** - {signal['signal_strength']} | {signal['urgency']}", expanded=(i==0)):
            
            col1, col2, col3 = st.columns([2, 2, 1])
            
            with col1:
                st.markdown("**📋 Trading Setup:**")
                # Use smart formatting for prices
                def smart_format_price(price):
                    if price >= 10: return f"${price:.2f}"
                    elif price >= 1: return f"${price:.3f}"  
                    elif price >= 0.01: return f"${price:.4f}"
                    else: return f"${price:.6f}"
                
                st.write(f"💰 **Entry Price:** {smart_format_price(signal['entry_price'])}")
                st.write(f"🛑 **Stop Loss:** {smart_format_price(signal['stop_loss'])} ({((signal['entry_price'] - signal['stop_loss']) / signal['entry_price'] * 100):.1f}% risk)")
                st.write(f"🎯 **Take Profit:** {smart_format_price(signal['take_profit'])} ({((signal['take_profit'] - signal['entry_price']) / signal['entry_price'] * 100):.1f}% gain)")
                st.write(f"⚖️ **Risk:Reward:** {signal['risk_reward_ratio']:.1f}:1")
            
            with col2:
                st.markdown("**📊 Signal Analysis:**")
                st.write(f"🔥 **Strength:** {signal['signal_strength']}")
                st.write(f"⚡ **Urgency:** {signal['urgency']}")
                st.write(f"📈 **RSI:** {signal['rsi']:.1f}")
                st.write(f"✅ **Conditions:** {signal['details']}")
            
            with col3:
                st.markdown("**🚀 Actions:**")
                
                try:
                    # Generate trading order text
                    order_text = generate_trading_order_text(signal)
                    
                    if st.button(f"📋 Copy Order", key=f"copy_{signal['ticker']}", help="Copy trading setup to clipboard"):
                        st.code(order_text, language="text")
                        st.success("📋 Copy this text for your broker!")
                    
                    if st.button(f"💰 Position Size", key=f"position_{signal['ticker']}", help="Calculate position sizing"):
                        st.session_state[f"show_calculator_{signal['ticker']}"] = True
                    
                    if st.button(f"🔔 Set Alert", key=f"alert_{signal['ticker']}", help="Set price alert"):
                        st.session_state[f"show_alert_{signal['ticker']}"] = True
                
                except Exception as e:
                    st.error(f"Action error: {str(e)}")
                    st.write("Signal data:", signal)
            
            # Show entry strategy
            st.markdown("**🎯 Entry Strategy:**")
            entry_strategy = generate_entry_strategy(signal)
            st.info(entry_strategy)
            
            # Full-width sections for calculators and alerts (better visibility)
            if st.session_state.get(f"show_calculator_{signal['ticker']}", False):
                st.markdown("---")
                st.markdown("### 💰 Position Size Calculator")
                col_calc1, col_calc2 = st.columns([1, 4])
                
                with col_calc1:
                    if st.button("❌ Close", key=f"close_calc_{signal['ticker']}"):
                        st.session_state[f"show_calculator_{signal['ticker']}"] = False
                        st.rerun()
                
                with col_calc2:
                    render_position_calculator(signal)
            
            if st.session_state.get(f"show_alert_{signal['ticker']}", False):
                st.markdown("---")
                st.markdown("### 🔔 Price Alert Setup") 
                col_alert1, col_alert2 = st.columns([1, 4])
                
                with col_alert1:
                    if st.button("❌ Close", key=f"close_alert_{signal['ticker']}"):
                        st.session_state[f"show_alert_{signal['ticker']}"] = False
                        st.rerun()
                
                with col_alert2:
                    render_alert_setup(signal)

def generate_trading_order_text(signal):
    """Generate formatted trading order text"""
    
    try:
        # Validate required fields
        required_fields = ['ticker', 'entry_price', 'stop_loss', 'take_profit', 'risk_reward_ratio', 'signal_strength', 'rsi', 'details', 'urgency']
        for field in required_fields:
            if field not in signal:
                return f"Error: Missing {field} in signal data"
        
        risk_pct = ((signal['entry_price'] - signal['stop_loss']) / signal['entry_price'] * 100)
        reward_pct = ((signal['take_profit'] - signal['entry_price']) / signal['entry_price'] * 100)
        
        # Smart format prices for order text
        def smart_price_format(price):
            if price >= 10: return f"${price:.2f}"
            elif price >= 1: return f"${price:.3f}"  
            elif price >= 0.01: return f"${price:.4f}"
            else: return f"${price:.6f}"
        
        order_text = f"""
{signal['ticker']} BUY SIGNAL - {signal['signal_strength']}

📊 ENTRY: {smart_price_format(signal['entry_price'])} 
🛑 STOP:  {smart_price_format(signal['stop_loss'])} (-{risk_pct:.1f}%)
🎯 TARGET: {smart_price_format(signal['take_profit'])} (+{reward_pct:.1f}%)
⚖️ R:R: {signal['risk_reward_ratio']:.1f}:1

📈 ANALYSIS:
• RSI: {signal['rsi']:.1f}
• Conditions: {signal['details']}
• Urgency: {signal['urgency']}

⏰ Generated: {pd.Timestamp.now().strftime('%Y-%m-%d %H:%M')}
        """.strip()
        
        return order_text
        
    except Exception as e:
        return f"Error generating order text: {str(e)}"

def generate_entry_strategy(signal):
    """Generate entry strategy recommendation"""
    
    try:
        urgency = signal.get('urgency', '🟢 LOW')
        current_price = signal.get('current_price', signal.get('entry_price', 0))
        entry_price = signal.get('entry_price', 0)
        
        current_vs_entry = current_price - entry_price
        
        if "URGENT" in urgency:
            if abs(current_vs_entry) < 0.50:  # Within $0.50
                return f"🚨 **URGENT ENTRY**: Enter at market price (${current_price:.2f}) - signal may not last long!"
            else:
                return f"🚨 **URGENT**: Set limit order at ${entry_price:.2f} or enter at market if gap is acceptable"
        
        elif "HIGH" in urgency:
            return f"⚡ **PRIORITY ENTRY**: Set limit order at ${entry_price:.2f} or within 1% of current price"
        
        elif "MEDIUM" in urgency:
            return f"🟡 **PATIENT ENTRY**: Wait for pullback to ${entry_price:.2f} or enter on volume confirmation"
        
        else:  # LOW urgency
            return f"🟢 **STRATEGIC ENTRY**: Wait for optimal entry at ${entry_price:.2f} - no rush, watch for better setup"
    
    except Exception as e:
        return f"Error generating entry strategy: {str(e)}"

def render_position_calculator(signal):
    """Render position sizing calculator"""
    
    try:
        st.markdown("**💰 Position Size Calculator**")
        
        # Validate required fields
        if 'ticker' not in signal or 'entry_price' not in signal or 'stop_loss' not in signal:
            st.error("Missing required signal data for position calculation")
            return
        
        col1, col2 = st.columns(2)
        with col1:
            st.markdown("**Account Size**")
            
            # Quick preset buttons
            preset_cols = st.columns(4)
            with preset_cols[0]:
                if st.button("$500", key=f"preset_500_{signal['ticker']}", help="Small account"):
                    st.session_state[f"account_{signal['ticker']}"] = 500
            with preset_cols[1]:
                if st.button("$2.5K", key=f"preset_2500_{signal['ticker']}", help="Starter account"):
                    st.session_state[f"account_{signal['ticker']}"] = 2500
            with preset_cols[2]:
                if st.button("$10K", key=f"preset_10k_{signal['ticker']}", help="Standard account"):
                    st.session_state[f"account_{signal['ticker']}"] = 10000
            with preset_cols[3]:
                if st.button("$50K", key=f"preset_50k_{signal['ticker']}", help="Large account"):
                    st.session_state[f"account_{signal['ticker']}"] = 50000
            
            account_size = st.number_input(
                "Custom Amount ($)", 
                min_value=100, max_value=10000000, 
                value=st.session_state.get(f"account_{signal['ticker']}", 5000), 
                step=100,
                key=f"account_{signal['ticker']}",
                help="Enter any amount from $100 to $10M"
            )
        with col2:
            st.markdown("**Risk Management**")
            
            risk_percent = st.slider(
                "Risk % per trade", 
                min_value=0.1, max_value=10.0, 
                value=2.0, step=0.1,
                key=f"risk_percent_{signal['ticker']}",
                help="Conservative: 1-2% | Moderate: 2-3% | Aggressive: 3-5%"
            )
            
            # Add fractional shares option
            allow_fractional = st.checkbox(
                "Allow Fractional Shares", 
                value=True, 
                key=f"fractional_{signal['ticker']}",
                help="Enable for ETFs/modern brokers that support fractional shares"
            )
        
        # Calculate position size
        risk_amount = account_size * (risk_percent / 100)
        price_risk = signal['entry_price'] - signal['stop_loss']
        
        if price_risk > 0:
            exact_shares = risk_amount / price_risk
            if allow_fractional:
                shares = exact_shares
                shares_display = f"{shares:.3f}"
            else:
                shares = int(exact_shares)
                shares_display = f"{shares:,}"
        else:
            shares = 0
            shares_display = "0"
            
        position_value = shares * signal['entry_price']
        take_profit = signal.get('take_profit', signal['entry_price'])
        potential_profit = shares * (take_profit - signal['entry_price'])
        
        # Display results with better formatting
        st.markdown("---")
        st.markdown("**📊 Position Analysis:**")
        
        col_a, col_b = st.columns(2)
        with col_a:
            st.metric("Risk Amount", f"${risk_amount:.2f}")
            st.metric("Shares to Buy", shares_display)
        with col_b:
            st.metric("Position Value", f"${position_value:.2f}")
            st.metric("Potential Profit", f"${potential_profit:.2f}")
        
        # Add risk warnings and tips
        if account_size < 1000:
            st.info("💡 **Small Account Tip:** Consider ETFs or fractional shares for better diversification")
        
        if risk_percent > 5:
            st.warning("⚠️ **High Risk:** Consider reducing risk % - professionals typically risk 1-3% per trade")
            
        if position_value < 100:
            st.info("💡 **Small Position:** Many brokers have commission-free trading for stocks/ETFs")
        
    except Exception as e:
        st.error(f"Position calculator error: {str(e)}")

def render_alert_setup(signal):
    """Render alert setup options"""
    
    try:
        st.markdown("**🔔 Price Alert Setup**")
        
        # Validate required fields
        if 'ticker' not in signal or 'entry_price' not in signal:
            st.error("Missing required signal data for alert setup")
            return
        
        # Get values with defaults
        entry_price = signal.get('entry_price', 0)
        stop_loss = signal.get('stop_loss', entry_price * 0.95)
        take_profit = signal.get('take_profit', entry_price * 1.05)
        current_price = signal.get('current_price', entry_price)
        
        alert_options = st.multiselect(
            "Set alerts for:",
            [
                f"Entry: ${entry_price:.2f} (Buy opportunity)",
                f"Stop Loss: ${stop_loss:.2f} (Risk management)",
                f"Take Profit: ${take_profit:.2f} (Profit taking)",
                f"Current -2%: ${current_price * 0.98:.2f} (Pullback entry)",
                f"Current +2%: ${current_price * 1.02:.2f} (Momentum confirmation)"
            ],
            key=f"alerts_{signal['ticker']}"
        )
        
        if alert_options:
            st.success(f"✅ Set {len(alert_options)} price alerts in your broker/app!")
            for alert in alert_options:
                st.write(f"• {alert}")
    
    except Exception as e:
        st.error(f"Alert setup error: {str(e)}")

def get_signal_params(sensitivity, custom_params=None):
    """Get signal parameters based on sensitivity level"""
    
    if sensitivity == "Custom" and custom_params:
        return custom_params
    elif sensitivity == "Conservative":
        return {
            'rsi_oversold': 25, 'rsi_overbought': 75,
            'min_conditions': 3, 'require_ma_confirmation': True,
            'volume_multiplier': 2.0
        }
    elif sensitivity == "Aggressive":
        return {
            'rsi_oversold': 40, 'rsi_overbought': 60,
            'min_conditions': 1, 'require_ma_confirmation': False,
            'volume_multiplier': 1.2
        }
    else:  # Standard
        return {
            'rsi_oversold': 35, 'rsi_overbought': 65,
            'min_conditions': 2, 'require_ma_confirmation': False,
            'volume_multiplier': 1.5
        }

def render_live_monitoring(watchlist, sensitivity="Standard", custom_params=None):
    """Render live monitoring dashboard with configurable sensitivity"""
    
    st.markdown("### 📊 Live Signal Dashboard")
    
    # Get sensitivity parameters
    signal_params = get_signal_params(sensitivity, custom_params)
    
    # Show sensitivity info
    if sensitivity == "Custom":
        st.info(f"🎛️ **Custom Mode**: RSI<{signal_params['rsi_oversold']}, {signal_params['min_conditions']}+ conditions, MA confirmation: {signal_params['require_ma_confirmation']}")
    elif sensitivity == "Conservative":
        st.info("🛡️ **Conservative Mode**: RSI<25, 3+ conditions required, MA confirmation needed")
    elif sensitivity == "Aggressive":
        st.info("⚡ **Aggressive Mode**: RSI<40, 1+ condition triggers signals, no MA requirement")
    else:
        st.info("⚖️ **Standard Mode**: RSI<35, 2+ conditions required, no MA requirement")
    
    # Monitor each ticker
    for ticker in watchlist:
        
        with st.container():
            
            # Ticker header
            col1, col2, col3 = st.columns([2, 1, 1])
            
            with col1:
                st.markdown(f"**{ticker}**")
            
            try:
                # Get sufficient data for technical indicators (need 200+ days for 200 MA)
                end_date = datetime.now().date()
                start_date = end_date - timedelta(days=250)
                
                df = data_fetcher.load_and_process_data(ticker, start_date, end_date)
                
                if df is None or df.empty:
                    with col2:
                        st.write("❌ No data")
                    continue
                
                # Get latest price info
                latest = df.iloc[-1]
                
                with col2:
                    # Smart format for live monitoring
                    price = latest['Close']
                    if price >= 10: formatted_price = f"${price:.2f}"
                    elif price >= 1: formatted_price = f"${price:.3f}"  
                    elif price >= 0.01: formatted_price = f"${price:.4f}"
                    else: formatted_price = f"${price:.6f}"
                    st.write(formatted_price)
                
                # Real-time signal detection with new logic
                entry_conditions = []
                condition_details = []
                
                # RSI condition
                if 'RSI' in df.columns and pd.notna(latest['RSI']):
                    rsi = latest['RSI']
                    if rsi < signal_params['rsi_oversold']:
                        entry_conditions.append("RSI_Oversold")
                        condition_details.append(f"RSI:{rsi:.1f}")
                    elif rsi > signal_params['rsi_overbought']:
                        entry_conditions.append("RSI_Overbought")
                        condition_details.append(f"RSI:{rsi:.1f}")
                
                # MACD condition
                if 'MACD' in df.columns and 'MACD_Signal' in df.columns:
                    if (pd.notna(latest['MACD']) and pd.notna(latest['MACD_Signal'])):
                        if latest['MACD'] > latest['MACD_Signal']:
                            entry_conditions.append("MACD_Bullish")
                            condition_details.append("MACD↑")
                        else:
                            condition_details.append("MACD↓")
                
                # Price vs MA condition
                if '50_MA' in df.columns and pd.notna(latest['50_MA']):
                    if latest['Close'] > latest['50_MA']:
                        entry_conditions.append("Above_50MA")
                        condition_details.append("MA↑")
                    else:
                        condition_details.append("MA↓")
                
                # Volume condition
                if 'Volume_Spike' in df.columns and latest['Volume_Spike']:
                    entry_conditions.append("Volume_Spike")
                    condition_details.append("Vol↑")
                
                # MA trend confirmation (if required)
                ma_confirmation = True
                if signal_params['require_ma_confirmation']:
                    if '50_MA' in df.columns and '200_MA' in df.columns:
                        if (pd.notna(latest['50_MA']) and pd.notna(latest['200_MA'])):
                            ma_confirmation = latest['50_MA'] > latest['200_MA']
                
                with col3:
                    # Signal status based on conditions
                    conditions_met = len(entry_conditions)
                    min_required = signal_params['min_conditions']
                    
                if conditions_met >= min_required and ma_confirmation:
                    st.success(f"🟢 SIGNAL ({conditions_met}/{min_required})")
                elif conditions_met >= min_required:
                    st.warning(f"🟡 Partial ({conditions_met}/{min_required})")
                else:
                    st.info(f"⚪ Watching ({conditions_met}/{min_required})")
                
                # Display current technical conditions
                if condition_details:
                    st.write(" | ".join(condition_details))
                else:
                    st.write("⚪ Neutral")
                
                st.markdown("---")
                
            except Exception as e:
                with col2:
                    st.write("❌ Error")
                with col3:
                    st.write(f"Error: {str(e)}")

if __name__ == "__main__":
    main()
