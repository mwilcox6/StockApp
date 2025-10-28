"""
Data Fetcher Module
Handles all data fetching from Yahoo Finance, Alpha Vantage, and CoinGecko
Includes technical indicator calculations and data processing
"""

import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import requests
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Tuple
import pytz
from ta.momentum import RSIIndicator
from ta.trend import MACD
from ta.volatility import AverageTrueRange, BollingerBands
from ta import momentum, trend, volume, volatility
from pycoingecko import CoinGeckoAPI

# Import constants and Alpha Vantage fallback
from .constants import (
    get_api_keys, TECHNICAL_INDICATORS, VOLUME_SETTINGS, 
    ERROR_MESSAGES, SUCCESS_MESSAGES, CACHE_CONFIG
)

# Import Polygon API for intraday data
try:
    from .polygon_api import polygon_api, get_intraday_data
    POLYGON_AVAILABLE = True
except ImportError:
    POLYGON_AVAILABLE = False

# Try to import Alpha Vantage fallback
try:
    import sys
    import os
    sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
    from alpha_vantage_fallback import (
        AlphaVantageAPI, 
        load_and_process_data_av_fallback,
        get_crypto_data_av_fallback
    )
    ALPHA_VANTAGE_AVAILABLE = True
except ImportError:
    ALPHA_VANTAGE_AVAILABLE = False

# Initialize CoinGecko API
cg = CoinGeckoAPI()

