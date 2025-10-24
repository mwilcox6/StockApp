# Dollas & Divas - Restructured Stock Analysis App

A comprehensive, modular stock and cryptocurrency analysis platform built with Streamlit, featuring AI-powered recommendations, real-time data, and advanced technical analysis.

## 🏗️ Architecture Overview

The application has been completely restructured into a modular, scalable architecture:

```
revamp_app/
│
├── app.py                          # Main Streamlit entry point
│
├── pages/                          # Individual page modules
│   ├── 1_Stock_Search.py          # Stock/crypto search + charts
│   ├── 2_News_Search.py           # News search + sentiment analysis
│   ├── 3_AI_Entry_Exit.py         # AI entry/exit signal detection
│   └── 4_AI_Sector_Insights.py    # Sector analysis + recommendations
│
├── components/                     # Reusable UI components
│   ├── sidebar.py                 # Navigation + filters
│   ├── charts.py                  # Plotly chart components
│   ├── news_display.py            # News article layouts
│   └── ai_cards.py                # AI recommendation cards
│
├── utils/                          # Core business logic
│   ├── constants.py               # Configuration + constants
│   ├── data_fetcher.py            # Data APIs + technical analysis
│   ├── news_api.py                # News + sentiment APIs
│   ├── recommender.py             # ML models + recommendations
│   ├── sector_analysis.py         # Sector performance analysis
│   └── formatting.py              # Data formatting utilities
│
├── requirements.txt               # Python dependencies
└── README.md                      # This documentation
```

## 🚀 Features

### 📈 Stock & Crypto Analysis
- Real-time price data from Yahoo Finance + Alpha Vantage fallback
- 50+ technical indicators (RSI, MACD, Bollinger Bands, etc.)
- Interactive Plotly charts with multiple timeframes
- Company fundamentals and analyst ratings

### 🤖 AI-Powered Recommendations
- XGBoost machine learning models for price predictions
- Entry/exit signal detection with risk management
- Sector-based investment recommendations
- Strategy backtesting and performance metrics

### 📰 News & Sentiment Analysis
- Real-time financial news from multiple sources
- AI-powered sentiment analysis
- Ticker-specific and market-wide news feeds
- News impact assessment on stock prices

### 🏭 Sector Insights
- Comprehensive S&P 500 sector analysis
- Performance rankings and comparisons
- Cryptocurrency sector tracking
- AI recommendations by industry

## 🛠️ Setup & Installation

### Prerequisites
- Python 3.8 or higher
- pip package manager
- Git (optional, for cloning)

### 1. Clone or Download
```bash
git clone <repository-url>
cd StockApp/revamp_app
```

### 2. Create Virtual Environment (Recommended)
```bash
python -m venv venv

# Activate virtual environment
# On Windows:
venv\\Scripts\\activate
# On macOS/Linux:
source venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

**Note**: Some packages like TA-Lib may require additional system dependencies. See troubleshooting section below.

### 4. Configure API Keys

Create a `.streamlit/secrets.toml` file in the project root:

```toml
# Required for news and enhanced data
eodhd_api_token = "YOUR_EODHD_API_TOKEN"

# Optional: Alpha Vantage fallback
alpha_vantage_api_key = "YOUR_ALPHA_VANTAGE_API_KEY"

# Optional: NewsAPI for additional news sources
news_api_key = "YOUR_NEWS_API_KEY"
```

**Getting API Keys:**
- EODHD: Sign up at [eodhd.com](https://eodhd.com) (free tier available)
- Alpha Vantage: Get free key at [alphavantage.co](https://www.alphavantage.co/support/#api-key)

### 5. Copy Required Files

Make sure you have the original ticker files in the project directory:
```bash
# Copy from original app directory
cp ../tickers.txt .
cp ../crypto_tickers.txt .
cp ../alpha_vantage_fallback.py .  # If using Alpha Vantage
```

## 🎮 Running the Application

### Start the Main App
```bash
streamlit run app.py
```

### Run Individual Pages (Alternative)
```bash
# Stock Search
streamlit run pages/1_Stock_Search.py

# News Analysis  
streamlit run pages/2_News_Search.py

# Entry/Exit Signals
streamlit run pages/3_AI_Entry_Exit.py

# Sector Insights
streamlit run pages/4_AI_Sector_Insights.py
```

The application will be available at `http://localhost:8501`

## 📱 Usage Guide

### Navigation
1. **Home Page**: Overview and quick access to features
2. **Stock Search**: Analyze individual stocks/crypto with charts
3. **News Search**: Monitor market news and sentiment
4. **AI Entry/Exit**: Get AI-powered trading signals
5. **Sector Insights**: Analyze market sectors and get recommendations

### Key Workflows

**Stock Analysis:**
1. Go to Stock Search page
2. Search for a ticker (e.g., "AAPL")
3. Review price charts and technical indicators
4. Check news and sentiment

**Get AI Recommendations:**
1. Visit AI Entry/Exit or Sector Insights
2. Select your risk tolerance and time horizon
3. Review AI-generated recommendations
4. Use backtesting to validate strategies

