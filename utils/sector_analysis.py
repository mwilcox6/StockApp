"""
Sector Analysis Module
Advanced sector and industry analysis for investment insights
"""

import streamlit as st
import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Optional
from datetime import datetime, timedelta
import requests

from .constants import SP500_SECTORS, CRYPTO_CATEGORIES, CACHE_CONFIG
from .data_fetcher import DataFetcher, MarketDataFetcher
from .recommender import StockRecommender
from .news_api import NewsAPI, NewsSearchAPI

class SectorPerformanceAnalyzer:
    """Analyze sector performance and trends"""
    
    def __init__(self):
        self.data_fetcher = DataFetcher()
        self.market_fetcher = MarketDataFetcher()
        self.recommender = StockRecommender()
        self.news_api = NewsSearchAPI()
    
    @st.cache_data(ttl=CACHE_CONFIG['data_ttl'])
    def analyze_all_sectors(_self) -> Dict[str, Dict]:
        """Comprehensive analysis of all S&P 500 sectors"""
        
        sp500_df = _self.market_fetcher.get_sp500_tickers()
        if sp500_df.empty:
            return {}
        
        sector_analysis = {}
        
        for sector in SP500_SECTORS:
            try:
                analysis = _self.analyze_sector_detailed(sector, sp500_df)
                sector_analysis[sector] = analysis
            except Exception as e:
                st.warning(f"Failed to analyze sector {sector}: {e}")
                sector_analysis[sector] = {
                    'status': 'error',
                    'error_message': str(e)
                }
        
        return sector_analysis
    
    def analyze_sector_detailed(self, sector: str, sp500_df: Optional[pd.DataFrame] = None) -> Dict:
        """Detailed analysis of a single sector"""
        
        if sp500_df is None:
            sp500_df = self.market_fetcher.get_sp500_tickers()
        
        sector_stocks = sp500_df[sp500_df['GICS Sector'] == sector]
        
        if sector_stocks.empty:
            return {'status': 'no_data', 'message': f'No stocks found for sector {sector}'}
        
        # Get representative stocks (top 5-10 by market cap if available, otherwise first 5)
        tickers = sector_stocks['Symbol'].tolist()[:5]
        
        # Performance Analysis
        performance_data = self._analyze_sector_performance(tickers)
        
        # Recommendation Analysis
        recommendations = self.recommender.generate_recommendations(tickers)
        recommendation_summary = self._summarize_recommendations(recommendations)
        
        # News Analysis
        news_summary = self._analyze_sector_news(sector, tickers[:3])  # Limit for API calls
        
        # Technical Analysis
        technical_summary = self._analyze_sector_technicals(tickers[:3])
        
        return {
            'status': 'success',
            'sector_name': sector,
            'companies_analyzed': len(tickers),
            'representative_tickers': tickers,
            'performance': performance_data,
            'recommendations': recommendation_summary,
            'news_sentiment': news_summary,
            'technical_indicators': technical_summary,
            'overall_score': self._calculate_sector_score(performance_data, recommendation_summary, news_summary),
            'last_updated': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
    
    def _analyze_sector_performance(self, tickers: List[str]) -> Dict:
        """Analyze recent performance of sector stocks"""
        
        performance_metrics = {
            '1d_returns': [],
            '1w_returns': [],
            '1m_returns': [],
            'volatility': [],
            'current_prices': []
        }
        
        successful_analyses = 0
        
        for ticker in tickers:
            try:
                # Get recent data
                end_date = datetime.now().date()
                start_date = end_date - timedelta(days=60)
                
                df = self.data_fetcher.load_and_process_data(ticker, start_date, end_date, use_fallback=False)
                
                if df is None or df.empty or len(df) < 20:
                    continue
                
                # Calculate returns
                current_price = df['Close'].iloc[-1]
                day_ago_price = df['Close'].iloc[-2] if len(df) > 1 else current_price
                week_ago_price = df['Close'].iloc[-min(7, len(df)-1)] if len(df) > 7 else current_price
                month_ago_price = df['Close'].iloc[-min(30, len(df)-1)] if len(df) > 30 else current_price
                
                performance_metrics['1d_returns'].append((current_price / day_ago_price - 1) * 100)
                performance_metrics['1w_returns'].append((current_price / week_ago_price - 1) * 100)
                performance_metrics['1m_returns'].append((current_price / month_ago_price - 1) * 100)
                performance_metrics['volatility'].append(df['Close'].pct_change().std() * 100)
                performance_metrics['current_prices'].append(current_price)
                
                successful_analyses += 1
                
            except Exception as e:
                continue
        
        if successful_analyses == 0:
            return {'status': 'no_data', 'message': 'Could not analyze any stocks in sector'}
        
        # Calculate sector averages
        return {
            'avg_1d_return': np.mean(performance_metrics['1d_returns']),
            'avg_1w_return': np.mean(performance_metrics['1w_returns']),
            'avg_1m_return': np.mean(performance_metrics['1m_returns']),
            'avg_volatility': np.mean(performance_metrics['volatility']),
            'stocks_analyzed': successful_analyses,
            'performance_consistency': np.std(performance_metrics['1w_returns']),  # Lower is more consistent
            'trend_direction': 'positive' if np.mean(performance_metrics['1w_returns']) > 0 else 'negative'
        }
    
    def _summarize_recommendations(self, recommendations: List[Dict]) -> Dict:
        """Summarize ML model recommendations for the sector"""
        
        if not recommendations:
            return {'status': 'no_data'}
        
        buy_count = sum(1 for r in recommendations if r.get('decision') == 'Buy')
        sell_count = sum(1 for r in recommendations if r.get('decision') == 'Sell')
        hold_count = sum(1 for r in recommendations if r.get('decision') == 'Hold')
        error_count = sum(1 for r in recommendations if r.get('decision') in ['Error', 'Insufficient Data'])
        
        total_valid = buy_count + sell_count + hold_count
        
        if total_valid == 0:
            return {'status': 'insufficient_data'}
        
        return {
            'buy_signals': buy_count,
            'sell_signals': sell_count,
            'hold_signals': hold_count,
            'error_count': error_count,
            'buy_percentage': (buy_count / total_valid) * 100,
            'sell_percentage': (sell_count / total_valid) * 100,
            'sentiment': self._determine_sector_sentiment(buy_count, sell_count, hold_count),
            'confidence': max(buy_count, sell_count, hold_count) / total_valid * 100
        }
    
    def _analyze_sector_news(self, sector: str, tickers: List[str]) -> Dict:
        """Analyze news sentiment for the sector using enhanced news system with Finnhub fallback"""
        
        try:
            # Get enhanced news with sentiment from multiple sources (Alpha Vantage → EODHD → Finnhub → FMP)
            all_news = []
            all_sentiment = []
            
            # Collect news and sentiment from multiple tickers in the sector
            enhanced_news_api = NewsAPI()
            for ticker in tickers[:5]:  # Limit to prevent excessive API calls
                try:
                    news, sentiment = enhanced_news_api.fetch_news_sentiment_with_fallback(ticker)
                    if news:
                        all_news.extend(news[:3])  # Top 3 articles per ticker
                    if sentiment:
                        all_sentiment.extend(sentiment[:3])  # Corresponding sentiment data
                except Exception as e:
                    st.warning(f"Failed to fetch news for {ticker}: {e}")
                    continue
            
            if not all_news:
                return {'status': 'no_news', 'message': 'No recent news found for sector'}
            
            # Use sentiment scores from our enhanced system (includes client-side analysis for free tier APIs)
            sentiment_scores = []
            
            for i, article in enumerate(all_news):
                # Try to get sentiment from the enhanced system first
                if i < len(all_sentiment) and 'score' in all_sentiment[i]:
                    sentiment_scores.append(all_sentiment[i]['score'])
                elif 'overall_sentiment_score' in article:
                    sentiment_scores.append(article['overall_sentiment_score'])
                else:
                    # Fallback to basic keyword analysis if no sentiment available
                    title = article.get('title', '').lower()
                    summary = article.get('summary', '').lower()
                    text = f"{title} {summary}"
                    
                    positive_keywords = ['growth', 'profit', 'gain', 'rise', 'increase', 'bullish', 'strong', 'beat', 'exceed', 'outperform', 'surge', 'rally']
                    negative_keywords = ['loss', 'decline', 'fall', 'drop', 'bearish', 'weak', 'miss', 'below', 'cut', 'underperform', 'crash', 'plunge', 'warning']
                    
                    positive_count = sum(1 for keyword in positive_keywords if keyword in text)
                    negative_count = sum(1 for keyword in negative_keywords if keyword in text)
                    
                    if positive_count > negative_count:
                        sentiment_scores.append(0.5)  # Positive
                    elif negative_count > positive_count:
                        sentiment_scores.append(-0.5)  # Negative
                    else:
                        sentiment_scores.append(0.0)  # Neutral
            
            # Calculate enhanced sentiment metrics
            avg_sentiment = np.mean(sentiment_scores) if sentiment_scores else 0.0
            positive_articles = sum(1 for s in sentiment_scores if s > 0.1)
            negative_articles = sum(1 for s in sentiment_scores if s < -0.1)
            neutral_articles = len(sentiment_scores) - positive_articles - negative_articles
            
            return {
                'status': 'success',
                'articles_analyzed': len(all_news),
                'average_sentiment': avg_sentiment,
                'positive_articles': positive_articles,
                'negative_articles': negative_articles,
                'neutral_articles': neutral_articles,
                'sentiment_label': 'Positive' if avg_sentiment > 0.1 else 'Negative' if avg_sentiment < -0.1 else 'Neutral',
                'top_articles': all_news[:5],  # Top 5 articles for display
                'data_source': 'Enhanced Analysis with Finnhub Fallback'
            }
            
        except Exception as e:
            return {'status': 'error', 'message': f'Enhanced news analysis failed: {str(e)}'}
    
    def _analyze_sector_technicals(self, tickers: List[str]) -> Dict:
        """Analyze technical indicators across the sector"""
        
        technical_data = {
            'rsi_values': [],
            'macd_signals': [],
            'ma50_vs_ma200': [],
            'volume_trends': []
        }
        
        successful_analyses = 0
        
        for ticker in tickers:
            try:
                end_date = datetime.now().date()
                start_date = end_date - timedelta(days=90)
                
                df = self.data_fetcher.load_and_process_data(ticker, start_date, end_date, use_fallback=False)
                
                if df is None or df.empty or len(df) < 50:
                    continue
                
                # RSI analysis
                if 'RSI' in df.columns:
                    latest_rsi = df['RSI'].iloc[-1]
                    technical_data['rsi_values'].append(latest_rsi)
                
                # MACD analysis
                if 'MACD' in df.columns and 'MACD_Signal' in df.columns:
                    latest_macd = df['MACD'].iloc[-1]
                    latest_signal = df['MACD_Signal'].iloc[-1]
                    technical_data['macd_signals'].append(1 if latest_macd > latest_signal else 0)
                
                # Moving Average analysis
                if '50_MA' in df.columns and '200_MA' in df.columns:
                    ma50 = df['50_MA'].iloc[-1]
                    ma200 = df['200_MA'].iloc[-1]
                    technical_data['ma50_vs_ma200'].append(1 if ma50 > ma200 else 0)
                
                # Volume trend
                if 'Volume' in df.columns and len(df) > 20:
                    recent_volume = df['Volume'].iloc[-10:].mean()
                    older_volume = df['Volume'].iloc[-30:-10].mean()
                    technical_data['volume_trends'].append(1 if recent_volume > older_volume else 0)
                
                successful_analyses += 1
                
            except Exception:
                continue
        
        if successful_analyses == 0:
            return {'status': 'insufficient_data'}
        
        # Calculate sector technical summary
        avg_rsi = np.mean(technical_data['rsi_values']) if technical_data['rsi_values'] else 50
        bullish_macd_pct = (sum(technical_data['macd_signals']) / len(technical_data['macd_signals']) * 100) if technical_data['macd_signals'] else 0
        bullish_ma_pct = (sum(technical_data['ma50_vs_ma200']) / len(technical_data['ma50_vs_ma200']) * 100) if technical_data['ma50_vs_ma200'] else 0
        increasing_volume_pct = (sum(technical_data['volume_trends']) / len(technical_data['volume_trends']) * 100) if technical_data['volume_trends'] else 0
        
        return {
            'average_rsi': avg_rsi,
            'rsi_signal': 'Overbought' if avg_rsi > 70 else 'Oversold' if avg_rsi < 30 else 'Neutral',
            'bullish_macd_percentage': bullish_macd_pct,
            'bullish_ma_percentage': bullish_ma_pct,
            'increasing_volume_percentage': increasing_volume_pct,
            'overall_technical_score': (bullish_macd_pct + bullish_ma_pct + increasing_volume_pct) / 3,
            'stocks_analyzed': successful_analyses
        }
    
    def _determine_sector_sentiment(self, buy_count: int, sell_count: int, hold_count: int) -> str:
        """Determine overall sector sentiment from recommendations"""
        total = buy_count + sell_count + hold_count
        if total == 0:
            return 'Unknown'
        
        buy_pct = buy_count / total
        sell_pct = sell_count / total
        
        if buy_pct > 0.6:
            return 'Strong Buy'
        elif buy_pct > 0.4:
            return 'Buy'
        elif sell_pct > 0.6:
            return 'Strong Sell'
        elif sell_pct > 0.4:
            return 'Sell'
        else:
            return 'Hold'
    
    def _calculate_sector_score(self, performance: Dict, recommendations: Dict, news: Dict) -> float:
        """Calculate overall sector score (0-100)"""
        
        score = 50  # Neutral starting point
        
        # Performance component (30% weight)
        if performance.get('status') != 'no_data':
            perf_score = 0
            if 'avg_1w_return' in performance:
                # Scale weekly return to score component
                weekly_return = performance['avg_1w_return']
                perf_score = max(0, min(30, 15 + weekly_return * 2))  # -15% to +15% maps to 0-30
            score = score - 15 + perf_score  # Remove neutral component, add performance
        
        # Recommendations component (40% weight)  
        if recommendations.get('status') not in ['no_data', 'insufficient_data']:
            rec_score = 0
            if 'buy_percentage' in recommendations:
                buy_pct = recommendations['buy_percentage']
                rec_score = buy_pct * 0.4  # 0-40 points
            score = score - 20 + rec_score  # Remove neutral component, add recommendations
        
        # News sentiment component (30% weight)
        if news.get('status') not in ['no_news', 'error']:
            news_score = 15  # Neutral
            if 'average_sentiment' in news:
                sentiment = news['average_sentiment']
                news_score = 15 + sentiment * 15  # -1 to +1 maps to 0-30
            score = score - 15 + news_score  # Remove neutral component, add news
        
        return max(0, min(100, score))

class CryptoSectorAnalyzer:
    """Analyze cryptocurrency sectors and categories using yfinance and enhanced news system"""
    
    def __init__(self):
        self.data_fetcher = DataFetcher()
        self.news_api = NewsAPI()  # Use enhanced NewsAPI directly
        self.news_search_api = NewsSearchAPI()  # Keep for compatibility
    
    @st.cache_data(ttl=CACHE_CONFIG['data_ttl'])
    def analyze_crypto_categories(_self) -> Dict[str, Dict]:
        """Analyze major crypto categories using yfinance data"""
        
        # yfinance compatible crypto symbols (with -USD suffix)
        # Using only the most reliable tokens confirmed to work on Yahoo Finance
        crypto_mapping = {
            'layer-1': ['BTC-USD', 'ETH-USD', 'ADA-USD', 'SOL-USD'],  # Most reliable layer-1 tokens
            'defi': ['UNI-USD', 'AAVE-USD', 'COMP-USD'],  # Core DeFi tokens with good yfinance data
            'smart-contracts': ['ETH-USD', 'BNB-USD', 'ADA-USD', 'MATIC-USD'],  # Well-established smart contract platforms
            'metaverse': ['MANA-USD', 'SAND-USD'],  # Top metaverse tokens available on yfinance
            'meme-tokens': ['DOGE-USD', 'SHIB-USD'],  # Most popular meme tokens
            'payment-tokens': ['XRP-USD', 'LTC-USD', 'BCH-USD'],  # Reliable payment-focused tokens
            'stablecoins': ['USDT-USD', 'USDC-USD']  # Major stablecoins for reference
        }
        
        category_analysis = {}
        
        for category, symbols in crypto_mapping.items():
            try:
                analysis = _self._analyze_crypto_category(category, symbols)
                category_analysis[category] = analysis
            except Exception as e:
                category_analysis[category] = {
                    'status': 'error',
                    'error_message': str(e)
                }
        
        return category_analysis
    
    def _analyze_crypto_category(self, category: str, symbols: List[str]) -> Dict:
        """Analyze a single crypto category using yfinance data"""
        
        performance_data = []
        
        for symbol in symbols:
            try:
                end_date = datetime.now().date()
                start_date = end_date - timedelta(days=30)
                
                # Use data fetcher with yfinance - suppress individual symbol errors
                df = self.data_fetcher.load_and_process_data(symbol, start_date, end_date, use_fallback=False, silent_errors=True)
                
                if df is None or df.empty or len(df) < 7:
                    # Silently skip symbols with insufficient data
                    continue
                
                # Validate data quality
                if 'Close' not in df.columns:
                    continue
                    
                # Ensure we have numeric data
                df['Close'] = pd.to_numeric(df['Close'], errors='coerce')
                df = df.dropna(subset=['Close'])
                
                if len(df) < 7:
                    continue
                
                # Calculate performance metrics
                current_price = float(df['Close'].iloc[-1])
                week_ago_price = float(df['Close'].iloc[-min(8, len(df))]) if len(df) >= 8 else float(df['Close'].iloc[0])
                month_ago_price = float(df['Close'].iloc[0]) if len(df) > 20 else week_ago_price
                
                # Validate price data
                if current_price <= 0 or week_ago_price <= 0 or month_ago_price <= 0:
                    continue
                
                weekly_return = (current_price / week_ago_price - 1) * 100 if week_ago_price > 0 else 0
                monthly_return = (current_price / month_ago_price - 1) * 100 if month_ago_price > 0 else 0
                volatility = df['Close'].pct_change().std() * 100 if len(df) > 1 else 0
                
                # Validate calculated metrics
                if pd.isna(weekly_return) or pd.isna(monthly_return) or pd.isna(volatility):
                    continue
                
                # Get volume if available
                volume = 0
                if 'Volume' in df.columns:
                    try:
                        vol_val = df['Volume'].iloc[-1]
                        volume = float(vol_val) if not pd.isna(vol_val) else 0
                    except:
                        volume = 0
                
                performance_data.append({
                    'symbol': symbol,
                    'weekly_return': weekly_return,
                    'monthly_return': monthly_return,
                    'volatility': volatility,
                    'current_price': current_price,
                    'volume': volume
                })
                
            except Exception as e:
                # Silently continue - don't log individual symbol failures
                continue
        
        if not performance_data:
            return {'status': 'no_data', 'message': f'No reliable data found for {category} tokens'}
        
        # Calculate category metrics
        avg_weekly_return = np.mean([p['weekly_return'] for p in performance_data])
        avg_monthly_return = np.mean([p['monthly_return'] for p in performance_data])
        avg_volatility = np.mean([p['volatility'] for p in performance_data])
        total_volume = sum([p['volume'] for p in performance_data])
        
        # Calculate performance score
        performance_score = self._calculate_crypto_score(avg_weekly_return, avg_monthly_return, avg_volatility)
        
        return {
            'status': 'success',
            'category_name': category,
            'coins_analyzed': len(performance_data),
            'total_symbols': len(symbols),  # Track how many symbols we attempted vs succeeded
            'success_rate': (len(performance_data) / len(symbols)) * 100,
            'avg_weekly_return': avg_weekly_return,
            'avg_monthly_return': avg_monthly_return,
            'avg_volatility': avg_volatility,
            'total_volume': total_volume,
            'performance_score': performance_score,
            'performance_data': performance_data,
            'top_performers': sorted(performance_data, key=lambda x: x['weekly_return'], reverse=True)[:3],
            'worst_performers': sorted(performance_data, key=lambda x: x['weekly_return'])[:2],
            'trend_direction': 'bullish' if avg_weekly_return > 5 else 'bearish' if avg_weekly_return < -5 else 'neutral',
            'risk_level': 'high' if avg_volatility > 15 else 'medium' if avg_volatility > 8 else 'low',
            'data_source': 'Yahoo Finance',
            'last_updated': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
    
    def _calculate_crypto_score(self, weekly_return: float, monthly_return: float, volatility: float) -> float:
        """Calculate overall performance score for crypto category"""
        
        # Base score from returns (0-60 points)
        return_score = max(0, min(60, (weekly_return * 0.7 + monthly_return * 0.3) + 30))
        
        # Volatility penalty (0-20 points, lower volatility is better for score)
        volatility_score = max(0, 20 - (volatility * 0.8))
        
        # Momentum bonus (0-20 points)
        momentum_score = 0
        if weekly_return > 0 and monthly_return > 0:
            momentum_score = min(20, abs(weekly_return) * 0.5)
        elif weekly_return > 0:
            momentum_score = min(15, abs(weekly_return) * 0.3)
        
        total_score = return_score + volatility_score + momentum_score
        return max(0, min(100, total_score))

# Utility functions
def get_sector_rankings() -> List[Tuple[str, float]]:
    """Get sectors ranked by overall score"""
    analyzer = SectorPerformanceAnalyzer()
    sector_analysis = analyzer.analyze_all_sectors()
    
    rankings = []
    for sector, data in sector_analysis.items():
        if data.get('status') == 'success':
            score = data.get('overall_score', 0)
            rankings.append((sector, score))
    
    return sorted(rankings, key=lambda x: x[1], reverse=True)

def get_top_sectors(limit: int = 5) -> List[Dict]:
    """Get top performing sectors"""
    rankings = get_sector_rankings()
    analyzer = SectorPerformanceAnalyzer()
    
    top_sectors = []
    for sector, score in rankings[:limit]:
        sector_data = analyzer.analyze_sector_detailed(sector)
        sector_data['rank_score'] = score
        top_sectors.append(sector_data)
    
    return top_sectors

def compare_sectors(sector1: str, sector2: str) -> Dict:
    """Compare two sectors side by side"""
    analyzer = SectorPerformanceAnalyzer()
    
    data1 = analyzer.analyze_sector_detailed(sector1)
    data2 = analyzer.analyze_sector_detailed(sector2)
    
    return {
        'sector1': data1,
        'sector2': data2,
        'comparison': {
            'performance_winner': sector1 if data1.get('overall_score', 0) > data2.get('overall_score', 0) else sector2,
            'score_difference': abs(data1.get('overall_score', 0) - data2.get('overall_score', 0)),
            'comparison_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
    }