class DataFetcher:
    """Main data fetching class with fallback capabilities"""
    
    def __init__(self):
        self.api_keys = get_api_keys()
        self.alpha_vantage = AlphaVantageAPI(self.api_keys['alpha_vantage']) if ALPHA_VANTAGE_AVAILABLE else None
    
    @st.cache_data(ttl=CACHE_CONFIG['data_ttl'])
    def load_and_process_data(_self, ticker, start_date, end_date, use_fallback=True, silent_errors=False):
        """
        Enhanced data loading with Yahoo Finance + Alpha Vantage fallback
        Returns processed DataFrame with technical indicators
        """
        df = None
        
        # First, try Yahoo Finance
        try:
            is_crypto = ticker.endswith("-USD")
            if is_crypto:
                df = yf.download(ticker, start=start_date, end=end_date, interval='1d', progress=False)
            else:
                df = yf.download(ticker, start=start_date, end=end_date, auto_adjust=True, progress=False)
            
            if df is not None and isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)
                
            # Check if we got valid data
            if df is None or df.empty or len(df) < 5:
                if not silent_errors:
                    raise ValueError("Insufficient data from Yahoo Finance")
                else:
                    return None
                
        except Exception as e:
            if use_fallback and _self.alpha_vantage:
                if not silent_errors:
                    st.info(f"Yahoo Finance failed for {ticker}, trying Alpha Vantage fallback...")
                try:
                    df = load_and_process_data_av_fallback(ticker, start_date, end_date)
                    if df is not None and not df.empty:
                        if not silent_errors:
                            st.success(f"✅ Retrieved {len(df)} days of data from Alpha Vantage")
                        return df
                except Exception as av_error:
                    if not silent_errors:
                        st.error(f"Both Yahoo Finance and Alpha Vantage failed: YF({e}), AV({av_error})")
                    return None
            else:
                if not silent_errors:
                    st.error(f"Yahoo Finance error: {e}")
                return None
        
        # Process the data if we got it from Yahoo Finance
        if df is not None:
            return _self._add_technical_indicators(df)
        
        return None
    
    def get_intraday_data(self, ticker, interval='5min', use_polygon=True):
        """
        Get intraday data for day trading
        
        Args:
            ticker: Stock symbol
            interval: '1min', '5min', '15min', '30min', '60min'
            use_polygon: Try Polygon.io first (for premium picks)
            
        Returns:
            DataFrame with intraday OHLCV data or None
        """
        df = None
        
        # Try Polygon first (if available and requested)
        if use_polygon and POLYGON_AVAILABLE and polygon_api.is_available():
            try:
                df = get_intraday_data(ticker, interval)
                if df is not None and not df.empty:
                    # Add basic intraday indicators
                    return self._add_intraday_indicators(df)
            except Exception:
                pass  # Fall through to Yahoo fallback
        
        # Fallback to Yahoo Finance (less accurate but free)
        try:
            # Yahoo's intraday intervals: 1m, 2m, 5m, 15m, 30m, 60m, 90m
            interval_map = {
                '1min': '1m',
                '5min': '5m',
                '15min': '15m',
                '30min': '30m',
                '60min': '60m'
            }
            yf_interval = interval_map.get(interval, '5m')
            
            # Get last 7 days of intraday data (Yahoo limit)
            df = yf.download(
                ticker, 
                period='7d',
                interval=yf_interval,
                progress=False
            )
            
            if df is not None and not df.empty:
                # Filter to today only
                today = datetime.now().date()
                df = df[df.index.date == today]
                
                if not df.empty:
                    return self._add_intraday_indicators(df)
                    
        except Exception:
            pass
        
        return None
    
    def _add_intraday_indicators(self, df):
        """Add technical indicators for intraday data"""
        if df is None or df.empty or len(df) < 5:
            return df
        
        try:
            # Ensure we have the right column names (handle both formats)
            if 'close' in df.columns:
                # Polygon format (lowercase)
                df = df.rename(columns={
                    'open': 'Open',
                    'high': 'High', 
                    'low': 'Low',
                    'close': 'Close',
                    'volume': 'Volume'
                })
            
            # VWAP (already in Polygon data, calculate for Yahoo)
            if 'vwap' not in df.columns and 'VWAP' not in df.columns:
                df['VWAP'] = (df['Close'] * df['Volume']).cumsum() / df['Volume'].cumsum()
            elif 'vwap' in df.columns:
                df['VWAP'] = df['vwap']
            
            # RSI (9-period for intraday)
            if len(df) >= 14:
                df['RSI'] = RSIIndicator(df['Close'], window=9).rsi()
            
            # Simple Moving Average (20-period for intraday)
            if len(df) >= 20:
                df['SMA_20'] = df['Close'].rolling(window=20).mean()
            
            # Volume Average
            if 'Volume' in df.columns and len(df) >= 10:
                df['Volume_Avg'] = df['Volume'].rolling(window=10).mean()
                df['Volume_Ratio'] = df['Volume'] / df['Volume_Avg']
            
            return df
            
        except Exception:
            return df
    
    def _add_technical_indicators(self, df):
        """Add technical indicators to the DataFrame"""
        if df is None or df.empty:
            return df
            
        df = df.dropna()
        
        # Moving Averages
        ma_settings = TECHNICAL_INDICATORS['MOVING_AVERAGES']
        df['50_MA'] = df['Close'].rolling(window=ma_settings['short']).mean()
        df['200_MA'] = df['Close'].rolling(window=ma_settings['long']).mean()
        
        # RSI
        rsi_settings = TECHNICAL_INDICATORS['RSI']
        df['RSI'] = RSIIndicator(df['Close'], window=rsi_settings['period']).rsi()
        
        # ATR
        atr_settings = TECHNICAL_INDICATORS['ATR']
        df['ATR'] = AverageTrueRange(
            df['High'], df['Low'], df['Close'], 
            window=atr_settings['period']
        ).average_true_range()
        
        # Volume indicators
        if 'Volume' in df.columns:
            vol_settings = VOLUME_SETTINGS
            df['Volume_Avg10'] = df['Volume'].rolling(window=vol_settings['average_period']).mean()
            df['Volume_Spike'] = df['Volume'] > (vol_settings['spike_multiplier'] * df['Volume_Avg10'])
        
        # MACD
        macd_settings = TECHNICAL_INDICATORS['MACD']
        macd = MACD(
            df['Close'],
            window_slow=macd_settings['slow_period'],
            window_fast=macd_settings['fast_period'], 
            window_sign=macd_settings['signal_period']
        )
        df['MACD'] = macd.macd()
        df['MACD_Signal'] = macd.macd_signal()
        
        # Bollinger Bands
        if len(df) >= TECHNICAL_INDICATORS['BOLLINGER_BANDS']['period']:
            bb_settings = TECHNICAL_INDICATORS['BOLLINGER_BANDS']
            bb = BollingerBands(
                df['Close'],
                window=bb_settings['period'],
                window_dev=bb_settings['std_dev']
            )
            df['Bollinger_High'] = bb.bollinger_hband()
            df['Bollinger_Low'] = bb.bollinger_lband()
            df['Bollinger_Mid'] = bb.bollinger_mavg()
        
        return df
    
    @st.cache_data(ttl=CACHE_CONFIG['ticker_info_ttl'])
    def get_ticker_info(_self, ticker):
        """Get ticker information with error handling"""
        try:
            ticker_obj = yf.Ticker(ticker)
            info = ticker_obj.info
            return info if info else {}
        except Exception as e:
            st.warning(f"Could not fetch ticker info for {ticker}: {e}")
            return {}
    
    @st.cache_data(ttl=CACHE_CONFIG['data_ttl'])
    def get_real_time_quote(_self, ticker):
        """Get real-time quote with Alpha Vantage fallback"""
        # First try Yahoo Finance info
        info = _self.get_ticker_info(ticker)
        current_price = info.get("currentPrice")
        
        if current_price:
            return {
                'price': current_price,
                'source': 'Yahoo Finance',
                'change': info.get('regularMarketChange', 0),
                'change_percent': info.get('regularMarketChangePercent', 0)
            }
        
        # Fallback to Alpha Vantage
        if _self.alpha_vantage:
            try:
                quote = _self.alpha_vantage.get_quote(ticker)
                if quote:
                    return {
                        'price': quote['price'],
                        'source': 'Alpha Vantage',
                        'change': quote.get('change', 0),
                        'change_percent': quote.get('change_percent', '0%')
                    }
            except Exception as e:
                st.warning(f"Alpha Vantage quote failed: {e}")
        
        return None