**Monitor Market News:**
1. Go to News Search page
2. Search by keywords or browse trending stories
3. Filter by time range and sentiment
4. Set up alerts for specific tickers

## 🔧 Troubleshooting

### Common Installation Issues

**TA-Lib Installation Error:**
```bash
# On Windows (requires Visual C++ Build Tools):
pip install --only-binary=all TA-Lib

# On macOS:
brew install ta-lib
pip install TA-Lib

# On Ubuntu/Debian:
sudo apt-get install libta-lib-dev
pip install TA-Lib
```

**Missing API Keys:**
- Check `.streamlit/secrets.toml` file exists and has correct format
- Verify API keys are valid and have sufficient quota
- Some features will work with Yahoo Finance alone (no API key required)

**Import Errors:**
```bash
# Make sure you're in the correct directory
cd revamp_app

# Verify Python path
python -c "import sys; print(sys.path)"

# Reinstall requirements if needed
pip install -r requirements.txt --upgrade
```

### Performance Issues

**Slow Loading:**
- Reduce number of tickers in analysis
- Use shorter date ranges for historical data
- Enable caching in Streamlit settings

**Memory Usage:**
- Restart Streamlit app periodically: `Ctrl+C` then `streamlit run app.py`
- Clear browser cache
- Reduce concurrent analysis

## 🔄 Migration from Original App

This restructured version maintains full compatibility with your original app while providing better organization and scalability.

### Key Improvements:
- **Modular Architecture**: Easier to maintain and extend
- **Better Error Handling**: Graceful fallbacks and user feedback
- **Enhanced UI/UX**: Improved navigation and visual design
- **API Resilience**: Multiple data sources with automatic fallback
- **Code Reusability**: Shared components across pages

### Migrating Settings:
1. Copy your `tickers.txt` and `crypto_tickers.txt` files
2. Transfer API keys to new secrets format
3. Any custom modifications can be integrated into the new structure

## 🧪 Testing & Development

### Run Tests (If Available)
```bash
pytest tests/  # If test suite is implemented
```

### Development Mode
```bash
# Run with auto-reload for development
streamlit run app.py --server.runOnSave true
```

### Adding New Features
1. **New Pages**: Add files to `pages/` directory
2. **New Components**: Create reusable components in `components/`
3. **New Utilities**: Add business logic to `utils/`
4. **New Data Sources**: Extend `data_fetcher.py` or `news_api.py`

## 📊 API Rate Limits & Quotas

### Free Tier Limits:
- **Yahoo Finance**: ~2000 requests/hour (unofficial)
- **Alpha Vantage**: 5 requests/minute, 500/day
- **EODHD**: Varies by plan
- **CoinGecko**: 50 requests/minute

### Best Practices:
- Use caching to reduce API calls
- Implement request delays for rate limiting
- Monitor usage and upgrade API plans if needed

## 🚀 Deployment

### Streamlit Cloud
1. Push code to GitHub repository
2. Connect to Streamlit Cloud
3. Add secrets via Streamlit Cloud dashboard
4. Deploy with automatic updates

### Local Network
```bash
# Run on all network interfaces
streamlit run app.py --server.address 0.0.0.0 --server.port 8501
```

### Docker (Optional)
```dockerfile
FROM python:3.9-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
EXPOSE 8501
CMD ["streamlit", "run", "app.py", "--server.address", "0.0.0.0"]
```

## 📈 Performance Optimization

### Caching Strategy:
- Stock data: 1 hour cache
- News articles: 30 minutes cache  
- Model predictions: 24 hours cache
- Ticker info: 2 hours cache

### Memory Management:
- Automatic cleanup of large DataFrames
- Lazy loading of heavy computations
- Efficient chart rendering with Plotly

## 🤝 Support & Contributing

### Getting Help:
1. Check this README for common issues
2. Review error messages and logs
3. Verify API keys and quotas
4. Test with different tickers/date ranges

### Contributing:
1. Follow the existing code structure
2. Add proper error handling
3. Include documentation for new features
4. Test thoroughly before submitting

## 📄 License & Disclaimer

⚠️ **Important Disclaimer**: This application is for educational and informational purposes only. It does not constitute financial advice. Always conduct your own research and consult with qualified financial advisors before making investment decisions.

The authors are not responsible for any financial losses incurred from using this application.

## 🎯 Next Steps

After setup, you can:
1. **Explore the Platform**: Navigate through all pages to understand features
2. **Customize Settings**: Adjust parameters in `utils/constants.py`
3. **Add Your Watchlist**: Update default tickers with your preferred symbols
4. **Integrate Additional APIs**: Extend data sources as needed
5. **Develop Custom Strategies**: Use the AI framework to build your own models

---

*Happy Trading! 💎📈*

## News Search Page Disabled

The News Search page (`2_News_Search.py`) has been disabled because the required news APIs (Alpha Vantage News and EODHD News/Sentiment) are not available or require paid access. This prevents news articles from being displayed in the app.

If you want to re-enable it in the future, simply rename `2_News_Search.py.disabled` back to `2_News_Search.py` and place it in the `pages/` directory. The page will then appear in the Streamlit sidebar again.

Let me know if you need anything else!






