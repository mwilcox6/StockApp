import requests
import pandas as pd
import streamlit as st
from datetime import datetime, timedelta
import json

# Alpha Vantage API Integration - Fallback Functions
# Add your Alpha Vantage API key to Streamlit secrets as: alpha_vantage_api_key

class AlphaVantageAPI:
    def __init__(self, api_key=None):
        self.api_key = api_key or st.secrets.get("alpha_vantage_api_key", "")
        self.base_url = "https://www.alphavantage.co/query"
        
    def _make_request(self, params):
        """Make API request with error handling"""
        try:
            params['apikey'] = self.api_key
            response = requests.get(self.base_url, params=params, timeout=10)
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            st.warning(f"Alpha Vantage API request failed: {e}")
            return None

    # Stock Data Functions (Alternative to Yahoo Finance)
    def get_daily_stock_data(self, symbol, outputsize='compact'):
        """
        Get daily stock data - Alternative to yfinance
        outputsize: 'compact' (last 100 days) or 'full' (20+ years)
        """
        params = {
            'function': 'TIME_SERIES_DAILY_ADJUSTED',
            'symbol': symbol,
            'outputsize': outputsize
        }
        
        data = self._make_request(params)
        if not data or 'Time Series (Daily)' not in data:
            return None
            
        # Convert to DataFrame similar to yfinance format
        time_series = data['Time Series (Daily)']
        df = pd.DataFrame.from_dict(time_series, orient='index')
        
        # Rename columns to match yfinance format
        df.columns = ['Open', 'High', 'Low', 'Close', 'Adj Close', 'Volume', 'Dividend', 'Split']
        df.index = pd.to_datetime(df.index)
        df = df.sort_index()
        
        # Convert to numeric
        for col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')
            
        return df
    
    def get_intraday_stock_data(self, symbol, interval='5min'):
        """
        Get intraday stock data
        interval: 1min, 5min, 15min, 30min, 60min
        """
        params = {
            'function': 'TIME_SERIES_INTRADAY',
            'symbol': symbol,
            'interval': interval,
            'outputsize': 'compact'
        }
        
        data = self._make_request(params)
        if not data or f'Time Series ({interval})' not in data:
            return None
            
        time_series = data[f'Time Series ({interval})']
        df = pd.DataFrame.from_dict(time_series, orient='index')
        
        df.columns = ['Open', 'High', 'Low', 'Close', 'Volume']
        df.index = pd.to_datetime(df.index)
        df = df.sort_index()
        
        for col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')
            
        return df
    
    def get_quote(self, symbol):
        """Get real-time quote for a symbol"""
        params = {
            'function': 'GLOBAL_QUOTE',
            'symbol': symbol
        }
        
        data = self._make_request(params)
        if not data or 'Global Quote' not in data:
            return None
            
        quote = data['Global Quote']
        return {
            'symbol': quote.get('01. symbol'),
            'price': float(quote.get('05. price', 0)),
            'change': float(quote.get('09. change', 0)),
            'change_percent': quote.get('10. change percent', '0%').replace('%', ''),
            'volume': int(quote.get('06. volume', 0)),
            'latest_trading_day': quote.get('07. latest trading day')
        }
    
    # Technical Indicators (Enhancement to existing indicators)
    def get_technical_indicator(self, symbol, indicator, interval='daily', time_period=20, **kwargs):
        """
        Get technical indicators - Enhancement to existing TA library
        Available indicators: SMA, EMA, RSI, MACD, BBANDS, ATR, STOCH, etc.
        """
        params = {
            'function': indicator,
            'symbol': symbol,
            'interval': interval,
            'time_period': time_period,
            'series_type': 'close'
        }
        
        # Add additional parameters
        params.update(kwargs)
        
        data = self._make_request(params)
        if not data:
            return None
            
        # Find the technical analysis key (varies by indicator)
        ta_key = None
        for key in data.keys():
            if 'Technical Analysis' in key:
                ta_key = key
                break
                
        if not ta_key:
            return None
            
        df = pd.DataFrame.from_dict(data[ta_key], orient='index')
        df.index = pd.to_datetime(df.index)
        df = df.sort_index()
        
        for col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')
            
        return df
    
    # News & Sentiment (Alternative to EODHD)
    def get_news_sentiment(self, tickers, topics=None, time_from=None, time_to=None, limit=50):
        """
        Get news and sentiment - Alternative to EODHD news API
        """
        params = {
            'function': 'NEWS_SENTIMENT',
            'tickers': tickers if isinstance(tickers, str) else ','.join(tickers),
            'limit': limit
        }
        
        if topics:
            params['topics'] = topics
        if time_from:
            params['time_from'] = time_from
        if time_to:
            params['time_to'] = time_to
            
        data = self._make_request(params)
        if not data or 'feed' not in data:
            return None
            
        return {
            'news': data['feed'],
            'sentiment_score_definition': data.get('sentiment_score_definition', ''),
            'relevance_score_definition': data.get('relevance_score_definition', '')
        }
    
    # Crypto Data (Alternative to CoinGecko)
    def get_crypto_daily(self, symbol, market='USD'):
        """
        Get daily crypto data - Alternative to CoinGecko
        """
        params = {
            'function': 'DIGITAL_CURRENCY_DAILY',
            'symbol': symbol,
            'market': market
        }
        
        data = self._make_request(params)
        if not data or f'Time Series (Digital Currency Daily)' not in data:
            return None
            
        time_series = data['Time Series (Digital Currency Daily)']
        df = pd.DataFrame.from_dict(time_series, orient='index')
        
        # Rename columns for consistency
        df.columns = [col.split(' ')[0] for col in df.columns]  # Remove (USD) suffixes
        df.index = pd.to_datetime(df.index)
        df = df.sort_index()
        
        for col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')
            
        return df
    
    def get_crypto_intraday(self, symbol, market='USD', interval='5min'):
        """Get intraday crypto data"""
        params = {
            'function': 'CRYPTO_INTRADAY',
            'symbol': symbol,
            'market': market,
            'interval': interval
        }
        
        data = self._make_request(params)
        if not data:
            return None
            
        # Find the time series key
        ts_key = None
        for key in data.keys():
            if 'Time Series' in key:
                ts_key = key
                break
                
        if not ts_key:
            return None
            
        time_series = data[ts_key]
        df = pd.DataFrame.from_dict(time_series, orient='index')
        df.index = pd.to_datetime(df.index)
        df = df.sort_index()
        
        for col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')
            
        return df
    
    # Economic Indicators
    def get_economic_indicator(self, indicator, interval='monthly'):
        """
        Get economic indicators like GDP, CPI, unemployment, etc.
        Available indicators: REAL_GDP, CPI, INFLATION, UNEMPLOYMENT, etc.
        """
        params = {
            'function': indicator,
            'interval': interval
        }
        
        data = self._make_request(params)
        if not data or 'data' not in data:
            return None
            
        df = pd.DataFrame(data['data'])
        if 'date' in df.columns:
            df['date'] = pd.to_datetime(df['date'])
            df.set_index('date', inplace=True)
            
        return df
    
    # Company Fundamentals
    def get_company_overview(self, symbol):
        """Get company fundamental data"""
        params = {
            'function': 'OVERVIEW',
            'symbol': symbol
        }
        
        return self._make_request(params)
    
    def get_earnings(self, symbol):
        """Get earnings data"""
        params = {
            'function': 'EARNINGS',
            'symbol': symbol
        }
        
        return self._make_request(params)