class CryptoDataFetcher:
    """Specialized crypto data fetcher"""
    
    def __init__(self):
        self.cg = CoinGeckoAPI()
        self.alpha_vantage = AlphaVantageAPI() if ALPHA_VANTAGE_AVAILABLE else None
    
    @st.cache_data(ttl=CACHE_CONFIG['data_ttl'])
    def get_crypto_data(_self, ticker, start_date, end_date, use_fallback=True):
        """
        Get crypto data from CoinGecko with Alpha Vantage fallback
        """
        try:
            # First try CoinGecko via the existing get_data function
            df = _self._get_coingecko_data(ticker, start_date, end_date)
            if df is not None and not df.empty:
                return df
        except Exception as e:
            if use_fallback and _self.alpha_vantage:
                st.info(f"CoinGecko failed for {ticker}, trying Alpha Vantage...")
                try:
                    return get_crypto_data_av_fallback(ticker, start_date, end_date)
                except Exception as av_error:
                    st.error(f"Both CoinGecko and Alpha Vantage failed: CG({e}), AV({av_error})")
            else:
                st.error(f"CoinGecko error: {e}")
        
        return None
    
    def _get_coingecko_data(self, ticker, start_date, end_date):
        """Get data from CoinGecko API"""
        url = f"https://api.coingecko.com/api/v3/coins/{ticker}/market_chart/range"
        start_ts = int(datetime.combine(start_date, datetime.min.time()).timestamp())
        end_ts = int(datetime.combine(end_date, datetime.min.time()).timestamp())
        
        params = {
            "vs_currency": "usd",
            "from": start_ts,
            "to": end_ts
        }
        
        response = requests.get(url, params=params, timeout=10)
        if response.status_code == 200:
            data = response.json()
            prices = pd.DataFrame(data["prices"], columns=["timestamp", "price"])
            prices["Date"] = pd.to_datetime(prices["timestamp"], unit="ms")
            prices.set_index("Date", inplace=True)
            prices = prices.resample("1D").mean()
            prices["Close"] = prices["price"]
            return prices[["Close"]]
        else:
            return None
    
    @st.cache_data(ttl=CACHE_CONFIG['data_ttl'])
    def get_latest_crypto_price(_self, coin_id):
        """Get latest crypto price from CoinGecko"""
        try:
            url = "https://api.coingecko.com/api/v3/simple/price"
            params = {
                "ids": coin_id,
                "vs_currencies": "usd"
            }
            response = requests.get(url, params=params, timeout=10)
            if response.status_code == 200:
                data = response.json()
                return data.get(coin_id, {}).get("usd")
        except Exception:
            pass
        return None

