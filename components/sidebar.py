"""
Sidebar Component
Shared sidebar with navigation, filters, and help/info sections
"""

import streamlit as st
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple

# Import utilities
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from utils.constants import (
    TAB_NAMES, get_all_tickers, DEFAULT_TICKERS, 
    get_default_dates, SP500_SECTORS, CRYPTO_CATEGORIES
)

class NavigationSidebar:
    """Main navigation sidebar component"""
    
    def __init__(self):
        self.all_tickers = get_all_tickers()
    
    def render(self) -> str:
        """Render the navigation sidebar and return active tab"""
        
        # Initialize session state for active tab
        if 'active_tab' not in st.session_state:
            st.session_state.active_tab = "Home"
        
        # Navigation buttons
        active_tab = self._render_navigation_buttons()
        
        # Add separator
        st.sidebar.markdown("---")
        
        # Add global filters - always show date filters
        self._render_data_filters(active_tab)
        
        return active_tab
    
    def _render_navigation_buttons(self) -> str:
        """Render navigation info (removed broken buttons)"""
        
        # Initialize active tab for Home page
        if 'active_tab' not in st.session_state:
            st.session_state.active_tab = "Home"
        
        # Since this is the Home page, set active tab
        st.session_state.active_tab = "Home"
        
        return st.session_state.active_tab
    
    def _render_data_filters(self, active_tab=None):
        """Render data filters section"""
        st.sidebar.subheader("🔧 Data Filters")
        
        # Date range filters
        start_date, end_date = get_default_dates()
        
        start_date = st.sidebar.date_input(
            "Start Date", 
            value=start_date,
            max_value=datetime.now().date()
        )
        
        end_date = st.sidebar.date_input(
            "End Date", 
            value=end_date,
            max_value=datetime.now().date()
        )
        
        # Validate date range
        if start_date >= end_date:
            st.sidebar.error("Start date must be before end date.")
            
        # Store in session state
        st.session_state.start_date = start_date
        st.session_state.end_date = end_date
        
        # Recommendation count slider (only for specific tabs)
        if active_tab == "Stock Recommendations":
            recommendation_count = st.sidebar.slider(
                "Number of Recommendations", 
                min_value=1, 
                max_value=20, 
                value=5
            )
            st.session_state.recommendation_count = recommendation_count
    

