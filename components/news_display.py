"""
News Display Component
Layout and formatting for news articles and sentiment analysis
"""

import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import re

# Import utilities
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from utils.formatting import (
    NewsFormatter, StyleFormatter, DataFormatter,
    NotificationFormatter
)
from utils.constants import NEWS_CONFIG

class NewsCardDisplay:
    """Display individual news articles as cards"""
    
    def __init__(self):
        self.formatter = NewsFormatter()
        self.style_formatter = StyleFormatter()
        self.max_summary_length = 300
    
    def render_news_card(self, article: Dict, show_sentiment: bool = True) -> None:
        """Render a single news article card"""
        
        title = article.get('title', 'No Title Available')
        url = article.get('url', '')
        source = article.get('source', 'Unknown Source')
        time_published = article.get('time_published', '')
        summary = article.get('summary', '')
        
        # Sentiment data if available
        sentiment_label = article.get('overall_sentiment_label', '')
        sentiment_score = article.get('overall_sentiment_score', 0)
        
        # Format timestamp
        formatted_time = self._format_article_time(time_published)
        
        # Create card container
        with st.container():
            # Card styling
            st.markdown("""
            <style>
            .news-card {
                border: 1px solid #e1e5e9;
                border-radius: 8px;
                padding: 16px;
                margin-bottom: 16px;
                background: white;
                box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            }
            .news-header {
                margin-bottom: 12px;
            }
            .news-title {
                font-size: 1.1em;
                font-weight: 600;
                color: #333;
                margin-bottom: 8px;
                line-height: 1.4;
            }
            .news-meta {
                color: #666;
                font-size: 0.85em;
                margin-bottom: 12px;
            }
            .news-summary {
                color: #555;
                font-size: 0.9em;
                line-height: 1.5;
                margin-bottom: 12px;
            }
            .news-actions {
                display: flex;
                justify-content: space-between;
                align-items: center;
            }
            </style>
            """, unsafe_allow_html=True)
            
            # Create columns for layout
            col1, col2 = st.columns([4, 1])
            
            with col1:
                # Article title (clickable if URL available)
                if url:
                    st.markdown(f"""
                    <div class="news-title">
                        <a href="{url}" target="_blank" style="text-decoration: none; color: #0066cc;">
                            {title}
                        </a>
                    </div>
                    """, unsafe_allow_html=True)
                else:
                    st.markdown(f'<div class="news-title">{title}</div>', unsafe_allow_html=True)
                
                # Meta information
                st.markdown(f"""
                <div class="news-meta">
                    <strong>{source}</strong> • {formatted_time}
                </div>
                """, unsafe_allow_html=True)
                
                # Summary (truncated if too long)
                if summary:
                    truncated_summary = self._truncate_summary(summary)
                    st.markdown(f'<div class="news-summary">{truncated_summary}</div>', unsafe_allow_html=True)
            
            with col2:
                # Sentiment badge
                if show_sentiment and sentiment_label:
                    sentiment_badge = self.style_formatter.get_sentiment_badge(
                        sentiment_label, sentiment_score
                    )
                    st.markdown(sentiment_badge, unsafe_allow_html=True)
                
                # Read more button
                if url:
                    st.link_button("Read More", url, use_container_width=True)
    
    def render_news_grid(self, articles: List[Dict], columns: int = 2,
                        show_sentiment: bool = True) -> None:
        """Render news articles in a grid layout"""
        
        if not articles:
            st.info("No news articles available.")
            return
        
        # Create columns
        cols = st.columns(columns)
        
        for idx, article in enumerate(articles):
            col_idx = idx % columns
            
            with cols[col_idx]:
                self.render_news_card(article, show_sentiment)
    
    def render_news_list(self, articles: List[Dict], show_sentiment: bool = True,
                        max_articles: Optional[int] = None) -> None:
        """Render news articles in a list format"""
        
        if not articles:
            st.info("No news articles available.")
            return
        
        # Limit articles if specified
        display_articles = articles[:max_articles] if max_articles else articles
        
        for article in display_articles:
            self.render_news_card(article, show_sentiment)
        
        # Show remaining count if truncated
        if max_articles and len(articles) > max_articles:
            remaining = len(articles) - max_articles
            st.info(f"Showing {max_articles} of {len(articles)} articles. {remaining} more available.")
    
    def _format_article_time(self, time_str: str) -> str:
        """Format article timestamp for display"""
        if not time_str:
            return "Unknown time"
        
        try:
            # Handle different timestamp formats
            if 'T' in time_str:
                # Alpha Vantage format: 20231201T120000
                dt = datetime.strptime(time_str, '%Y%m%dT%H%M%S')
            else:
                # ISO format or others
                dt = datetime.fromisoformat(time_str.replace('Z', '+00:00'))
            
            # Calculate time ago
            now = datetime.now()
            if dt.tzinfo:
                now = datetime.now(dt.tzinfo)
            
            time_diff = now - dt
            
            if time_diff.days > 0:
                return f"{time_diff.days} day{'s' if time_diff.days > 1 else ''} ago"
            elif time_diff.seconds > 3600:
                hours = time_diff.seconds // 3600
                return f"{hours} hour{'s' if hours > 1 else ''} ago"
            elif time_diff.seconds > 60:
                minutes = time_diff.seconds // 60
                return f"{minutes} minute{'s' if minutes > 1 else ''} ago"
            else:
                return "Just now"
                
        except (ValueError, TypeError):
            return DataFormatter.format_date(time_str, 'short')
    
    def _truncate_summary(self, summary: str) -> str:
        """Truncate summary if too long"""
        if len(summary) <= self.max_summary_length:
            return summary
        
        truncated = summary[:self.max_summary_length].rsplit(' ', 1)[0]
        return f"{truncated}..."

