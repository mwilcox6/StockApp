"""
News Search Page
Search and analyze latest financial news with sentiment analysis
"""

import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
from typing import List, Dict
import sys
import os

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Import utilities and components
from utils.constants import get_all_tickers, DEFAULT_TICKERS
from utils.news_api import (
    NewsAPI, NewsProcessor, NewsSearchAPI, 
    get_news_summary, search_market_news, get_trending_news
)
from utils.formatting import NewsFormatter, DataFormatter
from components.news_display import (
    NewsCardDisplay, SentimentDisplay, NewsFilters,
    NewsSearchInterface, create_news_dashboard,
    filter_and_display_news
)
from components.sidebar import FilterSidebar, render_main_sidebar

def main():
    """Main function for News Search page"""
    
    # Page configuration
    st.set_page_config(
        page_title="News Search - Dollas & Divas", 
        page_icon="📰",
        layout="wide"
    )
    
    # Render sidebar (for date filters, Alpha Vantage, etc.)
    try:
        active_tab, sidebar_filters = render_main_sidebar()
    except:
        # Fallback if sidebar has issues
        pass
    
    # Page title and description
    st.title("📰 Financial News & Sentiment Analysis")
    st.markdown("""
    Stay informed with the latest financial news and market sentiment analysis:
    - **Real-time news** from multiple financial sources
    - **Sentiment analysis** with AI-powered insights
    - **Ticker-specific news** for targeted research
    - **Market-wide trends** and breaking stories
    - **Interactive filters** for personalized news feeds
    """)
    
    # Render main interface
    render_news_interface()

def render_news_interface():
    """Render the main news interface with tabs"""
    
    # Create tabs for different news views (removed Search News tab)
    tab1, tab2, tab3 = st.tabs([
        "📈 Ticker News", 
        "🔥 Trending Stories",
        "📊 Market Overview"
    ])
    
    with tab1:
        render_ticker_news_tab()
    
    with tab2:
        render_trending_news_tab()
    
    with tab3:
        render_market_overview_tab()

def render_ticker_news_tab():
    """Render ticker-specific news analysis"""
    
    st.subheader("📈 Ticker-Specific News Analysis")
    
    # Ticker selection
    all_tickers = get_all_tickers()
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        # Ticker search
        search_input = st.text_input(
            "Search Ticker",
            placeholder="Enter ticker symbol (e.g., AAPL, TSLA, BTC-USD)",
            help="Search for news related to a specific stock or cryptocurrency"
        ).upper().strip()
        
        # Ticker selection
        if search_input:
            # Filter tickers by search
            matching_tickers = [
                ticker for ticker in all_tickers.keys() 
                if search_input in ticker.upper()
            ]
            
            if matching_tickers:
                selected_ticker = st.selectbox(
                    "Select Ticker",
                    matching_tickers,
                    format_func=lambda x: f"{x} - {all_tickers.get(x, 'Unknown')}"
                )
            else:
                selected_ticker = search_input if search_input else None
                if search_input:
                    st.warning(f"Ticker '{search_input}' not found in database, but will search for news anyway.")
        else:
            # Default selection
            selected_ticker = st.selectbox(
                "Select from Popular Tickers",
                [""] + DEFAULT_TICKERS,
                format_func=lambda x: f"{x} - {all_tickers.get(x, 'Choose a ticker...')}" if x else "Choose a ticker..."
            )
    
    with col2:
        # Additional search options
        st.markdown("**Search Options:**")
        
        # Time range selection
        time_filter = st.selectbox(
            "Time Range",
            ["Last 24 Hours", "Last 3 Days", "Last Week", "Last Month"],
            index=1,
            help="Filter news by publication date"
        )
        
        # Article limit
        article_limit = st.slider(
            "Max Articles",
            min_value=5,
            max_value=25,
            value=10,
            help="Maximum number of articles to display"
        )
    
    # Check session state for selection
    if hasattr(st.session_state, 'news_ticker'):
        selected_ticker = st.session_state.news_ticker
    
    if selected_ticker:
        render_ticker_news_analysis(selected_ticker)

