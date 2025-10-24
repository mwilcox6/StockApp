"""
Stock Search Page
Search stocks/crypto + charts with technical analysis
"""

import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
import sys
import os

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Import utilities and components
from utils.constants import get_all_tickers, DEFAULT_TICKERS, get_default_dates
from utils.data_fetcher import DataFetcher, get_ticker_info, get_logo_url
from utils.formatting import DataFormatter, StyleFormatter, NotificationFormatter
from components.sidebar import FilterSidebar, get_sidebar_state, render_main_sidebar
from components.charts import StockCharts, create_stock_chart
# News imports removed

# Initialize components
data_fetcher = DataFetcher()
stock_charts = StockCharts()
data_formatter = DataFormatter()
style_formatter = StyleFormatter()

def main():
    """Main function for Stock Search page"""
    
    # Page configuration
    st.set_page_config(
        page_title="Stock Search - Dollas & Divas",
        page_icon="🔍",
        layout="wide"
    )
    
    # Render sidebar (for date filters, Alpha Vantage, etc.)
    try:
        active_tab, sidebar_filters = render_main_sidebar()
    except:
        # Fallback if sidebar has issues
        pass
    
    # Page title and description
    st.title("🔍 Stock & Crypto Search")
    st.markdown("""
    Search for stocks and cryptocurrencies to view detailed analysis including:
    - **Real-time prices** and key metrics
    - **Technical indicators** (RSI, MACD, Moving Averages)
    - **Interactive charts** with multiple indicators
    - **Company fundamentals** and analyst ratings
    """)
    
    # Get sidebar state for filters
    sidebar_state = get_sidebar_state()
    
    # Render search interface
    search_results = render_search_interface()
    
    if search_results and search_results.get('selected_ticker'):
        # Display ticker analysis
        render_ticker_analysis(
            search_results['selected_ticker'],
            sidebar_state.get('start_date'),
            sidebar_state.get('end_date')
        )

def render_search_interface():
    """Render the proper searchable ticker interface"""
    
    st.subheader("🎯 Select Stock or Crypto")
    
    # Get all available tickers
    all_tickers = get_all_tickers()
    
    # Search input with proper filtering
    search_input = st.text_input(
        "Search by Ticker or Company Name",
        placeholder="Type ticker (AAPL) or company name (Apple, Bitcoin, etc.)",
        help="Search is case insensitive. Matches ticker symbols and company names."
    ).strip()
    
    # Filter tickers based on search input
    if search_input:
        search_lower = search_input.lower().strip()
        
        # Enhanced filtering with comprehensive case insensitive partial matching
        matches = []
        for ticker, name in all_tickers.items():
            ticker_lower = ticker.lower()
            name_lower = name.lower()
            
            # Score the match relevance
            score = 0
            
            # EXACT MATCHES (highest priority)
            if ticker_lower == search_lower:
                score = 1000  # Exact ticker match
            elif name_lower == search_lower:
                score = 950   # Exact company name match
            
            # STARTS WITH MATCHES (high priority)
            elif ticker_lower.startswith(search_lower):
                score = 900   # Ticker starts with search
            elif name_lower.startswith(search_lower):
                score = 850   # Company name starts with search
            
            # WORD-LEVEL MATCHES (medium-high priority)  
            elif any(word.startswith(search_lower) for word in name_lower.split()):
                score = 800   # Any word in company name starts with search
            elif any(word == search_lower for word in name_lower.split()):
                score = 750   # Exact word match in company name
                
            # CONTAINS MATCHES (medium priority)
            elif search_lower in ticker_lower:
                score = 700   # Ticker contains search
            elif search_lower in name_lower:
                score = 650   # Company name contains search
                
            # PARTIAL WORD MATCHES (lower priority)
            elif any(search_lower in word for word in name_lower.split()):
                score = 600   # Search found within any word in company name
            elif any(search_lower in word for word in ticker_lower.split('-')):
                score = 550   # Search found within ticker parts (for crypto like BTC-USD)
            
            # Add match if any score was assigned
            if score > 0:
                matches.append((score, ticker, name))
        
        # Sort by relevance score (highest first)
        matches.sort(key=lambda x: x[0], reverse=True)
        
        if matches:
            # Show top 15 matches
            top_matches = matches[:15]
            filtered_options = [""] + [f"{ticker} - {name}" for _, ticker, name in top_matches]
            
            st.info(f"🔍 Found {len(matches)} matches, showing top {min(15, len(matches))}")
            
            # Debug info for testing (remove later)
            if len(matches) > 0:
                st.caption(f"Top match: {matches[0][1]} (score: {matches[0][0]})")
        else:
            filtered_options = [""]
            st.warning("❌ No matches found. Try a different search term.")
    
    else:
        # Show popular tickers when not searching
        popular_tickers = DEFAULT_TICKERS[:10] if hasattr(st.session_state, 'search_ticker') and not st.session_state.search_ticker else DEFAULT_TICKERS[:10]
        filtered_options = [""] + [f"{ticker} - {all_tickers[ticker]}" for ticker in popular_tickers if ticker in all_tickers]
        st.info("💡 Start typing to search, or choose from popular tickers below:")
    
    # Get current selection index
    selected_idx = 0
    if hasattr(st.session_state, 'search_ticker') and st.session_state.search_ticker:
        target_ticker = st.session_state.search_ticker
        for i, option in enumerate(filtered_options):
            if option.startswith(f"{target_ticker} - "):
                selected_idx = i
                break
    
    # Filtered selectbox
    selected_option = st.selectbox(
        "Select from Results" if search_input else "Select Ticker",
        filtered_options,
        index=selected_idx,
        format_func=lambda x: x if x else "Choose from results above..." if search_input else "Choose a ticker..."
    )
    
    # Process selection
    selected_ticker = ""
    ticker_name = "Unknown"
    
    if selected_option and selected_option.strip():
        # Extract ticker (everything before " - ")
        selected_ticker = selected_option.split(" - ")[0].strip()
        ticker_name = all_tickers.get(selected_ticker, "Unknown")
        
        # Update session state
        st.session_state.search_ticker = selected_ticker
        
        # Show selection confirmation
        st.success(f"✅ Selected: **{selected_ticker}** - {ticker_name}")
        
        return {
            'selected_ticker': selected_ticker,
            'ticker_name': ticker_name,
            'search_input': search_input,
            'filtered_count': len(matches) if search_input and 'matches' in locals() else len(all_tickers)
        }
    
    # Return default when no ticker is selected
    filtered_count = len(matches) if search_input and 'matches' in locals() else len(all_tickers)
    return {
        'selected_ticker': "",
        'ticker_name': "Unknown",
        'search_input': search_input,
        'filtered_count': filtered_count
    }