class SentimentDisplay:
    """Display sentiment analysis results"""
    
    def __init__(self):
        self.formatter = NewsFormatter()
        self.style_formatter = StyleFormatter()
    
    def render_sentiment_summary(self, sentiment_data: Dict) -> None:
        """Render sentiment analysis summary"""
        
        if not sentiment_data or sentiment_data.get('status') in ['no_news', 'error']:
            st.warning("No sentiment data available.")
            return
        
        # Extract sentiment metrics
        total_articles = sentiment_data.get('total_articles', 0)
        positive_count = sentiment_data.get('positive_count', 0)
        negative_count = sentiment_data.get('negative_count', 0)
        neutral_count = sentiment_data.get('neutral_count', 0)
        overall_score = sentiment_data.get('overall_score', 0)
        
        # Determine overall sentiment
        if overall_score > 0.1:
            overall_sentiment = "Positive"
            sentiment_color = "#28a745"
            sentiment_emoji = "📈"
        elif overall_score < -0.1:
            overall_sentiment = "Negative"
            sentiment_color = "#dc3545"
            sentiment_emoji = "📉"
        else:
            overall_sentiment = "Neutral"
            sentiment_color = "#6c757d"
            sentiment_emoji = "➡️"
        
        # Create summary card using native Streamlit components instead of raw HTML
        
        # Create a container with custom styling
        st.markdown(f"""
        <div style="
            background: linear-gradient(135deg, {sentiment_color}15, {sentiment_color}05);
            border-left: 4px solid {sentiment_color};
            border-radius: 8px;
            padding: 20px;
            margin: 16px 0;
        ">
            <h3 style="margin: 0 0 16px 0; color: #333;">
                {sentiment_emoji} Sentiment Analysis Summary
            </h3>
        </div>
        """, unsafe_allow_html=True)
        
        # Use native Streamlit columns for the content
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("**Overall Sentiment**")
            st.markdown(f'<div style="font-size: 1.3em; font-weight: 600; color: {sentiment_color};">{overall_sentiment}</div>', unsafe_allow_html=True)
            st.caption(f"Score: {overall_score:.3f}")
        
        with col2:
            st.markdown("**Article Breakdown**")
            breakdown_col1, breakdown_col2, breakdown_col3 = st.columns(3)
            
            with breakdown_col1:
                st.metric("Positive", positive_count, delta=None, delta_color="normal")
            
            with breakdown_col2:
                st.metric("Negative", negative_count, delta=None, delta_color="normal") 
            
            with breakdown_col3:
                st.metric("Neutral", neutral_count, delta=None, delta_color="normal")
            
            st.caption(f"Total: {total_articles} articles")
    
    def render_sentiment_gauge(self, sentiment_score: float, size: str = "medium") -> None:
        """Render sentiment as a gauge/meter"""
        
        # Normalize score to 0-100 scale
        normalized_score = (sentiment_score + 1) * 50
        
        # Determine colors based on score
        if sentiment_score > 0.3:
            color = "#28a745"
            label = "Positive"
        elif sentiment_score < -0.3:
            color = "#dc3545"
            label = "Negative"
        else:
            color = "#ffc107"
            label = "Neutral"
        
        # Size settings
        if size == "small":
            width, height = 150, 80
            font_size = "0.8em"
        elif size == "large":
            width, height = 300, 160
            font_size = "1.2em"
        else:  # medium
            width, height = 200, 100
            font_size = "1em"
        
        # Create gauge HTML
        st.markdown(f"""
        <div style="text-align: center; margin: 16px 0;">
            <div style="
                width: {width}px;
                height: {height}px;
                border: 8px solid #e9ecef;
                border-top: 8px solid {color};
                border-radius: 50%;
                margin: 0 auto 12px auto;
                position: relative;
                transform: rotate(-90deg);
            ">
                <div style="
                    position: absolute;
                    top: 50%;
                    left: 50%;
                    transform: translate(-50%, -50%) rotate(90deg);
                    font-size: {font_size};
                    font-weight: 600;
                    color: {color};
                ">
                    {sentiment_score:.2f}
                </div>
            </div>
            <div style="font-size: {font_size}; font-weight: 500; color: {color};">
                {label}
            </div>
        </div>
        """, unsafe_allow_html=True)
    
    def render_sentiment_timeline(self, sentiment_history: List[Dict]) -> None:
        """Render sentiment changes over time"""
        
        if not sentiment_history:
            st.info("No sentiment history available.")
            return
        
        # Create timeline
        for idx, entry in enumerate(sentiment_history):
            date = entry.get('date', 'Unknown')
            sentiment = entry.get('sentiment', 'Neutral')
            score = entry.get('score', 0)
            articles_count = entry.get('articles_count', 0)
            
            # Timeline item
            st.markdown(f"""
            <div style="
                display: flex;
                align-items: center;
                margin: 12px 0;
                padding: 12px;
                border-left: 3px solid {'#28a745' if score > 0 else '#dc3545' if score < 0 else '#6c757d'};
                background: #f8f9fa;
                border-radius: 0 8px 8px 0;
            ">
                <div style="flex: 1;">
                    <strong>{date}</strong> - {sentiment} ({score:.2f})
                </div>
                <div style="color: #666; font-size: 0.8em;">
                    {articles_count} articles
                </div>
            </div>
            """, unsafe_allow_html=True)

