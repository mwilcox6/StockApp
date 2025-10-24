"""
Constants and Configuration
Contains all constants, API keys, ticker lists, and configuration values
"""

import streamlit as st
import json
import datetime
import os

# Debugging: Print the current working directory (commented out to avoid Streamlit initialization issues)
# st.write(f"Current working directory: {os.getcwd()}")

# ===============================
# API Configuration
# ===============================

# API Base URLs
ALPHA_VANTAGE_BASE_URL = "https://www.alphavantage.co/query"
EODHD_NEWS_URL = "https://eodhd.com/api/news"
EODHD_SENTIMENT_URL = "https://eodhd.com/api/sentiments"
FINNHUB_NEWS_URL = "https://finnhub.io/api/v1/company-news"
COINGECKO_BASE_URL = "https://api.coingecko.com/api/v3"
CLEARBIT_LOGO_URL = "https://logo.clearbit.com"

# API Keys (from Streamlit secrets)
def get_api_keys():
    """Get API keys from Streamlit secrets"""
    return {
        'alpha_vantage': st.secrets.get("alpha_vantage_api_key", ""),
        'eodhd': st.secrets.get("eodhd_api_token", ""),
        'financial_modeling_prep': st.secrets.get("financial_modeling_prep_api_key", "VcZK5MLqdlIAk6L1hlgsWeJ6kteKq7ux"),
        'finnhub': st.secrets.get("finnhub_api_key", ""),
    }

# ===============================
# Ticker Lists and Market Data
# ===============================

# Define the base directory for the file paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Load Stock Tickers
@st.cache_data
def load_stock_tickers():
    """Load stock tickers from JSON file"""
    try:
        # Look in the parent directory (revamp_app) for ticker files
        parent_dir = os.path.dirname(BASE_DIR)
        with open(os.path.join(parent_dir, 'tickers.txt'), 'r') as f:
            data = json.load(f)
        return {v['ticker']: v['title'] for v in data.values()}
    except FileNotFoundError:
        st.error("tickers.txt file not found. Please ensure it's in the project directory.")
        return {}
    except Exception as e:
        st.error(f"Error loading stock tickers: {e}")
        return {}

