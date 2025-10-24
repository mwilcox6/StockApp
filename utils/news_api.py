"""
News API Module
Handles news and sentiment data from Alpha Vantage and EODHD APIs
Primary: Alpha Vantage, Fallback: EODHD
"""

import streamlit as st
import requests
import pandas as pd
from datetime import datetime, timedelta
from typing import List, Tuple, Dict, Optional

from .constants import (
    get_api_keys, EODHD_NEWS_URL, EODHD_SENTIMENT_URL, FINNHUB_NEWS_URL,
    NEWS_CONFIG, CACHE_CONFIG, ERROR_MESSAGES, SUCCESS_MESSAGES
)

# Try to import Alpha Vantage fallback
try:
    import sys
    import os
    sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
    from alpha_vantage_fallback import (
        AlphaVantageAPI, 
        fetch_news_sentiment_av_fallback
    )
    ALPHA_VANTAGE_AVAILABLE = True
except ImportError:
    ALPHA_VANTAGE_AVAILABLE = False

class NewsAPI:
    """Main news API handler with multiple source support - Alpha Vantage primary, EODHD fallback"""
    
    def __init__(self):
        self.api_keys = get_api_keys()
        if ALPHA_VANTAGE_AVAILABLE and 'AlphaVantageAPI' in globals():
            self.alpha_vantage = AlphaVantageAPI(self.api_keys['alpha_vantage'])
        else:
            self.alpha_vantage = None
    
    @st.cache_data(ttl=CACHE_CONFIG['news_ttl'])
    def fetch_news_sentiment(_self, ticker: str, use_fallback: bool = True) -> Tuple[List[Dict], List[Dict]]:
        """
        Fetch news and sentiment with Alpha Vantage primary, prioritizing sentiment-enabled APIs (EODHD, Finnhub, FMP)
        
        Args:
            ticker: Stock ticker symbol
            use_fallback: Whether to use fallback APIs (EODHD, Finnhub, FMP) if Alpha Vantage fails
            
        Returns:
            Tuple of (news_list, sentiment_list)
        """
        news, sentiment = [], []
        
        # First try Alpha Vantage (primary) - suppress success messages to reduce UI clutter
        if _self.alpha_vantage:
            try:
                news, sentiment = _self._fetch_alpha_vantage_news(ticker)
                if news or sentiment:
                    # Only show success in debug mode
                    # st.success(f"✅ Retrieved {len(news)} articles from Alpha Vantage")
                    return news, sentiment
            except Exception as e:
                # Only show Alpha Vantage errors if no fallback available
                if not use_fallback:
                    st.warning(f"Alpha Vantage news fetch failed: {e}")
        
        # Use comprehensive fallback chain (FMP, Finnhub, EODHD)
        if use_fallback:
            try:
                # Don't show "trying fallback" message to reduce UI clutter
                # st.info(f"Trying fallback APIs for {ticker}...")
                return _self.fetch_news_sentiment_with_fallback(ticker)
            except Exception as e:
                # Handle fallback errors
                st.warning(f"News data temporarily unavailable: {str(e)[:50]}...")
        
        return news, sentiment
    
    def _fetch_eodhd_news(self, ticker: str) -> Tuple[List[Dict], List[Dict]]:
        """Fetch news and sentiment from EODHD API"""
        # Extract the ticker symbol
        s = ticker.split("-")[0].lower() + ".us"
        params = {
            "s": s,
            "api_token": self.api_keys['eodhd'],
            "limit": NEWS_CONFIG['max_articles']
        }

        news, sentiment = [], []

        try:
            news_response = requests.get(EODHD_NEWS_URL, params=params, timeout=10)
            news_response.raise_for_status()
            news_data = news_response.json()
        except Exception as e:
            news_data = None

        if isinstance(news_data, dict):
            news = news_data.get("data", [])
        elif isinstance(news_data, list):
            news = news_data
        else:
            news = []

        # Fetch sentiment (may not be available on free tier)
        try:
            sentiment_response = requests.get(EODHD_SENTIMENT_URL, params=params, timeout=10)
            sentiment_response.raise_for_status()
            sentiment_data = sentiment_response.json()
        except Exception as e:
            sentiment_data = None

        if isinstance(sentiment_data, dict):
            sentiment = sentiment_data.get(s, [])
        elif isinstance(sentiment_data, list):
            sentiment = sentiment_data  
        else:
            sentiment = []

        return news, sentiment
    
    def _fetch_alpha_vantage_news(self, ticker: str) -> Tuple[List[Dict], List[Dict]]:
        """Fetch news and sentiment from Alpha Vantage API"""
        if not self.alpha_vantage:
            return [], []
        # Clean ticker for Alpha Vantage
        clean_ticker = ticker.split("-")[0].upper()
        try:
            news_data = self.alpha_vantage.get_news_sentiment(clean_ticker, limit=NEWS_CONFIG['max_articles'])
        except Exception as e:
            news_data = None
        if not news_data:
            return [], []
        
        # Format news similar to EODHD format
        news = []
        sentiment = []
        
        for article in news_data.get('news', []):
            news.append({
                'title': article.get('title', ''),
                'url': article.get('url', ''),
                'summary': article.get('summary', ''),
                'source': article.get('source', ''),
                'time_published': article.get('time_published', ''),
                'authors': article.get('authors', []),
                'overall_sentiment_score': article.get('overall_sentiment_score', 0),
                'overall_sentiment_label': article.get('overall_sentiment_label', 'Neutral')
            })
            
            # Extract sentiment for this ticker
            ticker_sentiment = None
            if 'ticker_sentiment' in article:
                for ts in article['ticker_sentiment']:
                    if ts.get('ticker') == clean_ticker:
                        ticker_sentiment = ts
                        break
            
            if ticker_sentiment:
                sentiment.append({
                    'ticker': ticker_sentiment.get('ticker', clean_ticker),
                    'sentiment': ticker_sentiment.get('sentiment_label', 'Neutral'),
                    'score': float(ticker_sentiment.get('sentiment_score', '0.0')),
                    'relevance_score': float(ticker_sentiment.get('relevance_score', '0.0'))
                })
        
        return news, sentiment

    def _fetch_fmp_news(self, ticker: str) -> Tuple[List[Dict], List[Dict]]:
        """Fetch news from FinancialModelingPrep API (no sentiment)"""
        api_key = self.api_keys.get('financial_modeling_prep')
        if not api_key:
            return [], []
        clean_ticker = ticker.split("-")[0].upper()
        url = f"https://financialmodelingprep.com/api/v3/stock_news"
        params = {
            "tickers": clean_ticker,
            "limit": NEWS_CONFIG['max_articles'],
            "apikey": api_key
        }
        news = []
        try:
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            news_data = response.json()
        except Exception as e:
            news_data = None
        if isinstance(news_data, list):
            for article in news_data:
                news.append({
                    'title': article.get('title', ''),
                    'url': article.get('url', ''),
                    'summary': article.get('text', ''),
                    'source': article.get('site', ''),
                    'time_published': article.get('publishedDate', ''),
                    'authors': [],
                    'overall_sentiment_score': 0,
                    'overall_sentiment_label': 'Neutral',
                    'relevance_score': 1.0
                })
        return news, []

    def _fetch_finnhub_news(self, ticker: str) -> Tuple[List[Dict], List[Dict]]:
        """Fetch news from Finnhub API (no sentiment)"""
        api_key = self.api_keys.get('finnhub')
        if not api_key:
            return [], []
        
        clean_ticker = ticker.split("-")[0].upper()
        
        # Get date range for news (last 30 days)
        end_date = datetime.now()
        start_date = end_date - timedelta(days=30)
        
        params = {
            'symbol': clean_ticker,
            'from': start_date.strftime('%Y-%m-%d'),
            'to': end_date.strftime('%Y-%m-%d'),
            'token': api_key
        }
        
        news = []
        
        try:
            response = requests.get(FINNHUB_NEWS_URL, params=params, timeout=10)
            response.raise_for_status()
            news_data = response.json()
        except Exception as e:
            news_data = None
        
        if isinstance(news_data, list):
            for article in news_data[:NEWS_CONFIG['max_articles']]:
                # Convert Unix timestamp to readable date
                timestamp = article.get('datetime', 0)
                if timestamp:
                    pub_date = datetime.fromtimestamp(timestamp).isoformat()
                else:
                    pub_date = datetime.now().isoformat()
                
                news.append({
                    'title': article.get('headline', ''),
                    'url': article.get('url', ''),
                    'summary': article.get('summary', ''),
                    'source': article.get('source', 'Finnhub'),
                    'time_published': pub_date,
                    'authors': [],
                    'overall_sentiment_score': 0,
                    'overall_sentiment_label': 'Neutral',
                    'relevance_score': 1.0,
                    'image': article.get('image', '')
                })
        
        return news, []

    def fetch_news_sentiment_with_fallback(_self, ticker: str) -> Tuple[List[Dict], List[Dict]]:
        """
        Fetch news and sentiment with smart fallback: Prioritize APIs with sentiment data
        Order: Alpha Vantage → EODHD → Finnhub → FMP
        """
        news, sentiment = [], []
        
        # Try Alpha Vantage first (has both news and sentiment)
        if _self.alpha_vantage:
            try:
                news, sentiment = _self._fetch_alpha_vantage_news(ticker)
                if news and sentiment:  # Prioritize sources with both
                    return news, sentiment
                elif news:  # Keep Alpha Vantage news even without sentiment
                    alpha_news = news
            except Exception as e:
                pass
        
        # Try EODHD next (has both news and sentiment) 
        try:
            eodhd_news, eodhd_sentiment = _self._fetch_eodhd_news(ticker)
            if eodhd_news and eodhd_sentiment:  # Has both news and sentiment
                return eodhd_news, eodhd_sentiment
            elif eodhd_news:  # Keep EODHD news for later
                news = eodhd_news
            elif eodhd_sentiment and 'alpha_news' in locals():  # Use Alpha Vantage news with EODHD sentiment
                return alpha_news, eodhd_sentiment
        except Exception as e:
            if "402" not in str(e) and "Payment Required" not in str(e):
                pass  # Suppress payment errors
        
        # Try Finnhub (news only, no sentiment)
        try:
            finnhub_news, _ = _self._fetch_finnhub_news(ticker)
            if finnhub_news and not news:  # Only use if we don't have better news
                news = finnhub_news
        except Exception as e:
            pass
        
        # Try FMP (news only, no sentiment)
        try:
            fmp_news, _ = _self._fetch_fmp_news(ticker)
            if fmp_news and not news:  # Only use if we don't have any news yet
                news = fmp_news
        except Exception as e:
            pass
        
        # If we have news but no sentiment, generate basic sentiment analysis
        if news and not sentiment:
            sentiment = _self._generate_basic_sentiment(news)
            # Also update the news articles with sentiment scores
            for i, article in enumerate(news):
                if i < len(sentiment):
                    article['overall_sentiment_score'] = sentiment[i]['score']
                    article['overall_sentiment_label'] = sentiment[i]['label']
        
        # Return whatever we found (prioritizing news sources with sentiment)
        return news, sentiment
    
    def _generate_basic_sentiment(self, news: List[Dict]) -> List[Dict]:
        """Generate basic sentiment analysis from news titles and summaries"""
        sentiment_data = []
        
        # Simple keyword-based sentiment analysis
        positive_keywords = [
            'gain', 'rise', 'up', 'surge', 'boost', 'profit', 'beat', 'exceed', 'strong', 'growth',
            'bullish', 'positive', 'higher', 'increase', 'rally', 'jump', 'soar', 'outperform'
        ]
        negative_keywords = [
            'loss', 'fall', 'drop', 'decline', 'down', 'crash', 'plunge', 'weak', 'bearish', 
            'negative', 'lower', 'decrease', 'miss', 'underperform', 'warning', 'concern'
        ]
        
        for article in news:
            title = (article.get('title', '') or '').lower()
            summary = (article.get('summary', '') or '').lower()
            text = f"{title} {summary}"
            
            positive_score = sum(1 for word in positive_keywords if word in text)
            negative_score = sum(1 for word in negative_keywords if word in text)
            
            # Calculate sentiment score (-1 to 1)
            if positive_score > negative_score:
                score = min(0.8, 0.2 + (positive_score - negative_score) * 0.15)
                label = 'Positive'
            elif negative_score > positive_score:
                score = max(-0.8, -0.2 - (negative_score - positive_score) * 0.15)
                label = 'Negative'
            else:
                score = 0.0
                label = 'Neutral'
            
            sentiment_data.append({
                'score': score,
                'label': label,
                'relevance_score': 1.0,
                'source': 'Basic Analysis'
            })
        
        return sentiment_data
    