class NewsFilters:
    """Interactive filters for news content"""
    
    def __init__(self):
        pass
    
    def render_news_filters(self) -> Dict:
        """Render interactive news filters"""
        
        filters = {}
        
        # Create filter columns
        col1, col2, col3 = st.columns(3)
        
        with col1:
            # Time filter
            time_filter = st.selectbox(
                "Time Range",
                ["All Time", "Last 24 hours", "Last 3 days", "Last week", "Last month"],
                index=1
            )
            filters['time_range'] = time_filter
        
        with col2:
            # Sentiment filter
            sentiment_filter = st.selectbox(
                "Sentiment",
                ["All", "Positive", "Negative", "Neutral"],
                index=0
            )
            filters['sentiment'] = sentiment_filter
        
        with col3:
            # Source filter
            source_filter = st.selectbox(
                "Source",
                ["All Sources", "Alpha Vantage", "EODHD", "Major News"],
                index=0
            )
            filters['source'] = source_filter
        
        # Keywords search
        keywords = st.text_input(
            "Search Keywords",
            placeholder="Enter keywords to filter news..."
        )
        if keywords:
            filters['keywords'] = keywords.split()
        
        return filters
    
    def filter_articles(self, articles: List[Dict], filters: Dict) -> List[Dict]:
        """Apply filters to articles list"""
        
        if not articles:
            return articles
        
        filtered = articles.copy()
        
        # Time filter
        time_range = filters.get('time_range', 'All Time')
        if time_range != 'All Time':
            hours_back = {
                'Last 24 hours': 24,
                'Last 3 days': 72,
                'Last week': 168,
                'Last month': 720
            }.get(time_range, 24)
            
            cutoff_time = datetime.now() - timedelta(hours=hours_back)
            
            filtered = [
                article for article in filtered
                if self._is_recent_article(article, cutoff_time)
            ]
        
        # Sentiment filter
        sentiment_filter = filters.get('sentiment', 'All')
        if sentiment_filter != 'All':
            filtered = [
                article for article in filtered
                if self._matches_sentiment(article, sentiment_filter)
            ]
        
        # Keywords filter
        keywords = filters.get('keywords', [])
        if keywords:
            filtered = [
                article for article in filtered
                if self._contains_keywords(article, keywords)
            ]
        
        return filtered
    
    def _is_recent_article(self, article: Dict, cutoff_time: datetime) -> bool:
        """Check if article is within time range"""
        try:
            time_str = article.get('time_published', '')
            if not time_str:
                return True  # Include if no timestamp
            
            if 'T' in time_str:
                article_time = datetime.strptime(time_str, '%Y%m%dT%H%M%S')
            else:
                article_time = datetime.fromisoformat(time_str.replace('Z', '+00:00'))
            
            return article_time >= cutoff_time
        except (ValueError, TypeError):
            return True  # Include if can't parse time
    
    def _matches_sentiment(self, article: Dict, sentiment_filter: str) -> bool:
        """Check if article matches sentiment filter"""
        sentiment_label = article.get('overall_sentiment_label', '').lower()
        
        if sentiment_filter == 'Positive':
            return 'positive' in sentiment_label or 'bullish' in sentiment_label
        elif sentiment_filter == 'Negative':
            return 'negative' in sentiment_label or 'bearish' in sentiment_label
        elif sentiment_filter == 'Neutral':
            return 'neutral' in sentiment_label
        
        return True  # Include all if no specific filter
    
    def _contains_keywords(self, article: Dict, keywords: List[str]) -> bool:
        """Check if article contains any of the keywords"""
        text = f"{article.get('title', '')} {article.get('summary', '')}".lower()
        
        return any(keyword.lower() in text for keyword in keywords)

