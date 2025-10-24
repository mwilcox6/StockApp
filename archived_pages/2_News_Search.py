"""
News Search Page
Search and analyze news articles for stocks with sentiment analysis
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
from utils.news_api import NewsAPI, get_news_summary
from components.sidebar import FilterSidebar, get_sidebar_state, render_main_sidebar
from components.news_display import display_news_section, NewsCardDisplay
from utils.formatting import NewsFormatter, StyleFormatter

# Initialize components
news_api = NewsAPI()
news_display = NewsCardDisplay()
news_formatter = NewsFormatter()
style_formatter = StyleFormatter()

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
    st.title("📰 News & Sentiment Analysis")
    st.markdown("""
    Search for news articles and analyze sentiment for stocks and cryptocurrencies:
    - **Latest financial news** with real-time updates
    - **Sentiment analysis** (Positive, Negative, Neutral)
    - **Multiple news sources** (Alpha Vantage, EODHD)
    - **Historical news search** with date filtering
    - **Article summaries** and direct links
    """)
    
    # Get sidebar state for filters
    sidebar_state = get_sidebar_state()
    
    # Render search interface
    search_results = render_news_search_interface()
    
    if search_results and search_results.get('selected_ticker'):
        # Display news and sentiment analysis
        render_news_analysis(
            search_results['selected_ticker'],
            search_results.get('news_options', {})
        )

def render_news_search_interface():
    """Render the news search interface with ticker selection and options"""
    
    st.subheader("🎯 Select Stock for News Analysis")
    
    # Get all available tickers
    all_tickers = get_all_tickers()
    
    # Create columns for layout
    col1, col2 = st.columns([2, 1])
    
    with col1:
        # Search input with proper filtering
        search_input = st.text_input(
            "Search by Ticker or Company Name",
            placeholder="Type ticker (AAPL) or company name (Apple, Tesla, etc.)",
            help="Search is case insensitive. Find news for any stock or crypto."
        ).strip()
        
        # Filter tickers based on search input
        if search_input:
            search_lower = search_input.lower().strip()
            
            # Smart filtering with relevance scoring
            matches = []
            for ticker, name in all_tickers.items():
                ticker_lower = ticker.lower()
                name_lower = name.lower()
                
                score = 0
                
                # Exact matches
                if ticker_lower == search_lower:
                    score = 1000
                elif name_lower == search_lower:
                    score = 950
                
                # Starts with matches  
                elif ticker_lower.startswith(search_lower):
                    score = 900
                elif name_lower.startswith(search_lower):
                    score = 850
                
                # Word matches
                elif any(word.startswith(search_lower) for word in name_lower.split()):
                    score = 800
                elif any(word == search_lower for word in name_lower.split()):
                    score = 750
                
                # Contains matches
                elif search_lower in ticker_lower:
                    score = 700
                elif search_lower in name_lower:
                    score = 650
                
                if score > 0:
                    matches.append((score, ticker, name))
            
            # Sort by relevance and format for display
            matches.sort(key=lambda x: x[0], reverse=True)
            
            if matches:
                # Show top 15 matches
                top_matches = matches[:15]
                filtered_options = [""] + [f"{ticker} - {name}" for _, ticker, name in top_matches]
                st.info(f"🔍 Found {len(matches)} matches, showing top {min(15, len(matches))}")
            else:
                filtered_options = [""]
                st.warning("❌ No matches found. Try a different search term.")
        
        else:
            # Show popular tickers when not searching
            popular_tickers = DEFAULT_TICKERS[:10]
            filtered_options = [""] + [f"{ticker} - {all_tickers[ticker]}" for ticker in popular_tickers if ticker in all_tickers]
            st.info("💡 Start typing to search, or choose from popular tickers below:")
        
        # Ticker selectbox
        selected_option = st.selectbox(
            "Select Ticker for News",
            filtered_options,
            format_func=lambda x: x if x else "Choose a ticker for news analysis..."
        )
    
    with col2:
        # News search options
        st.markdown("**📊 News Options:**")
        
        # Number of articles
        max_articles = st.slider(
            "Max Articles",
            min_value=5,
            max_value=50,
            value=20,
            help="Maximum number of articles to fetch"
        )
        
        # Time range
        time_range = st.selectbox(
            "Time Range",
            ["Last 24 Hours", "Last 3 Days", "Last Week", "Last Month"],
            help="How far back to search for news"
        )
        
        # News source preference
        news_source = st.selectbox(
            "News Source",
            ["Auto (Best Available)", "Alpha Vantage", "EODHD"],
            help="Choose preferred news source"
        )
        
        # Sentiment filter
        sentiment_filter = st.multiselect(
            "Filter by Sentiment",
            ["Positive", "Negative", "Neutral"],
            default=["Positive", "Negative", "Neutral"],
            help="Show only articles with selected sentiment"
        )
    
    # Process selection
    selected_ticker = ""
    ticker_name = "Unknown"
    
    if selected_option and selected_option.strip():
        # Extract ticker (everything before " - ")
        selected_ticker = selected_option.split(" - ")[0].strip()
        ticker_name = all_tickers.get(selected_ticker, "Unknown")
        
        # Show selection confirmation
        st.success(f"✅ Selected: **{selected_ticker}** - {ticker_name}")
    
    return {
        'selected_ticker': selected_ticker,
        'ticker_name': ticker_name,
        'news_options': {
            'max_articles': max_articles,
            'time_range': time_range,
            'news_source': news_source,
            'sentiment_filter': sentiment_filter
        }
    }

def render_news_analysis(ticker, news_options):
    """Render complete news analysis for selected ticker"""
    
    if not ticker:
        st.info("👆 Please select a ticker above to begin news analysis")
        return
    
    st.markdown("---")
    st.header(f"📰 News Analysis: {ticker}")
    
    # Load and display news
    with st.spinner(f"Loading news for {ticker}..."):
        try:
            # Get news summary
            news_summary = get_news_summary(ticker)
            
            if news_summary and news_summary.get('top_articles'):
                render_news_dashboard(news_summary, ticker, news_options)
            else:
                st.warning(f"No recent news found for {ticker}. Try a different ticker or check back later.")
                
        except Exception as e:
            st.error(f"Error loading news for {ticker}: {str(e)}")
            st.info("This might be due to API limits or network issues. Please try again later.")

def render_news_dashboard(news_summary, ticker, news_options):
    """Render the complete news dashboard with metrics and articles"""
    
    # News metrics row
    st.subheader("📊 News Overview")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        total_articles = news_summary.get('total_articles', 0)
        st.metric("Total Articles", total_articles)
    
    with col2:
        recent_articles = news_summary.get('recent_articles', 0)
        st.metric("Recent (24h)", recent_articles)
    
    with col3:
        sentiment = news_summary.get('sentiment_summary', {})
        overall_score = sentiment.get('overall_score', 0)
        sentiment_label = "Positive" if overall_score > 0.1 else "Negative" if overall_score < -0.1 else "Neutral"
        st.metric("Overall Sentiment", sentiment_label)
    
    with col4:
        avg_sentiment = sentiment.get('overall_score', 0)
        formatted_score = f"{avg_sentiment:.3f}" if avg_sentiment != 0 else "0.000"
        st.metric("Sentiment Score", formatted_score)
    
    # Sentiment breakdown
    if sentiment:
        st.subheader("🎭 Sentiment Breakdown")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            positive_count = sentiment.get('positive_count', 0)
            positive_pct = (positive_count / total_articles * 100) if total_articles > 0 else 0
            st.metric("📈 Positive", f"{positive_count} ({positive_pct:.1f}%)")
        
        with col2:
            neutral_count = sentiment.get('neutral_count', 0) 
            neutral_pct = (neutral_count / total_articles * 100) if total_articles > 0 else 0
            st.metric("➖ Neutral", f"{neutral_count} ({neutral_pct:.1f}%)")
        
        with col3:
            negative_count = sentiment.get('negative_count', 0)
            negative_pct = (negative_count / total_articles * 100) if total_articles > 0 else 0
            st.metric("📉 Negative", f"{negative_count} ({negative_pct:.1f}%)")
    
    # Articles section
    st.subheader("📰 Latest Articles")
    
    # Filter articles by sentiment if specified
    articles = news_summary.get('top_articles', [])
    sentiment_filter = news_options.get('sentiment_filter', ['Positive', 'Negative', 'Neutral'])
    
    if sentiment_filter and len(sentiment_filter) < 3:
        # Filter articles based on sentiment
        filtered_articles = []
        for article in articles:
            article_sentiment = article.get('overall_sentiment_label', '').title()
            if article_sentiment in sentiment_filter:
                filtered_articles.append(article)
        articles = filtered_articles
        
        if not articles:
            st.info(f"No articles found matching sentiment filter: {', '.join(sentiment_filter)}")
            return
    
    # Limit articles based on user preference
    max_articles = news_options.get('max_articles', 20)
    articles = articles[:max_articles]
    
    # Display articles
    if articles:
        st.info(f"Showing {len(articles)} articles")
        
        # Display using the news display component
        display_news_section(
            articles,
            sentiment,
            f"Latest News for {ticker}",
            show_sentiment=True
        )
    else:
        st.info("No articles available with the current filters.")

if __name__ == "__main__":
    main()