class NewsProcessor:
    """Process and analyze news data"""
    
    @staticmethod
    def filter_news_by_relevance(news: List[Dict], min_relevance: float = 0.5) -> List[Dict]:
        """Filter news articles by relevance score"""
        return [
            article for article in news 
            if article.get('relevance_score', 1.0) >= min_relevance
        ]
    
    @staticmethod
    def filter_news_by_time(news: List[Dict], hours_back: int = 24) -> List[Dict]:
        """Filter news articles by time window"""
        cutoff_time = datetime.now() - timedelta(hours=hours_back)
        filtered_news = []
        
        for article in news:
            try:
                # Parse different time formats
                time_str = article.get('time_published', '')
                if 'T' in time_str:
                    # Alpha Vantage format: 20231201T120000
                    article_time = datetime.strptime(time_str, '%Y%m%dT%H%M%S')
                else:
                    # EODHD format or other
                    article_time = datetime.fromisoformat(time_str.replace('Z', '+00:00'))
                
                if article_time >= cutoff_time:
                    filtered_news.append(article)
            except (ValueError, TypeError):
                # If we can't parse the time, include the article
                filtered_news.append(article)
        
        return filtered_news
    
    @staticmethod
    def calculate_sentiment_summary(sentiment: List[Dict]) -> Dict[str, float]:
        """Calculate overall sentiment summary"""
        if not sentiment:
            return {
                'overall_score': 0.0,
                'positive_count': 0,
                'negative_count': 0,
                'neutral_count': 0,
                'average_relevance': 0.0
            }
        
        scores = [s.get('score', 0) for s in sentiment]
        relevance_scores = [s.get('relevance_score', 0) for s in sentiment]
        
        positive_count = sum(1 for s in scores if s > NEWS_CONFIG['sentiment_threshold'])
        negative_count = sum(1 for s in scores if s < -NEWS_CONFIG['sentiment_threshold'])
        neutral_count = len(scores) - positive_count - negative_count
        
        return {
            'overall_score': sum(scores) / len(scores) if scores else 0.0,
            'positive_count': positive_count,
            'negative_count': negative_count,
            'neutral_count': neutral_count,
            'average_relevance': sum(relevance_scores) / len(relevance_scores) if relevance_scores else 0.0,
            'total_articles': len(sentiment)
        }
    
    @staticmethod
    def get_top_news(news: List[Dict], limit: int = 5) -> List[Dict]:
        """Get top news articles sorted by relevance and recency"""
        # Sort by relevance score (if available) and then by time
        def sort_key(article):
            relevance = article.get('relevance_score', 0.5)
            try:
                time_str = article.get('time_published', '')
                if 'T' in time_str:
                    time_val = datetime.strptime(time_str, '%Y%m%dT%H%M%S').timestamp()
                else:
                    time_val = datetime.fromisoformat(time_str.replace('Z', '+00:00')).timestamp()
            except:
                time_val = 0
            
            return (relevance, time_val)
        
        sorted_news = sorted(news, key=sort_key, reverse=True)
        return sorted_news[:limit]