# Load Crypto Tickers
@st.cache_data
def load_crypto_tickers():
    """Load crypto tickers from JSON file"""
    try:
        # Look in the parent directory (revamp_app) for ticker files
        parent_dir = os.path.dirname(BASE_DIR)
        with open(os.path.join(parent_dir, 'crypto_tickers.txt'), 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        st.error("crypto_tickers.txt file not found. Please ensure it's in the project directory.")
        return {}
    except Exception as e:
        st.error(f"Error loading crypto tickers: {e}")
        return {}

# Popular ETFs and Funds for easy access
POPULAR_ETFS_FUNDS = {
    # Major Index ETFs
    'SPY': 'SPDR S&P 500 ETF Trust',
    'QQQ': 'Invesco QQQ Trust',
    'IWM': 'iShares Russell 2000 ETF',
    'VTI': 'Vanguard Total Stock Market ETF',
    'VOO': 'Vanguard 500 Index Fund',
    
    # Sector ETFs
    'XLK': 'Technology Select Sector SPDR Fund',
    'XLF': 'Financial Select Sector SPDR Fund',
    'XLE': 'Energy Select Sector SPDR Fund',
    'XLV': 'Health Care Select Sector SPDR Fund',
    'XLI': 'Industrial Select Sector SPDR Fund',
    'XLY': 'Consumer Discretionary Select Sector SPDR Fund',
    'XLP': 'Consumer Staples Select Sector SPDR Fund',
    
    # International ETFs
    'EFA': 'iShares MSCI EAFE ETF',
    'EEM': 'iShares MSCI Emerging Markets ETF',
    'VEA': 'Vanguard FTSE Developed Markets ETF',
    'VWO': 'Vanguard FTSE Emerging Markets ETF',
    
    # Bond ETFs
    'AGG': 'iShares Core U.S. Aggregate Bond ETF',
    'BND': 'Vanguard Total Bond Market ETF',
    'TLT': 'iShares 20+ Year Treasury Bond ETF',
    'HYG': 'iShares iBoxx $ High Yield Corporate Bond ETF',
    
    # Commodity/Alternative ETFs
    'GLD': 'SPDR Gold Shares',
    'SLV': 'iShares Silver Trust',
    'USO': 'United States Oil Fund',
    'VNQ': 'Vanguard Real Estate Index Fund ETF',
    
    # Growth/Value ETFs
    'VUG': 'Vanguard Growth Index Fund ETF',
    'VTV': 'Vanguard Value Index Fund ETF',
    'IWF': 'iShares Russell 1000 Growth ETF',
    'IWD': 'iShares Russell 1000 Value ETF',
    
    # Thematic/Innovation ETFs
    'ARKK': 'ARK Innovation ETF',
    'ICLN': 'iShares Global Clean Energy ETF',
    'SOXX': 'iShares PHLX Semiconductor ETF',
    'IBB': 'iShares Nasdaq Biotechnology ETF',
    
    # Fidelity ZERO Funds (No Expense Ratio)
    'FNILX': 'Fidelity ZERO Large Cap Index Fund',
    'FZROX': 'Fidelity ZERO Total Market Index Fund',
    'FZIPX': 'Fidelity ZERO Extended Market Index Fund',
    'FTIHX': 'Fidelity ZERO International Index Fund',
    
    # Other Popular Fidelity Funds
    'FXNAX': 'Fidelity U.S. Sustainability Index Fund',
    'FDVV': 'Fidelity High Dividend ETF',
    'FREL': 'Fidelity MSCI Real Estate Index ETF'
}

# Combined tickers
def get_all_tickers():
    """Get combined stock, crypto tickers, and popular ETFs/funds"""
    stock_tickers = load_stock_tickers()
    crypto_tickers = load_crypto_tickers()
    etf_funds = POPULAR_ETFS_FUNDS
    
    # Priority order: ETFs/Funds first, then stocks, then crypto (to avoid conflicts)
    # This ensures that stock tickers like DIS (Disney) aren't overridden by crypto tokens
    combined_tickers = {}
    combined_tickers.update(crypto_tickers)  # Crypto has lowest priority
    combined_tickers.update(stock_tickers)   # Stocks override crypto
    combined_tickers.update(etf_funds)       # ETFs have highest priority
    
    return combined_tickers


# Default tickers for quick access
DEFAULT_TICKERS = ['NVDA', 'TSLA', 'BTC-USD', 'AAPL']

# ===============================
# Technical Analysis Configuration
# ===============================

# Technical Indicator Settings
TECHNICAL_INDICATORS = {
    'RSI': {
        'period': 14,
        'overbought': 70,
        'oversold': 30
    },
    'MACD': {
        'fast_period': 12,
        'slow_period': 26,
        'signal_period': 9
    },
    'BOLLINGER_BANDS': {
        'period': 20,
        'std_dev': 2
    },
    'ATR': {
        'period': 14
    },
    'MOVING_AVERAGES': {
        'short': 50,
        'long': 200
    },
    'STOCHASTIC': {
        'k_period': 14,
        'd_period': 3
    }
}

# Volume Analysis Settings
VOLUME_SETTINGS = {
    'average_period': 10,
    'spike_multiplier': 1.5
}

# ===============================
# ML Model Configuration
# ===============================

# XGBoost Model Parameters
XGBOOST_PARAMS = {
    'objective': 'reg:squarederror',
    'n_estimators': 100,
    'max_depth': 4,
    'learning_rate': 0.1,
    'random_state': 42
}

# Basic Model Features - Technical Indicators Only (for sector analysis and basic recommendations)
BASIC_MODEL_FEATURES = [
    '50_MA', '200_MA', 'RSI', 'MACD', 'MACD_Signal', 
    'ATR', 'Stoch_%K', 'Bollinger_High', 'Bollinger_Low', 'OBV'
]

# Enhanced Model Features - Multi-Factor Approach (for AI Entry/Exit page)
ENHANCED_MODEL_FEATURES = [
    # Core Technical Indicators
    '50_MA', '200_MA', 'RSI', 'MACD', 'MACD_Signal', 
    'ATR', 'Stoch_%K', 'Bollinger_High', 'Bollinger_Low', 'OBV',
    
    # Advanced Technical Indicators (New)
    'Williams_R', 'CCI', 'ROC', 'MFI', 'ADX', 'PSAR',
    'EMA_12', 'EMA_26', 'Volume_SMA', 'Price_Volume_Trend',
    
    # Multi-Timeframe Technical Analysis (New)
    'RSI_Weekly', 'MACD_Weekly', 'Trend_Strength',
    'Support_Level', 'Resistance_Level', 'Breakout_Signal',
    
    # Fundamental Factors
    'PE_Ratio', 'PB_Ratio', 'PS_Ratio', 'Dividend_Yield', 
    'Market_Cap_Log', 'Revenue_Growth', 'Profit_Margin',
    
    # Enhanced Fundamental Metrics (New)
    'EPS_Growth', 'ROE', 'ROA', 'Debt_to_Equity', 'Current_Ratio',
    'Free_Cash_Flow_Yield', 'Price_to_Sales_Growth',
    
    # Sentiment Factors
    'News_Sentiment_Score', 'News_Volume', 'Sentiment_Momentum',
    
    # Enhanced Sentiment Analysis (New)
    'Social_Sentiment', 'Analyst_Sentiment', 'Options_Put_Call_Ratio',
    'Insider_Trading_Signal', 'Institutional_Flow',
    
    # Market Context & Regime Detection
    'VIX_Level', 'Market_Trend', 'Sector_Momentum', 'Relative_Volume',
    
    # Advanced Market Context (New)
    'Market_Regime', 'Volatility_Regime', 'Correlation_SPY',
    'Beta_Stability', 'Liquidity_Score', 'Market_Cap_Tier',
    
    # Risk Factors (New)
    'Downside_Risk', 'Max_Drawdown_Risk', 'Volatility_Risk',
    'Momentum_Risk', 'Mean_Reversion_Risk'
]

# Backward compatibility - keeping MODEL_FEATURES for existing code that imports it
MODEL_FEATURES = BASIC_MODEL_FEATURES

# Enhanced Model Configuration
ENHANCED_MODEL_CONFIG = {
    # Multi-factor model weights (adaptive based on market conditions)
    'technical_weight': 0.35,      # Core technical analysis  
    'advanced_technical_weight': 0.15,  # Advanced indicators
    'fundamental_weight': 0.25,    # Value/growth factors
    'sentiment_weight': 0.15,      # News/social sentiment
    'market_context_weight': 0.10, # Macro environment
    
    # Enhanced Feature Categories
    'feature_categories': {
        'core_technical': ['50_MA', '200_MA', 'RSI', 'MACD', 'MACD_Signal', 'ATR', 'Bollinger_High', 'Bollinger_Low'],
        'advanced_technical': ['Williams_R', 'CCI', 'ROC', 'MFI', 'ADX', 'PSAR', 'EMA_12', 'EMA_26'],
        'multi_timeframe': ['RSI_Weekly', 'MACD_Weekly', 'Trend_Strength', 'Support_Level', 'Resistance_Level'],
        'fundamental_core': ['PE_Ratio', 'PB_Ratio', 'PS_Ratio', 'Dividend_Yield', 'Market_Cap_Log'],
        'fundamental_quality': ['ROE', 'ROA', 'Debt_to_Equity', 'Current_Ratio', 'Free_Cash_Flow_Yield'],
        'sentiment_news': ['News_Sentiment_Score', 'News_Volume', 'Sentiment_Momentum'],
        'sentiment_market': ['Social_Sentiment', 'Analyst_Sentiment', 'Options_Put_Call_Ratio'],
        'market_regime': ['Market_Regime', 'Volatility_Regime', 'VIX_Level', 'Correlation_SPY'],
        'risk_factors': ['Downside_Risk', 'Max_Drawdown_Risk', 'Volatility_Risk', 'Momentum_Risk']
    },
    
    # Advanced Ensemble Configuration
    'ensemble_config': {
        'use_ensemble': True,
        'models': {
            'xgboost': {'weight': 0.4, 'conditions': ['trending_market', 'normal_volatility']},
            'lightgbm': {'weight': 0.3, 'conditions': ['volatile_market', 'high_volume']}, 
            'catboost': {'weight': 0.3, 'conditions': ['sideways_market', 'low_volatility']},
        },
        'selection_method': 'dynamic',  # Dynamic model selection based on market conditions
        'min_agreement_threshold': 0.6,  # Minimum model agreement for high confidence
        'uncertainty_handling': 'conservative'  # How to handle model disagreement
    },
    
    # Multi-Horizon Prediction Strategy
    'prediction_horizons': {
        'short_term': [1, 2, 3],       # Momentum-based (1-3 days)
        'medium_term': [5, 10, 15],    # Technical pattern-based (1-3 weeks)  
        'long_term': [21, 30, 45],     # Fundamental-based (1-2 months)
    },
    'primary_horizon': 10,
    'horizon_weights': {
        'short_term': 0.3,   # Weight for short-term predictions
        'medium_term': 0.5,  # Primary weight for medium-term
        'long_term': 0.2     # Weight for long-term fundamental view
    },
    
    # Enhanced Market Regime Detection
    'regime_detection': {
        'enabled': True,
        'method': 'multi_factor',  # Use multiple indicators for regime detection
        'regimes': ['trending_up', 'trending_down', 'sideways', 'volatile', 'low_volatility'],
        'detection_features': ['VIX_Level', 'Market_Trend', 'Volume_Regime', 'Volatility_Regime'],
        'regime_thresholds': {
            'volatility': {'low': 15, 'normal': 25, 'high': 35},
            'trend': {'strong': 0.7, 'moderate': 0.4, 'weak': 0.2},
            'volume': {'low': 0.7, 'normal': 1.2, 'high': 1.8}
        }
    },
    
    # Risk Management Integration
    'risk_management': {
        'enabled': True,
        'risk_factors': ['Downside_Risk', 'Max_Drawdown_Risk', 'Volatility_Risk'],
        'risk_adjustment': True,  # Adjust predictions based on risk profile
        'confidence_penalty': 0.1,  # Reduce confidence for high-risk scenarios
        'uncertainty_boost': 0.05   # Increase uncertainty for unclear market conditions
    },
    
    # Model Performance Monitoring
    'performance_tracking': {
        'enabled': True,
        'metrics': ['accuracy', 'precision', 'recall', 'sharpe_ratio'],
        'validation_window': 30,  # Days to validate predictions
        'retraining_threshold': 0.65,  # Retrain if accuracy drops below this
        'adaptation_speed': 'medium'  # How quickly to adapt to new market conditions
    }
}

# Training Parameters
TRAINING_CONFIG = {
    'test_size': 0.2,
    'min_data_points': 200,
    'shuffle': False
}

# ===============================
# Date and Time Settings
# ===============================

# Default date ranges
def get_default_dates():
    """Get default start and end dates (extended for better moving averages)"""
    end_date = datetime.date.today()
    start_date = end_date - datetime.timedelta(days=300)  # ~210-220 trading days for 200-day MA
    return start_date, end_date

# Date validation
def validate_date_range(start_date, end_date):
    """Validate that start_date is before end_date"""
    return start_date < end_date

# ===============================
# UI Configuration
# ===============================

# Streamlit Page Config
PAGE_CONFIG = {
    'page_title': "Dollas & Divas",
    'layout': "wide",
    'initial_sidebar_state': "expanded"
}

# Tab Names and Navigation
TAB_NAMES = {
    'home': "Home",
    'search': "Stock/Crypto Search", 
    'recommendations': "Stock Recommendations",
    'news': "News & Sentiment",
    'alpha_vantage_test': "Alpha Vantage Test"
}

# Chart Configuration
CHART_CONFIG = {
    'height': 400,
    'colors': {
        'price': 'blue',
        'ma50': 'green', 
        'ma200': 'red',
        'rsi': 'orange',
        'volume': 'lightblue',
        'buy_signal': 'green',
        'sell_signal': 'red',
        'hold_signal': 'yellow'
    }
}

# CSS Classes for Analyst Ratings
ANALYST_RATING_CLASSES = {
    "strong-buy": "#28a745",  # Green
    "buy": "#5bc0de",         # Blue  
    "hold": "#ffc107",        # Yellow
    "sell": "#fd7e14",        # Orange
    "strong-sell": "#dc3545", # Red
    "default": "gray"         # Gray fallback
}

# ===============================
# Error Messages and Notifications
# ===============================

ERROR_MESSAGES = {
    'no_data': "No data available for the selected ticker and date range.",
    'api_limit': "API rate limit exceeded. Please try again later.",
    'invalid_ticker': "Invalid ticker symbol. Please check and try again.",
    'network_error': "Network error. Please check your internet connection.",
    'insufficient_data': "Insufficient data for analysis. Try a longer date range."
}

SUCCESS_MESSAGES = {
    'data_loaded': "✅ Data loaded successfully",
    'model_trained': "✅ Model trained successfully", 
    'api_connected': "✅ API connection successful",
    'fallback_used': "✅ Fallback API used successfully"
}

# ===============================
# API Rate Limits and Caching
# ===============================

# Rate Limits (requests per minute/day)
RATE_LIMITS = {
    'alpha_vantage_free': {
        'per_minute': 5,
        'per_day': 500
    },
    'yahoo_finance': {
        'per_minute': 2000,  # Very generous, unofficial
        'per_day': 48000
    }
}

# Cache Settings
CACHE_CONFIG = {
    'data_ttl': 3600,      # 1 hour for stock data
    'news_ttl': 1800,      # 30 minutes for news
    'model_ttl': 86400,    # 24 hours for trained models
    'ticker_info_ttl': 7200 # 2 hours for ticker info
}

# ===============================
# Sector and Industry Data
# ===============================

# S&P 500 Sectors for Analysis
SP500_SECTORS = [
    'Information Technology',
    'Health Care', 
    'Financials',
    'Communication Services',
    'Consumer Discretionary',
    'Industrials',
    'Consumer Staples',
    'Energy',
    'Utilities',
    'Real Estate',
    'Materials'
]

# Crypto Categories
CRYPTO_CATEGORIES = [
    'layer-1',
    'smart-contract-platform', 
    'decentralized-finance-defi',
    'decentralized-exchange',
    'yield-farming',
    'privacy-coins',
    'metaverse',
    'meme-token'
]

# ===============================
# Entry/Exit Signal Configuration  
# ===============================

SIGNAL_CONFIG = {
    'rsi_oversold': 30,
    'rsi_overbought': 70,
    'volume_spike_threshold': 1.5,
    'atr_stop_loss_multiplier': 1.5,
    'atr_take_profit_multiplier': 2.0,
    'price_change_threshold': 0.01  # 1% threshold for buy/sell decisions
}

# ===============================
# News and Sentiment Configuration
# ===============================

NEWS_CONFIG = {
    'max_articles': 10,
    'sentiment_threshold': 0.1,  # Neutral threshold
    'relevance_threshold': 0.5,
    'time_window_hours': 24
}

# ===============================
# Export Configuration
# ===============================

def get_config_summary():
    """Get a summary of all configuration settings"""
    return {
        'api_endpoints': 4,
        'technical_indicators': len(TECHNICAL_INDICATORS),
        'model_features': len(MODEL_FEATURES),
        'default_tickers': len(DEFAULT_TICKERS),
        'sp500_sectors': len(SP500_SECTORS),
        'crypto_categories': len(CRYPTO_CATEGORIES)
    }

# ===============================
# Alpha Vantage Specific Settings  
# ===============================

ALPHA_VANTAGE_FUNCTIONS = {
    'stock_daily': 'TIME_SERIES_DAILY_ADJUSTED',
    'stock_intraday': 'TIME_SERIES_INTRADAY', 
    'crypto_daily': 'DIGITAL_CURRENCY_DAILY',
    'crypto_intraday': 'CRYPTO_INTRADAY',
    'quote': 'GLOBAL_QUOTE',
    'news': 'NEWS_SENTIMENT',
    'company_overview': 'OVERVIEW',
    'earnings': 'EARNINGS'
}

# Available intervals for intraday data
INTRADAY_INTERVALS = ['1min', '5min', '15min', '30min', '60min']

# Available technical indicators from Alpha Vantage  
ALPHA_VANTAGE_INDICATORS = [
    'SMA', 'EMA', 'WMA', 'DEMA', 'TEMA', 'TRIMA', 'KAMA', 'MAMA', 'VWAP', 'T3',
    'MACD', 'MACDEXT', 'STOCH', 'STOCHF', 'RSI', 'STOCHRSI', 'WILLR', 'ADX', 
    'ADXR', 'APO', 'PPO', 'MOM', 'BOP', 'CCI', 'CMO', 'ROC', 'ROCR', 'AROON',
    'AROONOSC', 'MFI', 'TRIX', 'ULTOSC', 'DX', 'MINUS_DI', 'PLUS_DI', 
    'MINUS_DM', 'PLUS_DM', 'BBANDS', 'MIDPOINT', 'MIDPRICE', 'SAR', 'TRANGE',
    'ATR', 'NATR', 'AD', 'ADOSC', 'OBV'
]