# Fallback Functions for Integration with Existing Code

@st.cache_data
def load_and_process_data_av_fallback(ticker, start_date, end_date):
    """
    Fallback function for load_and_process_data using Alpha Vantage
    Use this if Yahoo Finance fails
    """
    av = AlphaVantageAPI()
    
    # Try to get data from Alpha Vantage
    df = av.get_daily_stock_data(ticker, outputsize='full')
    
    if df is None:
        return None
        
    # Filter by date range
    df = df[(df.index >= pd.to_datetime(start_date)) & (df.index <= pd.to_datetime(end_date))]
    
    # Add technical indicators (similar to original function)
    if len(df) >= 50:
        df['50_MA'] = df['Close'].rolling(window=50).mean()
    if len(df) >= 200:
        df['200_MA'] = df['Close'].rolling(window=200).mean()
        
    # Use Alpha Vantage technical indicators for more accurate calculations
    try:
        rsi_data = av.get_technical_indicator(ticker, 'RSI', time_period=14)
        if rsi_data is not None and len(rsi_data) > 0:
            # Align with main df
            df = df.join(rsi_data.rename(columns={rsi_data.columns[0]: 'RSI'}), how='left')
        
        macd_data = av.get_technical_indicator(ticker, 'MACD')
        if macd_data is not None and len(macd_data) > 0:
            df = df.join(macd_data.rename(columns={
                'MACD': 'MACD',
                'MACD_Signal': 'MACD_Signal'
            }), how='left')
            
        atr_data = av.get_technical_indicator(ticker, 'ATR', time_period=14)
        if atr_data is not None and len(atr_data) > 0:
            df = df.join(atr_data.rename(columns={atr_data.columns[0]: 'ATR'}), how='left')
            
    except Exception as e:
        st.warning(f"Could not fetch Alpha Vantage technical indicators: {e}")
    
    # Calculate volume indicators if volume data available
    if 'Volume' in df.columns:
        df['Volume_Avg10'] = df['Volume'].rolling(window=10).mean()
        df['Volume_Spike'] = df['Volume'] > (1.5 * df['Volume_Avg10'])
    
    return df.dropna()