class NewsSearchAPI:
    """Search and filter news across multiple sources"""
    
    def __init__(self):
        self.news_api = NewsAPI()
        self.processor = NewsProcessor()
    
    def search_news_by_keywords(self, keywords: List[str], tickers: Optional[List[str]] = None) -> List[Dict]:
        """Search news by keywords across multiple tickers"""
        all_news = []
        
        if tickers:
            for ticker in tickers:
                # CHANGE: Use fallback logic
                news, _ = self.news_api.fetch_news_sentiment_with_fallback(ticker)
                # Filter by keywords
                filtered_news = [
                    article for article in news
                    if any(keyword.lower() in article.get('title', '').lower() or 
                          keyword.lower() in article.get('summary', '').lower()
                          for keyword in keywords)
                ]
                all_news.extend(filtered_news)
        
        # Remove duplicates based on URL
        seen_urls = set()
        unique_news = []
        for article in all_news:
            url = article.get('url', '')
            if url and url not in seen_urls:
                seen_urls.add(url)
                unique_news.append(article)
        
        return unique_news
    
    def get_sector_news(self, sector_tickers: List[str], limit: int = 10) -> List[Dict]:
        """Get aggregated news for a sector"""
        all_news = []
        
        for ticker in sector_tickers:
            try:
                # CHANGE: Use fallback logic
                news, _ = self.news_api.fetch_news_sentiment_with_fallback(ticker)
                all_news.extend(news)
            except Exception as e:
                st.warning(f"Failed to fetch news for {ticker}: {e}")
                continue
        
        # Get top news across the sector
        return self.processor.get_top_news(all_news, limit)