def render_ticker_analysis(ticker, start_date, end_date):
    """Render complete analysis for selected ticker"""
    
    if not ticker:
        st.info("👆 Please select a ticker above to begin analysis")
        return
    
    # Get ticker info and name
    all_tickers = get_all_tickers()
    ticker_name = all_tickers.get(ticker, 'Unknown')
    
    # Display ticker header
    st.markdown("---")
    
    # Header with logo
    col1, col2 = st.columns([3, 1])
    
    with col1:
        st.header(f"📊 {ticker} - {ticker_name}")
    
    with col2:
        # Try to display company logo
        logo_url = get_logo_url(ticker)
        if logo_url:
            try:
                st.image(logo_url, width=80)
            except:
                pass  # Logo failed to load
    
    # Load data
    with st.spinner(f"Loading data for {ticker}..."):
        try:
            # Get dates from sidebar state or use defaults
            if not start_date or not end_date:
                start_date, end_date = get_default_dates()
            
            # Load stock data
            df = data_fetcher.load_and_process_data(ticker, start_date, end_date)
            
            if df is None or df.empty:
                st.error(f"No data available for {ticker} in the selected date range.")
                return
            
            # Get ticker info
            ticker_info = get_ticker_info(ticker)
            
            # Render analysis sections
            render_key_metrics(df, ticker_info, ticker)
            render_fundamentals_section(ticker_info)
            render_charts_section(df, ticker)
            render_technical_analysis(df, ticker)
            
        except Exception as e:
            st.error(f"Error loading data for {ticker}: {str(e)}")
            st.info("Try selecting a different ticker or adjusting the date range.")