class NewsSearchInterface:
    """Search interface for news articles"""
    
    def __init__(self):
        self.filters = NewsFilters()
    
    def render_search_interface(self) -> Dict:
        """Render complete news search interface"""
        
        st.subheader("📰 News Search & Filters")
        
        # Main search bar
        search_query = st.text_input(
            "Search News",
            placeholder="Enter ticker symbols, company names, or keywords...",
            help="Search across news titles and content"
        )
        
        # Advanced filters in expander
        with st.expander("🔧 Advanced Filters"):
            filters = self.filters.render_news_filters()
        
        # Search settings
        col1, col2 = st.columns(2)
        with col1:
            max_results = st.slider("Max Results", 5, 50, 20)
        with col2:
            sort_by = st.selectbox(
                "Sort By",
                ["Relevance", "Date (Newest)", "Date (Oldest)", "Sentiment"]
            )
        
        return {
            'search_query': search_query,
            'max_results': max_results,
            'sort_by': sort_by,
            **filters
        }

# Utility functions
def display_news_section(articles: List[Dict], sentiment_data: Optional[Dict] = None,
                        title: str = "Latest News") -> None:
    """Display complete news section with articles and sentiment"""
    
    st.subheader(title)
    
    if sentiment_data:
        # Display sentiment summary first
        sentiment_display = SentimentDisplay()
        sentiment_display.render_sentiment_summary(sentiment_data)
    
    # Display news articles
    news_display = NewsCardDisplay()
    news_display.render_news_list(articles, show_sentiment=True)

def create_news_dashboard(ticker: str, articles: List[Dict], 
                         sentiment_data: Optional[Dict] = None) -> None:
    """Create a complete news dashboard for a ticker"""
    
    st.title(f"📰 News Dashboard - {ticker}")
    
    # Summary metrics
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("Total Articles", len(articles))
    
    with col2:
        if sentiment_data:
            overall_sentiment = sentiment_data.get('overall_score', 0)
            sentiment_label = "Positive" if overall_sentiment > 0.1 else "Negative" if overall_sentiment < -0.1 else "Neutral"
            st.metric("Overall Sentiment", sentiment_label)
        else:
            st.metric("Overall Sentiment", "N/A")
    
    with col3:
        # Count recent articles using NewsFilters class
        filters = NewsFilters()
        recent_articles = len([
            a for a in articles 
            if filters._is_recent_article(a, datetime.now() - timedelta(hours=24))
        ]) if articles else 0
        st.metric("Recent (24h)", recent_articles)
    
    # Main content
    display_news_section(articles, sentiment_data, f"News for {ticker}")

def filter_and_display_news(articles: List[Dict], search_params: Dict) -> List[Dict]:
    """Filter articles based on search parameters and display results"""
    
    if not articles:
        st.info("No news articles found.")
        return []
    
    # Apply filters
    filters = NewsFilters()
    filtered_articles = filters.filter_articles(articles, search_params)
    
    # Sort articles
    sort_by = search_params.get('sort_by', 'Relevance')
    if sort_by == 'Date (Newest)':
        filtered_articles.sort(key=lambda x: x.get('time_published', ''), reverse=True)
    elif sort_by == 'Date (Oldest)':
        filtered_articles.sort(key=lambda x: x.get('time_published', ''))
    elif sort_by == 'Sentiment':
        filtered_articles.sort(
            key=lambda x: x.get('overall_sentiment_score', 0), 
            reverse=True
        )
    
    # Limit results
    max_results = search_params.get('max_results', 20)
    filtered_articles = filtered_articles[:max_results]
    
    # Display results
    news_display = NewsCardDisplay()
    news_display.render_news_list(filtered_articles)
    
    return filtered_articles