# Utility functions for backward compatibility
@st.cache_data(ttl=CACHE_CONFIG['news_ttl'])
def fetch_news_sentiment(ticker: str, use_fallback: bool = True) -> Tuple[List[Dict], List[Dict]]:
    """
    Backward compatible function for existing code
    Uses Alpha Vantage as primary source, prioritizing sentiment-enabled APIs (EODHD, Finnhub, FMP)
    """
    news_api = NewsAPI()
    # CHANGE: Use the new fallback logic
    return news_api.fetch_news_sentiment_with_fallback(ticker)

def get_news_summary(ticker: str, use_sentiment: bool = True) -> Dict:
    """Get a comprehensive news summary for a ticker, optionally including sentiment"""
    news_api = NewsAPI()
    processor = NewsProcessor()
    # CHANGE: Use fallback logic and sentiment toggle
    if use_sentiment:
        news, sentiment = news_api.fetch_news_sentiment_with_fallback(ticker)
    else:
        news, sentiment = news_api.fetch_news_sentiment_with_fallback(ticker)
        sentiment = []  # Ignore sentiment if toggle is off
    # Handle missing news/sentiment gracefully in UI and model
    validation = validate_news_data(news, sentiment)
    if not validation['has_news']:
        st.warning(f"No news articles found for {ticker}. Results may be incomplete.")
    if use_sentiment and not validation['has_sentiment']:
        # Only show message if we truly have no sentiment (not even basic analysis)
        if len(sentiment) == 0:
            st.info(f"No sentiment data available for {ticker}. Sentiment scores will be set to default values.")
        else:
            st.info(f"Using basic sentiment analysis for {ticker} (API sentiment not available on free tier).")
    if not use_sentiment:
        st.info("News sentiment factor is disabled. Sentiment scores will be set to default values.")
    # Filter recent news
    recent_news = processor.filter_news_by_time(news, NEWS_CONFIG['time_window_hours'])
    # Get sentiment summary
    sentiment_summary = processor.calculate_sentiment_summary(sentiment)
    # Get top articles
    top_news = processor.get_top_news(recent_news, 3)
    return {
        'ticker': ticker,
        'total_articles': len(news),
        'recent_articles': len(recent_news),
        'top_articles': top_news,
        'sentiment_summary': sentiment_summary,
        'last_updated': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'data_quality': validation
    }

