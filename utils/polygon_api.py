"""
Polygon.io API Integration for Intraday Data
Optimized for FREE tier (5 calls/min, 1,950/day)
"""

import requests
import pandas as pd
import streamlit as st
from datetime import datetime, timedelta
import time
from typing import Optional, Dict, List

class PolygonAPI:
    """Polygon.io API wrapper optimized for day trading"""
    
    def __init__(self):
        """Initialize with API key from secrets"""
        try:
            self.api_key = st.secrets.get("Polygon_api_key", None)
            if not self.api_key:
                st.warning("⚠️ Polygon API key not found in secrets.toml")
                self.api_key = None
        except Exception:
            self.api_key = None
        
        self.base_url = "https://api.polygon.io"
        self.rate_limit_delay = 12  # 5 calls/min = 12 seconds between calls
        self.last_call_time = 0
        
    def _rate_limit(self):
        """Enforce rate limiting for FREE tier (5 calls/min)"""
        if self.last_call_time:
            elapsed = time.time() - self.last_call_time
            if elapsed < self.rate_limit_delay:
                time.sleep(self.rate_limit_delay - elapsed)
        self.last_call_time = time.time()
    
    def is_available(self) -> bool:
        """Check if Polygon API is available"""
        return self.api_key is not None
    
    def get_intraday_bars(
        self, 
        ticker: str, 
        timespan: str = 'minute',
        multiplier: int = 5,
        limit: int = 78,  # 6.5 hours of 5-min bars
        retry: int = 2
    ) -> Optional[pd.DataFrame]:
        """
        Get intraday bars (5-minute default)
        
        Args:
            ticker: Stock symbol
            timespan: 'minute', 'hour', 'day'
            multiplier: 5 for 5-min bars, 1 for 1-min, etc.
            limit: Number of bars to fetch (78 = one trading day of 5-min)
            retry: Number of retries on failure
            
        Returns:
            DataFrame with OHLCV data or None
        """
        if not self.is_available():
            return None
        
        # Rate limit
        self._rate_limit()
        
        # Calculate date range (today)
        end_date = datetime.now()
        start_date = end_date - timedelta(days=1)  # Previous day to ensure we get data
        
        # Format dates for API
        from_date = start_date.strftime('%Y-%m-%d')
        to_date = end_date.strftime('%Y-%m-%d')
        
        # Build URL
        url = f"{self.base_url}/v2/aggs/ticker/{ticker}/range/{multiplier}/{timespan}/{from_date}/{to_date}"
        params = {
            'apiKey': self.api_key,
            'adjusted': 'true',
            'sort': 'asc',
            'limit': limit
        }
        
        try:
            response = requests.get(url, params=params, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                
                if data.get('status') == 'OK' and data.get('results'):
                    # Convert to DataFrame
                    df = pd.DataFrame(data['results'])
                    
                    # Rename columns to standard OHLCV format
                    df = df.rename(columns={
                        't': 'timestamp',
                        'o': 'open',
                        'h': 'high',
                        'l': 'low',
                        'c': 'close',
                        'v': 'volume',
                        'vw': 'vwap',
                        'n': 'transactions'
                    })
                    
                    # Convert timestamp to datetime
                    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
                    df.set_index('timestamp', inplace=True)
                    
                    # Keep only today's data (market hours)
                    today = datetime.now().date()
                    df = df[df.index.date == today]
                    
                    return df
                else:
                    # No data available
                    return None
                    
            elif response.status_code == 429:
                # Rate limited
                if retry > 0:
                    time.sleep(60)  # Wait 1 minute
                    return self.get_intraday_bars(ticker, timespan, multiplier, limit, retry-1)
                return None
            else:
                # Other error
                return None
                
        except Exception as e:
            # Silent error for production
            if retry > 0:
                return self.get_intraday_bars(ticker, timespan, multiplier, limit, retry-1)
            return None
    
    def get_live_quote(self, ticker: str) -> Optional[Dict]:
        """
        Get current live quote
        
        Args:
            ticker: Stock symbol
            
        Returns:
            Dict with price info or None
        """
        if not self.is_available():
            return None
        
        self._rate_limit()
        
        url = f"{self.base_url}/v2/aggs/ticker/{ticker}/prev"
        params = {'apiKey': self.api_key, 'adjusted': 'true'}
        
        try:
            response = requests.get(url, params=params, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if data.get('status') == 'OK' and data.get('results'):
                    result = data['results'][0]
                    return {
                        'ticker': ticker,
                        'open': result.get('o'),
                        'high': result.get('h'),
                        'low': result.get('l'),
                        'close': result.get('c'),
                        'volume': result.get('v'),
                        'vwap': result.get('vw'),
                        'timestamp': datetime.fromtimestamp(result.get('t', 0) / 1000)
                    }
            return None
            
        except Exception:
            return None
    
    def get_daily_open(self, ticker: str) -> Optional[float]:
        """Get today's opening price"""
        if not self.is_available():
            return None
        
        # Use previous day close as approximation for today's open
        quote = self.get_live_quote(ticker)
        return quote.get('open') if quote else None


# Global instance
polygon_api = PolygonAPI()


def get_intraday_data(ticker: str, interval: str = '5min') -> Optional[pd.DataFrame]:
    """
    Convenience function to get intraday data
    
    Args:
        ticker: Stock symbol
        interval: '1min', '5min', '15min', '30min', '60min'
        
    Returns:
        DataFrame with intraday bars or None
    """
    # Parse interval
    interval_map = {
        '1min': (1, 'minute', 390),  # Full trading day
        '5min': (5, 'minute', 78),   # Full trading day
        '15min': (15, 'minute', 26), # Full trading day
        '30min': (30, 'minute', 13), # Full trading day
        '60min': (60, 'minute', 7),  # Full trading day
    }
    
    if interval not in interval_map:
        interval = '5min'
    
    multiplier, timespan, limit = interval_map[interval]
    
    return polygon_api.get_intraday_bars(
        ticker=ticker,
        timespan=timespan,
        multiplier=multiplier,
        limit=limit
    )