class FilterSidebar:
    """Specialized filters for different pages"""
    
    @staticmethod
    def render_stock_search_filters() -> Dict:
        """Render filters specific to stock search page"""
        filters = {}
        
        # Search input
        search_input = st.sidebar.text_input(
            "Search Ticker or Company Name",
            help="Enter ticker symbol or company name to filter results"
        ).strip().lower()
        
        filters['search_input'] = search_input
        
        # Asset type filter
        asset_type = st.sidebar.radio(
            "Asset Type",
            ["All", "Stocks", "Crypto"],
            index=0
        )
        filters['asset_type'] = asset_type
        
        # Quick select buttons
        st.sidebar.subheader("Quick Select")
        
        col1, col2 = st.sidebar.columns(2)
        
        with col1:
            if st.button("📈 Popular", key="popular_stocks"):
                st.session_state.selected_ticker = DEFAULT_TICKERS[0]
        
        with col2:
            if st.button("🎲 Random", key="random_stock"):
                import random
                all_tickers = get_all_tickers()
                if all_tickers:
                    random_ticker = random.choice(list(all_tickers.keys()))
                    st.session_state.selected_ticker = random_ticker
        
        return filters
    
    @staticmethod
    def render_recommendations_filters() -> Dict:
        """Render filters specific to recommendations page"""
        filters = {}
        
        # Model settings
        st.sidebar.subheader("🤖 Model Settings")
        
        # Show metrics checkbox
        show_metrics = st.sidebar.checkbox(
            "Show Model Metrics (MAE, R²)",
            value=False,
            help="Display model accuracy metrics"
        )
        filters['show_metrics'] = show_metrics
        
        # Asset type selection
        asset_type = st.sidebar.radio(
            "Asset Type",
            ["Stocks", "Crypto", "Mixed"],
            index=0
        )
        filters['asset_type'] = asset_type
        
        # Sector filter for stocks
        if asset_type in ["Stocks", "Mixed"]:
            st.sidebar.subheader("📊 Sector Analysis")
            
            selected_sector = st.sidebar.selectbox(
                "Select Sector for Analysis",
                ["All Sectors"] + SP500_SECTORS,
                index=0
            )
            filters['selected_sector'] = selected_sector
        
        # Number of recommendations
        num_recommendations = st.sidebar.slider(
            "Number of Recommendations",
            min_value=3,
            max_value=25,
            value=10,
            help="Number of recommendations to generate"
        )
        filters['num_recommendations'] = num_recommendations
        
        # Advanced options
        with st.sidebar.expander("⚙️ Advanced Options"):
            use_fallback = st.checkbox(
                "Use Alpha Vantage Fallback",
                value=True,
                help="Use Alpha Vantage API as fallback when primary APIs fail"
            )
            filters['use_fallback'] = use_fallback
            
            cache_timeout = st.selectbox(
                "Cache Timeout",
                ["1 hour", "4 hours", "1 day"],
                index=1,
                help="How long to cache model results"
            )
            filters['cache_timeout'] = cache_timeout
        
        return filters
    
    @staticmethod
    def render_news_filters() -> Dict:
        """Render filters specific to news page"""
        filters = {}
        
        # Time range for news
        st.sidebar.subheader("📅 Time Range")
        
        time_range = st.sidebar.selectbox(
            "News Time Range",
            ["Last 24 hours", "Last 3 days", "Last week", "Last month"],
            index=1
        )
        filters['time_range'] = time_range
        
        # News sources
        st.sidebar.subheader("📰 News Sources")
        
        news_sources = st.sidebar.multiselect(
            "Select News Sources",
            ["All Sources", "Alpha Vantage", "EODHD", "Financial News"],
            default=["All Sources"]
        )
        filters['news_sources'] = news_sources
        
        # Sentiment filter
        sentiment_filter = st.sidebar.selectbox(
            "Filter by Sentiment",
            ["All", "Positive", "Negative", "Neutral"],
            index=0
        )
        filters['sentiment_filter'] = sentiment_filter
        
        # Keywords search
        keywords = st.sidebar.text_input(
            "Keywords (comma-separated)",
            help="Enter keywords to filter news articles"
        )
        if keywords:
            filters['keywords'] = [k.strip() for k in keywords.split(',')]
        else:
            filters['keywords'] = []
        
        # Number of articles
        max_articles = st.sidebar.slider(
            "Max Articles to Display",
            min_value=5,
            max_value=50,
            value=20
        )
        filters['max_articles'] = max_articles
        
        return filters

class SettingsSidebar:
    """Settings and preferences sidebar"""
    
    @staticmethod
    def render_settings() -> Dict:
        """Render settings panel (simplified - display and API preferences moved to Help & Info)"""
        settings = {}
        
        # Return empty settings dict since preferences moved to Help & Info
        return settings