class MarketDataFetcher:
    """Fetcher for broader market data"""
    
    @st.cache_data(ttl=CACHE_CONFIG['data_ttl'])
    def get_sp500_tickers(_self):
        """Get S&P 500 company data using yfinance (much more reliable!)"""
        
        # Use static S&P 500 ticker list and get info from yfinance
        sp500_symbols = _self._get_sp500_symbol_list()
        
        companies_data = []
        
        with st.spinner(f"Fetching company info for {len(sp500_symbols)} S&P 500 companies..."):
            # Process in smaller batches to avoid overwhelming the API
            batch_size = 50
            processed = 0
            
            for i in range(0, len(sp500_symbols), batch_size):
                batch = sp500_symbols[i:i + batch_size]
                
                for symbol in batch:
                    try:
                        ticker = yf.Ticker(symbol)
                        info = ticker.info
                        
                        if info:
                            companies_data.append({
                                'Symbol': symbol,
                                'Security': info.get('longName', info.get('shortName', symbol)),
                                'GICS Sector': _self._map_yf_sector_to_gics(info.get('sector', 'Unknown'))
                            })
                    except Exception:
                        # If individual ticker fails, add with minimal info
                        companies_data.append({
                            'Symbol': symbol,
                            'Security': symbol,
                            'GICS Sector': 'Unknown'
                        })
                
                processed += len(batch)
                # Show progress
                if processed % 100 == 0:
                    st.info(f"Processed {processed}/{len(sp500_symbols)} companies...")
        
            if companies_data:
                df = pd.DataFrame(companies_data)
                # Remove any with missing symbols
                df = df[df['Symbol'].str.strip() != '']
                # Suppress success message to reduce UI clutter
                # st.success(f"✅ Successfully fetched {len(df)} S&P 500 companies using yfinance")
                return df
            else:
                # Fallback to static data if yfinance fails
                st.warning("⚠️ yfinance method failed, using static fallback")
                return _self._get_fallback_sp500_data()
    
    def _get_sp500_symbol_list(_self):
        """Get the static list of S&P 500 symbols"""
        # This is a curated list of S&P 500 companies (could be stored in constants.py)
        return [
            'AAPL', 'MSFT', 'GOOGL', 'AMZN', 'NVDA', 'TSLA', 'META', 'BRK-B', 'UNH', 'LLY',
            'JNJ', 'V', 'XOM', 'JPM', 'PG', 'MA', 'HD', 'CVX', 'ABBV', 'MRK', 'COST', 'AVGO',
            'WMT', 'KO', 'CRM', 'BAC', 'TMO', 'DIS', 'ABT', 'ADBE', 'VZ', 'CSCO', 'PFE', 
            'NFLX', 'PEP', 'INTC', 'AMD', 'TXN', 'LIN', 'CMCSA', 'DHR', 'WFC', 'BMY', 'PM',
            'QCOM', 'RTX', 'SPGI', 'UNP', 'HON', 'T', 'UBER', 'AMGN', 'SBUX', 'LOW', 'CAT',
            'AXP', 'GS', 'BLK', 'SYK', 'BKNG', 'MDLZ', 'GILD', 'ADI', 'CVS', 'TJX', 'VRTX',
            'ADP', 'AMT', 'LRCX', 'SCHW', 'MU', 'DE', 'ZTS', 'CB', 'FI', 'REGN', 'PYPL',
            'SO', 'C', 'MMC', 'BSX', 'ATVI', 'EQIX', 'DUK', 'AON', 'CL', 'ITW', 'BDX',
            'APD', 'SHW', 'CME', 'ICE', 'GD', 'KLAC', 'PLD', 'FCX', 'EMR', 'NSC', 'HUM',
            'MCO', 'USB', 'TGT', 'NKE', 'F', 'GM', 'MSCI', 'SLB', 'ORLY', 'NOC', 'ECL',
            'CARR', 'WM', 'PSA', 'PCAR', 'TFC', 'GE', 'AEP', 'COF', 'ROST', 'CTSH', 'KMB',
            'ADSK', 'EXC', 'FAST', 'KR', 'PAYX', 'ODFL', 'EA', 'BK', 'VRSK', 'XEL', 'DXCM',
            'CTAS', 'MCHP', 'BIIB', 'MNST', 'SNPS', 'GLW', 'WDAY', 'ANSS', 'CPRT', 'CHTR'
        ]  # This is about 120 symbols - could extend to full 500
    
    def _map_yf_sector_to_gics(_self, yf_sector):
        """Map Yahoo Finance sector names to standardized GICS sectors"""
        # Yahoo Finance uses slightly different sector names than GICS standard
        sector_mapping = {
            'Technology': 'Information Technology',
            'Healthcare': 'Health Care',
            'Financial Services': 'Financials',
            'Communication Services': 'Communication Services',
            'Consumer Cyclical': 'Consumer Discretionary', 
            'Industrials': 'Industrials',
            'Consumer Defensive': 'Consumer Staples',
            'Energy': 'Energy',
            'Utilities': 'Utilities',
            'Real Estate': 'Real Estate',
            'Basic Materials': 'Materials',
            # Handle some variations
            'Financial': 'Financials',
            'Consumer Goods': 'Consumer Discretionary',
            'Services': 'Consumer Discretionary',
        }
        
        return sector_mapping.get(yf_sector, yf_sector)  # Return original if no mapping found
    
    def _get_fallback_sp500_data(_self):
        """Fallback S&P 500 data when Wikipedia scraping fails"""
        fallback_data = {
            'Symbol': [
                'AAPL', 'MSFT', 'GOOGL', 'AMZN', 'NVDA', 'TSLA', 'META', 'BRK-B', 
                'UNH', 'LLY', 'JNJ', 'V', 'XOM', 'JPM', 'PG', 'MA', 'HD', 'CVX',
                'ABBV', 'MRK', 'COST', 'AVGO', 'WMT', 'KO', 'CRM', 'BAC', 'TMO',
                'DIS', 'ABT', 'ADBE', 'VZ', 'CSCO', 'PFE', 'NFLX', 'PEP', 'INTC'
            ],
            'Security': [
                'Apple Inc.', 'Microsoft Corporation', 'Alphabet Inc.', 'Amazon.com Inc.', 
                'NVIDIA Corporation', 'Tesla, Inc.', 'Meta Platforms Inc.', 'Berkshire Hathaway Inc.',
                'UnitedHealth Group Incorporated', 'Eli Lilly and Company', 'Johnson & Johnson', 
                'Visa Inc.', 'Exxon Mobil Corporation', 'JPMorgan Chase & Co.', 'Procter & Gamble Company',
                'Mastercard Incorporated', 'The Home Depot, Inc.', 'Chevron Corporation',
                'AbbVie Inc.', 'Merck & Co., Inc.', 'Costco Wholesale Corporation', 
                'Broadcom Inc.', 'Walmart Inc.', 'The Coca-Cola Company', 'Salesforce, Inc.',
                'Bank of America Corporation', 'Thermo Fisher Scientific Inc.', 'The Walt Disney Company',
                'Abbott Laboratories', 'Adobe Inc.', 'Verizon Communications Inc.', 
                'Cisco Systems, Inc.', 'Pfizer Inc.', 'Netflix, Inc.', 'PepsiCo, Inc.', 'Intel Corporation'
            ],
            'GICS Sector': [
                'Information Technology', 'Information Technology', 'Communication Services', 'Consumer Discretionary',
                'Information Technology', 'Consumer Discretionary', 'Communication Services', 'Financials',
                'Health Care', 'Health Care', 'Health Care', 'Financials', 'Energy', 'Financials', 
                'Consumer Staples', 'Financials', 'Consumer Discretionary', 'Energy', 'Health Care', 
                'Health Care', 'Consumer Staples', 'Information Technology', 'Consumer Staples', 
                'Consumer Staples', 'Information Technology', 'Financials', 'Health Care', 
                'Communication Services', 'Health Care', 'Information Technology', 'Communication Services',
                'Information Technology', 'Health Care', 'Communication Services', 'Consumer Staples', 
                'Information Technology'
            ]
        }
        
        df = pd.DataFrame(fallback_data)
        st.info(f"📊 Using fallback data with {len(df)} major S&P 500 companies")
        return df
    
    def filter_companies_by_sector(_self, sectors: List[str] = None, exclude_sectors: List[str] = None):
        """Filter S&P 500 companies by sector(s) with flexible options"""
        
        # Get all companies
        df = _self.get_sp500_tickers()
        
        if df.empty:
            return df
        
        # Filter by included sectors
        if sectors:
            df = df[df['GICS Sector'].isin(sectors)]
        
        # Filter out excluded sectors  
        if exclude_sectors:
            df = df[~df['GICS Sector'].isin(exclude_sectors)]
        
        return df
    
    def get_companies_by_sector(_self, sector: str, limit: int = None, sort_by: str = 'alphabetical'):
        """Get companies from a specific sector with sorting options"""
        
        df = _self.get_sp500_tickers()
        
        if df.empty:
            return []
        
        # Filter by sector
        sector_df = df[df['GICS Sector'] == sector].copy()
        
        if sector_df.empty:
            return []
        
        # Sort options
        if sort_by == 'alphabetical':
            sector_df = sector_df.sort_values('Symbol')
        elif sort_by == 'company_name':
            sector_df = sector_df.sort_values('Security')
        # Could add more sorting: market_cap, volume, etc.
        
        # Apply limit
        if limit:
            sector_df = sector_df.head(limit)
        
        return sector_df['Symbol'].tolist()
    
    def get_sector_summary(_self):
        """Get summary of all sectors with company counts"""
        
        df = _self.get_sp500_tickers()
        
        if df.empty:
            return {}
        
        sector_summary = df.groupby('GICS Sector').agg({
            'Symbol': 'count',
            'Security': lambda x: list(x)[:5]  # First 5 company names as examples
        }).to_dict()
        
        # Reformat for easier use
        summary = {}
        for sector in sector_summary['Symbol']:
            summary[sector] = {
                'count': sector_summary['Symbol'][sector],
                'example_companies': sector_summary['Security'][sector]
            }
        
        return summary
    
    @st.cache_data(ttl=CACHE_CONFIG['data_ttl'])
    def get_crypto_categories(_self):
        """Get crypto categories from CoinGecko"""
        try:
            url = "https://api.coingecko.com/api/v3/coins/categories/list"
            response = requests.get(url, timeout=10)
            if response.status_code == 200:
                return pd.DataFrame(response.json())
        except Exception as e:
            st.warning(f"Could not fetch crypto categories: {e}")
        return pd.DataFrame()
    
    @st.cache_data(ttl=CACHE_CONFIG['data_ttl'])
    def get_crypto_symbols(_self):
        """Get crypto symbols list from CoinGecko"""
        try:
            url = "https://api.coingecko.com/api/v3/coins/list"
            response = requests.get(url, timeout=10)
            if response.status_code == 200:
                return pd.DataFrame(response.json())
        except Exception as e:
            st.warning(f"Could not fetch crypto symbols: {e}")
        return pd.DataFrame()