def render_key_metrics(df, ticker_info, ticker):
    """Render key metrics section"""
    
    st.subheader("📈 Key Metrics")
    
    # Get latest data
    latest = df.iloc[-1]
    
    # Create metrics columns
    col1, col2, col3, col4, col5 = st.columns(5)
    
    with col1:
        # Current/Previous close
        current_price = ticker_info.get("currentPrice", latest['Close'])
        if isinstance(current_price, (int, float)):
            formatted_price = data_formatter.format_price(current_price)
        else:
            formatted_price = data_formatter.format_price(latest['Close'])
        
        st.metric("Current Price", formatted_price)
    
    with col2:
        # Daily change
        if len(df) > 1:
            prev_close = df['Close'].iloc[-2]
            daily_change = ((latest['Close'] - prev_close) / prev_close) * 100
            
            # Format the change with proper sign and color
            if daily_change > 0:
                change_formatted = f"+{daily_change:.2f}%"
                delta_color = "normal"  # Streamlit will color positive green
            elif daily_change < 0:
                change_formatted = f"{daily_change:.2f}%"
                delta_color = "inverse"  # Streamlit will color negative red
            else:
                change_formatted = "0.00%"
                delta_color = "off"
            
            st.metric("Daily Change", change_formatted, delta=None)
        else:
            st.metric("Daily Change", "N/A")
    
    with col3:
        # RSI
        if 'RSI' in df.columns and pd.notna(latest['RSI']):
            rsi_value = f"{latest['RSI']:.1f}"
            rsi_status = "Overbought" if latest['RSI'] > 70 else "Oversold" if latest['RSI'] < 30 else "Neutral"
        else:
            rsi_value = "N/A"
            rsi_status = ""
        
        st.metric("RSI", rsi_value, rsi_status)
    
    with col4:
        # Volume
        if 'Volume' in df.columns and pd.notna(latest['Volume']):
            volume_formatted = data_formatter.format_volume(latest['Volume'])
        else:
            volume_formatted = "N/A"
        
        st.metric("Volume", volume_formatted)
    
    with col5:
        # Market Cap
        market_cap = ticker_info.get('marketCap')
        if market_cap:
            market_cap_formatted = data_formatter.format_market_cap(market_cap)
        else:
            market_cap_formatted = "N/A"
        
        st.metric("Market Cap", market_cap_formatted)

def render_fundamentals_section(ticker_info):
    """Render company fundamentals section"""
    
    with st.expander("🏢 Company Fundamentals", expanded=False):
        
        if not ticker_info:
            st.warning("Company fundamental data not available.")
            return
        
        # Create fundamentals grid
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("**Valuation Metrics**")
            
            pe_ratio = ticker_info.get('trailingPE', 'N/A')
            pb_ratio = ticker_info.get('priceToBook', 'N/A')
            ps_ratio = ticker_info.get('priceToSalesTrailing12Months', 'N/A')
            
            st.write(f"**P/E Ratio:** {pe_ratio}")
            st.write(f"**P/B Ratio:** {pb_ratio}")
            st.write(f"**P/S Ratio:** {ps_ratio}")
            
            st.markdown("**Dividend Info**")
            div_yield = ticker_info.get('dividendYield')
            if div_yield:
                div_yield_pct = data_formatter.format_percentage(div_yield * 100)
                st.write(f"**Dividend Yield:** {div_yield_pct}")
            else:
                st.write("**Dividend Yield:** N/A")
        
        with col2:
            st.markdown("**Company Info**")
            
            sector = ticker_info.get('sector', 'N/A')
            industry = ticker_info.get('industry', 'N/A')
            employees = ticker_info.get('fullTimeEmployees', 'N/A')
            
            st.write(f"**Sector:** {sector}")
            st.write(f"**Industry:** {industry}")
            st.write(f"**Employees:** {employees:,}" if isinstance(employees, int) else f"**Employees:** {employees}")
            
            # Analyst recommendation
            rec_key = ticker_info.get('recommendationKey', 'N/A')
            if rec_key and rec_key != 'N/A':
                rec_badge = style_formatter.get_analyst_rating_badge(rec_key)
                st.markdown(f"**Analyst Rating:** {rec_badge}", unsafe_allow_html=True)
            else:
                st.write("**Analyst Rating:** N/A")