def render_ticker_news_analysis(ticker):
    """Render comprehensive news analysis for a ticker"""
    
    st.markdown("---")
    st.subheader(f"📰 News Analysis: {ticker}")
    
    # News analysis controls
    col1, col2, col3 = st.columns(3)
    
    with col1:
        time_range = st.selectbox(
            "Time Range",
            ["24 hours", "3 days", "1 week", "1 month"],
            index=1
        )
    
    with col2:
        article_limit = st.slider("Max Articles", 5, 25, 10)
    
    with col3:
        include_sentiment = st.checkbox("Include Sentiment Analysis", value=True)
    
    # Load news data
    with st.spinner(f"Loading news for {ticker}..."):
        try:
            # Get comprehensive news summary
            news_summary = get_news_summary(ticker)
            
            if not news_summary or not news_summary.get('top_articles'):
                st.warning(f"No recent news found for {ticker}")
                return
            
            # Create news dashboard
            create_news_dashboard(
                ticker, 
                news_summary['top_articles'][:article_limit],
                news_summary.get('sentiment_summary') if include_sentiment else None
            )
            
            # Additional analysis
            render_news_insights(ticker, news_summary)
            
        except Exception as e:
            st.error(f"Error loading news for {ticker}: {str(e)}")

def render_news_insights(ticker, news_summary):
    """Render additional news insights and analysis"""
    
    with st.expander("📊 Detailed News Insights", expanded=False):
        
        # News metrics
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.markdown("**Article Metrics**")
            total_articles = news_summary.get('total_articles', 0)
            recent_articles = news_summary.get('recent_articles', 0)
            
            st.write(f"Total Articles: **{total_articles}**")
            st.write(f"Recent (24h): **{recent_articles}**")
            
            # Article frequency
            if total_articles > 0:
                frequency = recent_articles / max(1, total_articles) * 100
                st.write(f"News Activity: **{frequency:.1f}%**")
        
        with col2:
            st.markdown("**Sentiment Breakdown**")
            sentiment = news_summary.get('sentiment_summary', {})
            
            if sentiment:
                pos_count = sentiment.get('positive_count', 0)
                neg_count = sentiment.get('negative_count', 0)
                neu_count = sentiment.get('neutral_count', 0)
                
                st.write(f"Positive: **{pos_count}** 📈")
                st.write(f"Negative: **{neg_count}** 📉")
                st.write(f"Neutral: **{neu_count}** ➡️")
            else:
                st.write("No sentiment data available")
        
        with col3:
            st.markdown("**Market Impact**")
            
            # Calculate news impact score (placeholder)
            if sentiment:
                overall_score = sentiment.get('overall_score', 0)
                impact_level = "High" if abs(overall_score) > 0.5 else "Medium" if abs(overall_score) > 0.2 else "Low"
                
                st.write(f"Impact Level: **{impact_level}**")
                st.write(f"Sentiment Score: **{overall_score:.2f}**")
                
                # Recommendation based on sentiment
                if overall_score > 0.3:
                    st.success("🟢 Positive news sentiment detected")
                elif overall_score < -0.3:
                    st.error("🔴 Negative news sentiment detected")
                else:
                    st.info("🟡 Neutral news sentiment")
            else:
                st.write("Impact analysis unavailable")

def render_trending_news_tab():
    """Render trending news stories"""
    
    st.subheader("🔥 Trending Financial Stories")
    
    # Trending news controls
    col1, col2 = st.columns([3, 1])
    
    with col1:
        st.markdown("Discover the most talked-about stories in financial markets right now.")
    
    with col2:
        refresh_news = st.button("🔄 Refresh", help="Load latest trending stories")
    
    # Load trending news
    if refresh_news or 'trending_news_loaded' not in st.session_state:
        
        with st.spinner("Loading trending news..."):
            try:
                trending_articles = get_trending_news(15)
                
                if trending_articles:
                    st.session_state.trending_news = trending_articles
                    st.session_state.trending_news_loaded = True
                    st.success(f"Loaded {len(trending_articles)} trending stories")
                else:
                    st.warning("No trending stories available at the moment.")
                    return
                    
            except Exception as e:
                st.error(f"Error loading trending news: {str(e)}")
                return
    
    # Display trending news
    if hasattr(st.session_state, 'trending_news'):
        
        trending_articles = st.session_state.trending_news
        
        # Trending categories
        categories = st.multiselect(
            "Filter by Topics",
            ["All", "Earnings", "Market Moving", "Crypto", "IPO", "Mergers"],
            default=["All"]
        )
        
        # Display articles
        news_display = NewsCardDisplay()
        
        # Show as grid for better visual impact
        st.markdown("### 🏆 Top Stories")
        news_display.render_news_grid(trending_articles[:6], columns=2)
        
        # Show remaining as list
        if len(trending_articles) > 6:
            st.markdown("### 📋 More Stories")
            news_display.render_news_list(trending_articles[6:], max_articles=10)