class TechnicalAnalysis:
    """Advanced technical analysis functions"""
    
    @staticmethod
    def add_advanced_indicators(df):
        """Add advanced technical indicators to DataFrame"""
        if df is None or df.empty or len(df) < 20:
            return df
        
        try:
            # Stochastic Oscillator
            if len(df) >= 14:
                stoch = momentum.StochasticOscillator(df['High'], df['Low'], df['Close'])
                df['Stoch_%K'] = stoch.stoch()
                df['Stoch_%D'] = stoch.stoch_signal()
            
            # On Balance Volume
            if 'Volume' in df.columns:
                df['OBV'] = volume.OnBalanceVolumeIndicator(df['Close'], df['Volume']).on_balance_volume()
            
            # Williams %R
            if len(df) >= 14:
                df['Williams_%R'] = momentum.WilliamsRIndicator(df['High'], df['Low'], df['Close']).williams_r()
            
            # Commodity Channel Index
            if len(df) >= 20:
                df['CCI'] = trend.CCIIndicator(df['High'], df['Low'], df['Close']).cci()
                
            # Average Directional Index
            if len(df) >= 14:
                df['ADX'] = trend.ADXIndicator(df['High'], df['Low'], df['Close']).adx()
                
        except Exception as e:
            st.warning(f"Could not calculate some advanced indicators: {e}")
        
        return df
    
    @staticmethod
    def calculate_support_resistance(df, window=20):
        """Calculate support and resistance levels"""
        if df is None or df.empty or len(df) < window:
            return df
        
        try:
            # Rolling max and min for support/resistance
            df['Resistance'] = df['High'].rolling(window=window).max()
            df['Support'] = df['Low'].rolling(window=window).min()
            
            # Pivot points
            df['Pivot'] = (df['High'] + df['Low'] + df['Close']) / 3
            df['R1'] = 2 * df['Pivot'] - df['Low']
            df['S1'] = 2 * df['Pivot'] - df['High']
            
        except Exception as e:
            st.warning(f"Could not calculate support/resistance: {e}")
        
        return df