def search_market_news(keywords: List[str], max_articles: int = 20) -> List[Dict]:
    """Search for market-wide news by keywords"""
    search_api = NewsSearchAPI()
    # Common market tickers to search
    market_tickers = ['SPY', 'QQQ', 'IWM', 'VTI', 'AAPL', 'MSFT', 'GOOGL', 'AMZN', 'TSLA']
    return search_api.search_news_by_keywords(keywords, market_tickers[:5])  # Limit to avoid rate limits

def get_trending_news(limit: int = 10) -> List[Dict]:
    """Get trending news from major market movers"""
    news_api = NewsAPI()
    processor = NewsProcessor()
    # Major tickers that often have news
    major_tickers = ['AAPL', 'TSLA', 'NVDA', 'MSFT', 'GOOGL']
    all_news = []
    for ticker in major_tickers:
        try:
            # CHANGE: Use fallback logic
            news, _ = news_api.fetch_news_sentiment_with_fallback(ticker)
            all_news.extend(news)
        except Exception:
            continue
    return processor.get_top_news(all_news, limit)

class NewsAnalyzer:
    """Advanced news analysis and insights"""
    
    @staticmethod
    def analyze_sentiment_trend(ticker: str, days_back: int = 7, use_sentiment: bool = True) -> Dict:
        """Analyze sentiment trend over time (if historical data available)"""
        news_api = NewsAPI()
        processor = NewsProcessor()
        if use_sentiment:
            _, sentiment = news_api.fetch_news_sentiment_with_fallback(ticker)
            if not sentiment:
                st.info(f"No sentiment data available for {ticker}. Trend analysis will use default values.")
            return processor.calculate_sentiment_summary(sentiment)
        else:
            st.info("News sentiment factor is disabled. Using default values.")
            return processor.calculate_sentiment_summary([])
    
    @staticmethod
    def get_news_impact_score(ticker: str, use_sentiment: bool = True) -> float:
        """Calculate a news impact score based on volume and sentiment"""
        news_api = NewsAPI()
        processor = NewsProcessor()
        if use_sentiment:
            news, sentiment = news_api.fetch_news_sentiment_with_fallback(ticker)
            if not news and not sentiment:
                st.warning(f"No news or sentiment data found for {ticker}. Impact score will be zero.")
                return 0.0
            volume_score = min(len(news) / 10.0, 1.0)  # Normalize to 0-1
            if sentiment:
                sentiment_summary = processor.calculate_sentiment_summary(sentiment)
                sentiment_score = abs(sentiment_summary['overall_score'])  # Absolute strength
            else:
                sentiment_score = 0.0
            impact_score = (volume_score + sentiment_score) / 2.0
            return min(impact_score, 1.0)  # Cap at 1.0
        else:
            st.info("News sentiment factor is disabled. Impact score will be zero.")
            return 0.0

def validate_news_data(news: List[Dict], sentiment: List[Dict]) -> Dict[str, bool]:
    """Validate news and sentiment data quality"""
    validation = {
        'has_news': len(news) > 0,
        'has_sentiment': len(sentiment) > 0,
        'news_has_titles': all('title' in article for article in news),
        'news_has_urls': all('url' in article for article in news),
        'sentiment_has_scores': all('score' in s for s in sentiment)
    }
    
    validation['overall_quality'] = all(validation.values())
    
    return validation

def debug_news_api(ticker: str = "AAPL"):
    """Debug utility to print news and sentiment for a ticker."""
    # CHANGE: Use fallback logic
    news, sentiment = fetch_news_sentiment_with_fallback(ticker)
    # News and sentiment data fetched successfully

def fetch_news_sentiment_with_fallback(ticker: str) -> Tuple[List[Dict], List[Dict]]:
    """
    Utility function to fetch news and sentiment with smart fallback logic (Alpha Vantage → EODHD → Finnhub → FMP)
    Prioritizes APIs that provide sentiment data
    """
    news_api = NewsAPI()
    return news_api.fetch_news_sentiment_with_fallback(ticker)