def render_market_overview_tab():
    """Render market-wide news overview"""
    
    st.subheader("📊 Market News Overview")
    
    # Market overview controls
    col1, col2 = st.columns(2)
    
    with col1:
        market_focus = st.selectbox(
            "Market Focus",
            ["Overall Market", "Technology", "Healthcare", "Finance", "Energy", "Cryptocurrency"],
            index=0
        )
    
    with col2:
        analysis_depth = st.selectbox(
            "Analysis Depth",
            ["Summary", "Detailed", "Deep Analysis"],
            index=0
        )
    
    # Load market overview
    with st.spinner("Analyzing market news..."):
        try:
            # Get market-wide news based on focus
            if market_focus == "Overall Market":
                market_tickers = ["SPY", "QQQ", "DIA", "IWM"]
            elif market_focus == "Technology":
                market_tickers = ["AAPL", "MSFT", "GOOGL", "AMZN", "TSLA"]
            elif market_focus == "Healthcare":
                market_tickers = ["JNJ", "PFE", "UNH", "ABBV"]
            elif market_focus == "Finance":
                market_tickers = ["JPM", "BAC", "WFC", "C"]
            elif market_focus == "Energy":
                market_tickers = ["XOM", "CVX", "COP", "EOG"]
            elif market_focus == "Cryptocurrency":
                market_tickers = ["BTC-USD", "ETH-USD", "ADA-USD"]
            
            # Collect news from multiple sources
            all_news = []
            sentiment_data = []
            
            for ticker in market_tickers[:3]:  # Limit API calls
                try:
                    news_summary = get_news_summary(ticker)
                    if news_summary and news_summary.get('top_articles'):
                        all_news.extend(news_summary['top_articles'][:3])
                        
                        sentiment = news_summary.get('sentiment_summary')
                        if sentiment:
                            sentiment_data.append({
                                'ticker': ticker,
                                'sentiment_score': sentiment.get('overall_score', 0),
                                'articles_count': sentiment.get('total_articles', 0)
                            })
                except Exception:
                    continue
            
            # Display market overview
            if all_news:
                render_market_summary(market_focus, sentiment_data, all_news)
            else:
                st.warning(f"No news data available for {market_focus} sector.")
                
        except Exception as e:
            st.error(f"Error loading market overview: {str(e)}")

def render_market_summary(market_focus, sentiment_data, articles):
    """Render market sentiment summary"""
    
    # Market sentiment summary
    st.markdown(f"### 📈 {market_focus} Sentiment Summary")
    
    if sentiment_data:
        
        # Calculate overall market sentiment
        avg_sentiment = sum(s['sentiment_score'] for s in sentiment_data) / len(sentiment_data)
        total_articles = sum(s['articles_count'] for s in sentiment_data)
        
        # Display metrics
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("Overall Sentiment", f"{avg_sentiment:.2f}")
        
        with col2:
            sentiment_label = "Positive" if avg_sentiment > 0.1 else "Negative" if avg_sentiment < -0.1 else "Neutral"
            st.metric("Market Mood", sentiment_label)
        
        with col3:
            st.metric("Total Articles", total_articles)
        
        # Sentiment gauge
        sentiment_display = SentimentDisplay()
        sentiment_display.render_sentiment_gauge(avg_sentiment, size="large")
        
        # Individual ticker sentiment
        st.markdown("#### 📊 Ticker Breakdown")
        
        for sentiment in sentiment_data:
            ticker = sentiment['ticker']
            score = sentiment['sentiment_score']
            articles_count = sentiment['articles_count']
            
            col1, col2, col3 = st.columns([2, 1, 1])
            
            with col1:
                st.write(f"**{ticker}**")
            
            with col2:
                score_color = "#28a745" if score > 0.1 else "#dc3545" if score < -0.1 else "#6c757d"
                st.markdown(f'<span style="color: {score_color}; font-weight: 600;">{score:.2f}</span>', unsafe_allow_html=True)
            
            with col3:
                st.write(f"{articles_count} articles")
    
    # Recent articles
    st.markdown("#### 📰 Recent Market Articles")
    
    if articles:
        news_display = NewsCardDisplay()
        news_display.render_news_list(articles[:8], show_sentiment=True, max_articles=8)
    else:
        st.info("No recent articles available.")

if __name__ == "__main__":
    main()