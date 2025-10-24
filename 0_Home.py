"""
Dollas & Divas Stock Analysis App
Home page with platform overview and features
"""

import streamlit as st
import sys
import os
from datetime import datetime

# Add current directory to path for imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Import utilities
from utils.constants import PAGE_CONFIG, get_all_tickers, DEFAULT_TICKERS
from components.sidebar import render_main_sidebar

def main():
    """Main home page entry point"""
    
    # Configure the page
    st.set_page_config(**PAGE_CONFIG)
    
    # Render sidebar (for date filters, Alpha Vantage, etc.)
    try:
        active_tab, sidebar_filters = render_main_sidebar()
    except:
        # Fallback if sidebar has issues
        pass
    
    # Custom CSS for the app
    st.markdown("""
    <style>
    .main-header {
        text-align: center;
        padding: 2rem 0;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        border-radius: 10px;
        margin-bottom: 2rem;
        color: white;
    }
    
    .feature-card {
        background: #f8f9fa;
        padding: 1.0rem;
        border-radius: 10px;
        border-left: 4px solid #007bff;
        margin-bottom: 1rem;
        color: black;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
    
    .metric-card {
        background: white;
        padding: 1rem;
        border-radius: 8px;
        text-align: center;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        margin-bottom: 1rem;
    }
    </style>
    """, unsafe_allow_html=True)
    
    # Render the home page
    render_home_page()
    
    # Render footer
    render_app_footer()

def render_home_page():
    """Render the main home page"""
    
    # Hero section
    st.markdown("""
    <div class="main-header">
        <h1> Dollas & Divas </h1>
        <p>AI-powered insights for smarter investment decisions</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Welcome message
    st.markdown("""
    Welcome to **Dollas & Divas** - your comprehensive financial analysis platform! 
    Our AI-powered tools help you make informed investment decisions with real-time data, 
    advanced analytics, and intelligent recommendations.
    """)
    
    #Recent market highlights
    render_market_highlights()
    # Feature overview
    render_feature_overview()
    

def render_feature_overview():
    """Render feature overview cards"""
    
    st.subheader("🚀 Platform Features")
    
    # Feature cards in columns
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("""
        <div class="feature-card">
            <h4> Stock/Crypto Search </h4>
            <ul>
                <li>Real-time stock & crypto data</li>
                <li>50+ technical indicators</li>
                <li>Interactive charts & visualizations</li>
                <li>Company fundamentals</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown("""
        <div class="feature-card">
            <h4> News </h4>
            <ul>
                <li>Machine learning predictions</li>
                <li>Entry/exit signal detection</li>
                <li>Risk-adjusted recommendations</li>
                <li>Strategy backtesting</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        st.markdown("""
        <div class="feature-card">
            <h4> AI Entry Recommendation </h4>
            <ul>
                <li>Real-time financial news</li>
                <li>AI sentiment analysis</li>
                <li>Market impact assessment</li>
                <li>Trending stories</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown("""
        <div class="feature-card">
            <h4> Sector Insights</h4>
            <ul>
                <li>S&P 500 sector analysis</li>
                <li>Industry comparisons</li>
                <li>Crypto sector tracking</li>
                <li>Performance rankings</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)


def render_market_highlights():
    """Render current market highlights"""
    
    st.subheader("📈 Today's Market Highlights")
    
    # Sample market data (in production, this would be real data)
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown("""
        **🔥 Most Active**
        - TSLA: High volume trading
        - NVDA: Strong momentum
        - AAPL: Steady performance
        """)
    
    with col2:
        st.markdown("""
        **📊 Top Sectors**
        - Technology: Leading gains
        - Healthcare: Stable growth
        - Energy: Mixed signals
        """)
    
    with col3:
        st.markdown("""
        **₿ Crypto Watch**
        - BTC: Consolidating
        - ETH: Bullish sentiment
        - Market cap: Stable
        """)

def render_app_footer():
    """Render application footer"""
    # Disclaimer
    st.markdown("""
    ---
    ⚠️ **Disclaimer**: This platform provides information for educational purposes only. 
    Not financial advice. Always do your own research before making investment decisions.
    """)


if __name__ == "__main__":
    main()