# Utility functions for backward compatibility
@st.cache_data(ttl=CACHE_CONFIG['data_ttl'])
def load_and_process_data(ticker, start_date, end_date, use_fallback=True):
    """Backward compatible function for existing code"""
    fetcher = DataFetcher()
    return fetcher.load_and_process_data(ticker, start_date, end_date, use_fallback)

@st.cache_data(ttl=CACHE_CONFIG['ticker_info_ttl'])
def get_ticker_info(ticker):
    """Backward compatible function for existing code"""
    fetcher = DataFetcher()
    return fetcher.get_ticker_info(ticker)

def get_real_time_quote(ticker):
    """Get real-time quote with multiple source fallback"""
    fetcher = DataFetcher()
    return fetcher.get_real_time_quote(ticker)

# Logo fetching utility
@st.cache_data(ttl=CACHE_CONFIG['ticker_info_ttl'])
def get_logo_url(ticker):
    """Get company logo URL from Clearbit"""
    try:
        info = get_ticker_info(ticker)
        if not info:
            return None
        site = info.get("website", "")
        if not site:
            return None
        domain = site.split("//")[-1].split("/")[0]
        return f"https://logo.clearbit.com/{domain}"
    except Exception:
        return None

# Data validation utilities
def validate_data_quality(df, ticker, min_rows=5):
    """Validate data quality and completeness"""
    if df is None:
        return False, f"No data available for {ticker}"
    
    if df.empty:
        return False, f"Empty dataset for {ticker}"
    
    if len(df) < min_rows:
        return False, f"Insufficient data points ({len(df)}) for {ticker}"
    
    # Check for required columns
    required_cols = ['Close']
    missing_cols = [col for col in required_cols if col not in df.columns]
    if missing_cols:
        return False, f"Missing required columns: {missing_cols}"
    
    # Check for data quality issues
    if df['Close'].isna().all():
        return False, f"All Close prices are NaN for {ticker}"
    
    return True, f"Data quality OK for {ticker}"

def get_data_summary(df):
    """Get summary statistics for the dataset"""
    if df is None or df.empty:
        return {}
    
    return {
        'rows': len(df),
        'date_range': f"{df.index.min().strftime('%Y-%m-%d')} to {df.index.max().strftime('%Y-%m-%d')}",
        'missing_values': df.isna().sum().sum(),
        'columns': list(df.columns),
        'latest_close': df['Close'].iloc[-1] if 'Close' in df.columns else None
    }