class HelpSidebar:
    """Help and information sidebar"""
    
    @staticmethod
    def render_help():
        """Render help and information panel"""
        
        st.sidebar.markdown("---")
        st.sidebar.subheader("ℹ️ Help & Info")
        
        # Quick tips
        with st.sidebar.expander("💡 Quick Tips"):
            st.write("""
            **Navigation:**
            - Use buttons above to switch between sections
            - Filters apply automatically to your analysis
            
            **Stock Search:**
            - Search by ticker symbol (e.g., AAPL) or company name
            - Use date range to analyze different time periods
            
            **Recommendations:**
            - AI models analyze technical indicators
            - Green = Buy, Red = Sell, Yellow = Hold
            
            **News & Sentiment:**
            - Real-time news with sentiment analysis
            - Filter by keywords for specific topics
            """)
        
        # API Status
        with st.sidebar.expander("🔗 API Status"):
            # Check API availability
            try:
                import yfinance as yf
                yf_status = "✅ Available"
            except ImportError:
                yf_status = "❌ Not Available"
            
            try:
                # Check Alpha Vantage - look in parent directory first
                current_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
                sys.path.insert(0, current_dir)
                from alpha_vantage_fallback import AlphaVantageAPI
                av = AlphaVantageAPI()
                av_status = "✅ Available" if av.api_key else "⚠️ No API Key"
            except ImportError:
                av_status = "❌ Not Available"
            
            st.write(f"""
            **Data Sources:**
            - Yahoo Finance: {yf_status}
            - Alpha Vantage: {av_status}
            - CoinGecko: ✅ Available
            """)
        
        # Alpha Vantage API Testing Section
        with st.sidebar.expander("🧪 Alpha Vantage API"):
            try:
                # Import from parent directory
                current_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
                sys.path.insert(0, current_dir)
                from alpha_vantage_fallback import test_alpha_vantage_integration, AlphaVantageAPI
                
                # API Key Status
                av = AlphaVantageAPI()
                
                if av.api_key:
                    st.success("✅ API key found and configured")
                    
                    # Run tests button
                    if st.button("🧪 Run API Tests", key="alpha_vantage_test_btn"):
                        with st.spinner("Running API tests..."):
                            test_alpha_vantage_integration()
                    
                    # API info
                    st.markdown("**API Information:**")
                    st.write("• API key configured and ready to use")
                    st.write("• Click 'Run API Tests' to verify connectivity")
                    st.write("• Tests all major endpoints (stocks, news, crypto)")
                    
                else:
                    st.error("❌ No API key configured")
                    
                    st.markdown("**Setup Instructions:**")
                    st.write("**Add to .streamlit/secrets.toml:**")
                    st.code('alpha_vantage_api_key = "YOUR_KEY"', language="toml")
                    st.write("**Or set environment variable:**")
                    st.code('export ALPHA_VANTAGE_API_KEY="YOUR_KEY"')
                    st.markdown("[Get free API key →](https://www.alphavantage.co/support/#api-key)")
                    
            except ImportError:
                st.warning("⚠️ Alpha Vantage integration not available")
                st.markdown("**Installation Help:**")
                st.write("1. Install: `pip install alpha-vantage`")
                st.write("2. Ensure `alpha_vantage_fallback.py` exists")
                st.write("3. Get API key from Alpha Vantage")
        
        # API Preferences Section (moved from Settings)
        with st.sidebar.expander("🔧 API Preferences"):
            
            # Primary data source
            primary_data_source = st.selectbox(
                "Primary Data Source",
                ["Yahoo Finance", "Alpha Vantage"],
                index=0,
                key="help_primary_data_source"
            )
            
            # Fallback behavior
            enable_fallback = st.checkbox(
                "Enable API Fallback",
                value=True,
                help="Automatically try alternative APIs when primary fails",
                key="help_enable_fallback"
            )
            
            # Cache preferences
            cache_enabled = st.checkbox(
                "Enable Data Caching",
                value=True,
                help="Cache API responses to improve performance",
                key="help_cache_enabled"
            )
            
            # Store in session state for use by other components
            st.session_state['primary_data_source'] = primary_data_source
            st.session_state['enable_fallback'] = enable_fallback
            st.session_state['cache_enabled'] = cache_enabled
        
        # Version info
        with st.sidebar.expander("📋 Version Info"):
            st.write("""
            **Dollas & Divas v2.0**
            - Modular architecture
            - Multi-API support  
            - Enhanced AI recommendations
            - Real-time news & sentiment
            """)

# Utility functions
def get_sidebar_state() -> Dict:
    """Get current sidebar filter states"""
    return {
        'active_tab': st.session_state.get('active_tab', 'Home'),
        'start_date': st.session_state.get('start_date'),
        'end_date': st.session_state.get('end_date'),
        'recommendation_count': st.session_state.get('recommendation_count', 5),
        'selected_ticker': st.session_state.get('selected_ticker')
    }