def render_charts_section(df, ticker):
    """Render interactive charts section"""
    
    st.subheader("📊 Interactive Charts")
    
    # Chart type selector
    chart_type = st.selectbox(
        "Select Chart Type",
        ["Price + Moving Averages", "RSI", "MACD", "Volume Analysis", "Bollinger Bands", "Candlestick"],
        index=0,
        help="Choose different chart types to analyze various aspects of the stock"
    )
    
    # Chart settings
    col1, col2 = st.columns([3, 1])
    
    with col2:
        show_volume = st.checkbox("Show Volume", value=True)
        chart_height = st.slider("Chart Height", 300, 800, 400, 50)
    
    with col1:
        # Render selected chart
        try:
            if chart_type == "Price + Moving Averages":
                fig = stock_charts.plot_price_with_ma(df, ticker, show_volume)
            elif chart_type == "RSI":
                fig = stock_charts.plot_rsi(df, ticker)
            elif chart_type == "MACD":
                fig = stock_charts.plot_macd(df, ticker)
            elif chart_type == "Volume Analysis":
                fig = stock_charts.plot_volume_analysis(df, ticker)
            elif chart_type == "Bollinger Bands":
                fig = stock_charts.plot_bollinger_bands(df, ticker)
            elif chart_type == "Candlestick":
                fig = stock_charts.plot_candlestick(df, ticker, show_volume)
            
            # Update chart height
            fig.update_layout(height=chart_height)
            
            # Display chart
            st.plotly_chart(fig, use_container_width=True)
            
        except Exception as e:
            st.error(f"Error creating chart: {str(e)}")

def render_technical_analysis(df, ticker):
    """Render technical analysis summary"""
    
    with st.expander("⚙️ Technical Analysis Summary", expanded=False):
        
        if df is None or df.empty:
            st.warning("No data available for technical analysis.")
            return
        
        latest = df.iloc[-1]
        
        # Technical signals
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("**Trend Indicators**")
            
            # Moving Average signals with flexible logic
            if '50_MA' in df.columns and '200_MA' in df.columns:
                ma50 = latest['50_MA']
                ma200 = latest['200_MA']
                
                # Check what data we have available
                if pd.notna(ma50) and pd.notna(ma200):
                    # Both MAs available - full signal
                    if ma50 > ma200:
                        ma_signal = "🟢 Bullish (50 MA > 200 MA)"
                    else:
                        ma_signal = "🔴 Bearish (50 MA < 200 MA)"
                elif pd.notna(ma50) and pd.isna(ma200):
                    # Only 50-day MA available
                    ma_signal = f"⚡ 50-day MA: ${ma50:.2f} (Need ~300 days for 200-day MA)"
                elif pd.isna(ma50) and pd.notna(ma200):
                    # Only 200-day MA available (unlikely)
                    ma_signal = f"📈 200-day MA: ${ma200:.2f} (Need ~75 days for 50-day MA)"
                else:
                    # Neither available
                    ma_signal = "⚪ Insufficient data (need ~75+ days)"
            else:
                ma_signal = "⚪ No MA data"
            
            st.write(f"**Moving Averages:** {ma_signal}")
            
            # MACD signal
            if 'MACD' in df.columns and 'MACD_Signal' in df.columns:
                macd = latest['MACD']
                macd_signal = latest['MACD_Signal']
                
                if pd.notna(macd) and pd.notna(macd_signal):
                    if macd > macd_signal:
                        macd_status = "🟢 Bullish Crossover"
                    else:
                        macd_status = "🔴 Bearish Crossover"
                else:
                    macd_status = "⚪ Insufficient data"
            else:
                macd_status = "⚪ No MACD data"
            
            st.write(f"**MACD:** {macd_status}")
        
        with col2:
            st.markdown("**Momentum Indicators**")
            
            # RSI analysis
            if 'RSI' in df.columns and pd.notna(latest['RSI']):
                rsi = latest['RSI']
                if rsi > 70:
                    rsi_status = f"🔴 Overbought ({rsi:.1f})"
                elif rsi < 30:
                    rsi_status = f"🟢 Oversold ({rsi:.1f})"
                else:
                    rsi_status = f"⚪ Neutral ({rsi:.1f})"
            else:
                rsi_status = "⚪ No RSI data"
            
            st.write(f"**RSI:** {rsi_status}")
            
            # Volume analysis
            if 'Volume_Spike' in df.columns:
                volume_spike = latest['Volume_Spike']
                if volume_spike:
                    volume_status = "🟡 High Volume Activity"
                else:
                    volume_status = "⚪ Normal Volume"
            else:
                volume_status = "⚪ No volume data"
            
            st.write(f"**Volume:** {volume_status}")

# News section removed per user request

if __name__ == "__main__":
    main()