def fetch_news_sentiment_av_fallback(ticker):
    """
    Fallback function for fetch_news_sentiment using Alpha Vantage
    Use this if EODHD API fails
    """
    av = AlphaVantageAPI()
    
    # Clean ticker for Alpha Vantage (remove .US suffix if present)
    clean_ticker = ticker.split("-")[0].upper()
    
    # Get news and sentiment
    news_data = av.get_news_sentiment(clean_ticker, limit=10)
    
    if not news_data:
        return [], []
    
    # Format news similar to EODHD format
    news = []
    sentiment = []
    
    for article in news_data['news']:
        news.append({
            'title': article.get('title', ''),
            'url': article.get('url', ''),
            'summary': article.get('summary', ''),
            'source': article.get('source', ''),
            'time_published': article.get('time_published', '')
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
                'sentiment': ticker_sentiment.get('sentiment_label', 'Neutral'),
                'score': ticker_sentiment.get('sentiment_score', '0.0')
            })
    
    return news, sentiment

def get_crypto_data_av_fallback(ticker, start_date, end_date):
    """
    Fallback function for crypto data using Alpha Vantage
    Use this if CoinGecko fails
    """
    av = AlphaVantageAPI()
    
    # Convert ticker format (e.g., BTC-USD -> BTC)
    crypto_symbol = ticker.replace('-USD', '').replace('-USDT', '')
    
    # Get crypto data
    df = av.get_crypto_daily(crypto_symbol, market='USD')
    
    if df is None:
        return None
        
    # Filter by date range
    df = df[(df.index >= pd.to_datetime(start_date)) & (df.index <= pd.to_datetime(end_date))]
    
    # Ensure Close column exists
    if 'close' in df.columns:
        df['Close'] = df['close']
    elif '4b. close (USD)' in df.columns:
        df['Close'] = df['4b. close (USD)']
    
    return df[['Close']] if 'Close' in df.columns else None

# Enhanced functions that try primary API first, then fallback to Alpha Vantage
def load_and_process_data_enhanced(ticker, start_date, end_date):
    """
    Enhanced function that tries Yahoo Finance first, then Alpha Vantage
    """
    try:
        # First try the original Yahoo Finance method
        from your_original_file import load_and_process_data  # Replace with actual import
        df = load_and_process_data(ticker, start_date, end_date)
        
        if df is not None and not df.empty:
            return df
            
    except Exception as e:
        st.info(f"Yahoo Finance failed for {ticker}, trying Alpha Vantage fallback...")
    
    # Fallback to Alpha Vantage
    return load_and_process_data_av_fallback(ticker, start_date, end_date)

def fetch_news_sentiment_enhanced(ticker):
    """
    Enhanced function that tries EODHD first, then Alpha Vantage
    """
    try:
        # First try the original EODHD method
        from your_original_file import fetch_news_sentiment  # Replace with actual import
        news, sentiment = fetch_news_sentiment(ticker)
        
        if news or sentiment:
            return news, sentiment
            
    except Exception as e:
        st.info(f"EODHD news failed for {ticker}, trying Alpha Vantage fallback...")
    
    # Fallback to Alpha Vantage
    return fetch_news_sentiment_av_fallback(ticker)

# Testing function
def test_alpha_vantage_integration():
    """Test Alpha Vantage integration"""
    av = AlphaVantageAPI()
    
    st.subheader("🧪 Alpha Vantage API Test")
    
    test_symbol = st.selectbox("Select test symbol", ['AAPL', 'MSFT', 'GOOGL', 'TSLA'])
    
    if st.button("Test Alpha Vantage APIs"):
        with st.spinner("Testing Alpha Vantage APIs..."):
            
            # Test quote
            quote = av.get_quote(test_symbol)
            if quote:
                st.success(f"✅ Quote API works - Current price: ${quote['price']}")
            else:
                st.error("❌ Quote API failed")
            
            # Test daily data
            daily_data = av.get_daily_stock_data(test_symbol, outputsize='compact')
            if daily_data is not None:
                st.success(f"✅ Daily data API works - Got {len(daily_data)} days of data")
                st.dataframe(daily_data.tail())
            else:
                st.error("❌ Daily data API failed")
            
            # Test news
            news_data = av.get_news_sentiment(test_symbol, limit=5)
            if news_data:
                st.success(f"✅ News API works - Got {len(news_data['news'])} articles")
                for article in news_data['news'][:2]:  # Show first 2
                    st.write(f"- {article.get('title', 'No title')}")
            else:
                st.error("❌ News API failed")
            
            # Test technical indicator
            rsi_data = av.get_technical_indicator(test_symbol, 'RSI')
            if rsi_data is not None:
                st.success(f"✅ Technical indicators work - RSI data available")
            else:
                st.error("❌ Technical indicators failed")

if __name__ == "__main__":
    # Add this to your main app to test
    test_alpha_vantage_integration()