def update_sidebar_state(updates: Dict):
    """Update sidebar state with new values"""
    for key, value in updates.items():
        st.session_state[key] = value

def render_main_sidebar() -> Tuple[str, Dict]:
    """Render the main sidebar and return active tab and filters"""
    
    # Initialize navigation sidebar
    nav_sidebar = NavigationSidebar()
    active_tab = nav_sidebar.render()
    
    # Add page-specific filters
    filters = {}
    
    if active_tab == "Stock/Crypto Search":
        filters = FilterSidebar.render_stock_search_filters()
    elif active_tab == "Stock Recommendations":
        filters = FilterSidebar.render_recommendations_filters()
    elif active_tab == "News & Sentiment":
        filters = FilterSidebar.render_news_filters()
    
    # Add help section (settings moved there)
    HelpSidebar.render_help()
    
    # Return filters only (settings now handled in Help & Info)
    return active_tab, filters

class SectorFilterSidebar:
    """Advanced sector filtering component"""
    
    @staticmethod
    def render_sector_filters() -> Dict:
        """Render sector filtering controls in sidebar"""
        
        st.sidebar.subheader("🏭 Sector Filters")
        
        # Multi-select for sectors
        from ..utils.constants import SP500_SECTORS
        from ..utils.data_fetcher import MarketDataFetcher
        
        selected_sectors = st.sidebar.multiselect(
            "Select Sectors",
            SP500_SECTORS,
            default=[],
            help="Choose one or more sectors to analyze"
        )
        
        # Exclude sectors option
        exclude_sectors = st.sidebar.multiselect(
            "Exclude Sectors", 
            SP500_SECTORS,
            default=[],
            help="Select sectors to exclude from analysis"
        )
        
        # Company limit
        company_limit = st.sidebar.slider(
            "Companies per Sector",
            min_value=3,
            max_value=20,
            value=5,
            help="Maximum number of companies to analyze per sector"
        )
        
        # Sort by option
        sort_option = st.sidebar.selectbox(
            "Sort Companies By",
            ["Alphabetical", "Company Name", "Market Cap (if available)"],
            index=0
        )
        
        # Show sector summary
        if st.sidebar.button("📊 Show Sector Summary"):
            try:
                fetcher = MarketDataFetcher()
                summary = fetcher.get_sector_summary()
                
                st.sidebar.markdown("**Sector Company Counts:**")
                for sector, info in summary.items():
                    st.sidebar.write(f"• {sector}: {info['count']} companies")
                    
            except Exception as e:
                st.sidebar.error(f"Could not load sector summary: {e}")
        
        return {
            'selected_sectors': selected_sectors,
            'exclude_sectors': exclude_sectors,
            'company_limit': company_limit,
            'sort_by': sort_option.lower().replace(' (if available)', '').replace(' ', '_')
        }
    
    @staticmethod 
    def apply_sector_filter(sector_filters: Dict):
        """Apply sector filters and return filtered companies"""
        
        try:
            from ..utils.data_fetcher import MarketDataFetcher
            
            fetcher = MarketDataFetcher()
            
            if sector_filters['selected_sectors']:
                # Filter by selected sectors
                filtered_df = fetcher.filter_companies_by_sector(
                    sectors=sector_filters['selected_sectors'],
                    exclude_sectors=sector_filters['exclude_sectors']
                )
                
                companies_by_sector = {}
                for sector in sector_filters['selected_sectors']:
                    companies = fetcher.get_companies_by_sector(
                        sector=sector,
                        limit=sector_filters['company_limit'],
                        sort_by=sector_filters['sort_by']
                    )
                    companies_by_sector[sector] = companies
                
                return companies_by_sector
                
            else:
                # No sector filter - return all or show message
                return {}
                
        except Exception as e:
            st.error(f"Error applying sector filters: {e}")
            return {}


