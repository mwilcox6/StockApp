"""
AI Sector Insights Page
AI recommendations by industry/sector with comprehensive analysis
"""

import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import sys
import os

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Import utilities and components
from utils.constants import SP500_SECTORS, CRYPTO_CATEGORIES, DEFAULT_TICKERS
from utils.sector_analysis import (
    SectorPerformanceAnalyzer, CryptoSectorAnalyzer,
    get_sector_rankings, get_top_sectors, compare_sectors
)
from utils.recommender import (
    StockRecommender, SectorAnalyzer, CryptoRecommender,
    generate_stock_recommendations, get_market_overview
)
from utils.formatting import DataFormatter, StyleFormatter
from components.charts import SectorCharts, RecommendationCharts
from components.ai_cards import (
    RecommendationCards, SectorInsightCards, ModelMetricsCards,
    display_recommendations_dashboard
)
from components.sidebar import get_sidebar_state, render_main_sidebar

# Helper function for safe numeric conversions
def safe_numeric(value, default=0):
    """Safely convert a value to numeric, handling strings and None values"""
    if value is None:
        return default
    if isinstance(value, (int, float)):
        return value
    if isinstance(value, str):
        try:
            # Handle percentage strings like "78%"
            if value.endswith('%'):
                return float(value[:-1])
            # Handle regular numeric strings
            return float(value) if '.' in value else int(value)
        except (ValueError, TypeError):
            return default
    return default

# Initialize components
sector_analyzer = SectorPerformanceAnalyzer()
crypto_analyzer = CryptoSectorAnalyzer()
stock_recommender = StockRecommender()
sector_charts = SectorCharts()
recommendation_charts = RecommendationCharts()

def main():
    """Main function for AI Sector Insights page"""
    
    # Page configuration
    st.set_page_config(
        page_title="AI Sector Insights - Dollas & Divas",
        page_icon="🏭",
        layout="wide"
    )
    
    # Render sidebar (for date filters, Alpha Vantage, etc.)
    try:
        active_tab, sidebar_filters = render_main_sidebar()
    except:
        # Fallback if sidebar has issues
        pass
    
    # Page title and description
    st.title("🏭 AI Sector Insights & Recommendations")
    st.markdown("""
    Advanced sector analysis and AI-powered investment recommendations:
    - **Comprehensive sector performance** analysis across S&P 500
    - **AI-driven stock recommendations** by industry
    - **Enhanced news sentiment** analysis (Alpha Vantage → EODHD → Finnhub → FMP)
    - **Cryptocurrency sector** analysis and trends
    - **Comparative insights** and investment opportunities
    """)
    
    # Render main interface
    render_sector_interface()

def render_sector_interface():
    """Render the main sector analysis interface"""
    
    # Create tabs for different analysis views
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "🏆 Sector Rankings",
        "📊 Detailed Analysis", 
        "🤖 AI Recommendations",
        "₿ Crypto Sectors",
        "⚖️ Sector Compare"
    ])
    
    with tab1:
        render_sector_rankings_tab()
    
    with tab2:
        render_detailed_analysis_tab()
    
    with tab3:
        render_ai_recommendations_tab()
    
    with tab4:
        render_crypto_sectors_tab()
    
    with tab5:
        render_sector_compare_tab()

def render_sector_rankings_tab():
    """Render sector performance rankings"""
    
    st.subheader("🏆 S&P 500 Sector Performance Rankings")
    
    # Loading and display controls
    col1, col2 = st.columns([3, 1])
    
    with col1:
        st.markdown("Real-time analysis of all S&P 500 sectors based on multiple factors including performance, AI predictions, news sentiment, and technical indicators.")
    
    with col2:
        if st.button("🔄 Refresh Rankings", help="Update sector analysis with latest data"):
            st.session_state.force_sector_refresh = True
            # Clear sector analysis cache to force refresh
            st.cache_data.clear()
            st.success("🔄 Data refreshed successfully!")
    
    # Load sector rankings
    with st.spinner("Analyzing all sectors... This may take a moment."):
        try:
            # Get comprehensive sector analysis
            sector_rankings = get_sector_rankings()
            
            
            if not sector_rankings:
                st.error("Unable to load sector data. Please try again later.")
                return
            
            # Display top sectors summary
            render_sector_rankings_summary(sector_rankings)
            
            # Sector performance visualization
            render_sector_charts(sector_rankings)
            
        except Exception as e:
            st.error(f"Error loading sector rankings: {str(e)}")
            st.info("Please try refreshing or check back later.")

def render_sector_rankings_summary(sector_rankings):
    """Render summary of sector rankings"""
    
    st.subheader("📈 Current Sector Leaders")
    
    # Top 5 sectors
    top_5 = sector_rankings[:5]
    
    for rank, (sector_name, score) in enumerate(top_5, 1):
        
        # Medal emojis for top 3
        medal = "🥇" if rank == 1 else "🥈" if rank == 2 else "🥉" if rank == 3 else f"{rank}."
        
        # Score color coding
        if score >= 75:
            score_color = "#28a745"
            performance_text = "Excellent"
        elif score >= 60:
            score_color = "#ffc107"
            performance_text = "Good"
        elif score >= 40:
            score_color = "#fd7e14"
            performance_text = "Fair"
        else:
            score_color = "#dc3545"
            performance_text = "Poor"
        
        # Create ranking card
        st.markdown(f"""
        <div style="
            display: flex;
            align-items: center;
            padding: 8px;
            margin-bottom: 6 px;
            border-radius: 6p x;
            background: linear-gradient(135deg, {score_color}10, #ffffff);
            border-left: 2px solid {score_color};
            box-shadow: 0 1px 2px rgba(0,0,0,0.1);
        ">
            <div style="font-size: 1.5em; margin-right: 16px; min-width: 50px;">
                {medal}
            </div>
            <div style="flex: 1;">
                <div style="font-size: 1.2em; font-weight: 600; margin-bottom: 4px;">
                    {sector_name}
                </div>
                <div style="color: #666; font-size: 0.9em;">
                    Performance Rating: <strong style="color: {score_color};">{performance_text}</strong>
                </div>
            </div>
            <div style="text-align: center; min-width: 80px;">
                <div style="font-size: 1.4em; font-weight: 600; color: {score_color};">
                    {score:.0f}
                </div>
                <div style="font-size: 0.8em; color: #666;">
                    Score
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)

def render_top_sectors_detailed(top_sectors):
    """Render detailed analysis for top sectors"""
    
    st.subheader("🔍 Top Sector Deep Dive")
    
    # Sector insight cards
    sector_cards = SectorInsightCards()
    
    for sector_data in top_sectors:
        if sector_data.get('status') == 'success':
            sector_cards.render_sector_card(
                sector_data['sector_name'],
                sector_data
            )

def render_sector_charts(sector_rankings):
    """Render sector performance charts"""
    
    st.subheader("📊 Sector Performance Visualization")
    
    # Chart type selection
    chart_type = st.selectbox(
        "Select Chart Type",
        ["Performance Bar Chart", "Performance Heatmap", "Trend Analysis"],
        index=0
    )
    
    try:
        # Prepare data for charts
        sector_data = {}
        for sector_name, score in sector_rankings:
            sector_data[sector_name] = {'overall_score': score}
        
        # Create appropriate chart
        if chart_type == "Performance Bar Chart":
            fig = sector_charts.plot_sector_performance(sector_data)
        elif chart_type == "Performance Heatmap":
            # Get detailed sector data for heatmap
            detailed_data = sector_analyzer.analyze_all_sectors()
            fig = sector_charts.plot_sector_heatmap(detailed_data)
        else:  # Trend Analysis
            detailed_data = sector_analyzer.analyze_all_sectors()
            fig = sector_charts.plot_sector_trends(detailed_data)
        
        st.plotly_chart(fig, use_container_width=True)
        
    except Exception as e:
        st.warning(f"Could not generate chart: {str(e)}")

def render_detailed_analysis_tab():
    """Render detailed sector analysis"""
    
    st.subheader("📊 Detailed Sector Analysis")
    
    # Sector selection
    col1, col2 = st.columns([3, 1])
    
    with col1:
        selected_sector = st.selectbox(
            "Select Sector for Detailed Analysis",
            SP500_SECTORS,
            index=0,
            help="Choose a sector to see comprehensive analysis"
        )
    
    with col2:
        analysis_depth = st.selectbox(
            "Analysis Depth",
            ["Comprehensive", "Deep Dive"],
            index=0,
            help="Comprehensive: Include stock analysis • Deep Dive: Add enhanced news sentiment analysis (with Finnhub fallback)"
        )
    
    if selected_sector:
        render_sector_deep_dive(selected_sector, analysis_depth)

def render_sector_deep_dive(sector_name, analysis_depth):
    """Render comprehensive analysis for a specific sector"""
    
    st.markdown("---")
    st.subheader(f"🔍 {sector_name} Deep Dive Analysis")
    
    with st.spinner(f"Analyzing {sector_name} sector..."):
        try:
            # Get detailed sector analysis
            sector_data = sector_analyzer.analyze_sector_detailed(sector_name)
            
            if sector_data.get('status') != 'success':
                st.error(f"Could not analyze {sector_name}: {sector_data.get('message', 'Unknown error')}")
                return
            
            # Display sector overview card
            sector_cards = SectorInsightCards()
            sector_cards.render_sector_card(sector_name, sector_data)
            
            # Detailed metrics
            render_sector_metrics_breakdown(sector_data)
            
            # Representative stocks analysis
            if analysis_depth in ["Comprehensive", "Deep Dive"]:
                render_sector_stocks_analysis(sector_name, sector_data)
            
            # News and sentiment analysis
            if analysis_depth == "Deep Dive":
                render_sector_news_analysis(sector_data)
            
        except Exception as e:
            st.error(f"Error analyzing {sector_name}: {str(e)}")

def render_sector_metrics_breakdown(sector_data):
    """Render detailed breakdown of sector metrics with collapsible sections"""
    
    # Performance metrics
    performance = sector_data.get('performance', {})
    recommendations = sector_data.get('recommendations', {})
    technical = sector_data.get('technical_indicators', {})
    news = sector_data.get('news_sentiment', {})
    
    # Quick overview with key metrics
    st.markdown("### 📊 Key Metrics Overview")
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        avg_return = performance.get('avg_1w_return', 0) if performance.get('status') != 'no_data' else 0
        st.metric("1W Return", f"{avg_return:.1f}%", delta=f"{avg_return:+.1f}%")
    
    with col2:
        buy_pct = recommendations.get('buy_percentage', 0) if recommendations.get('status') not in ['no_data', 'insufficient_data'] else 0
        st.metric("Buy Signals", f"{buy_pct:.0f}%")
    
    with col3:
        tech_score = technical.get('overall_technical_score', 0) if technical.get('status') != 'insufficient_data' else 0
        st.metric("Technical Score", f"{tech_score:.0f}/100")
    
    with col4:
        articles = news.get('articles_analyzed', 0) if news.get('status') not in ['no_news', 'error'] else 0
        st.metric("News Articles", articles)
    
    # Detailed breakdowns in collapsible sections
    with st.expander("📈 **Price Performance Details**", expanded=False):
        if performance.get('status') != 'no_data':
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("1 Day Return", f"{performance.get('avg_1d_return', 0):.2f}%")
                st.metric("Volatility", f"{performance.get('avg_volatility', 0):.2f}%")
        with col2:
            st.metric("1 Week Return", f"{performance.get('avg_1w_return', 0):.2f}%")
            st.metric("Stocks Analyzed", performance.get('stocks_analyzed', 0))
    with col3:
        st.metric("1 Month Return", f"{performance.get('avg_1m_return', 0):.2f}%")
        trend = performance.get('trend_direction', 'Unknown')
        st.write(f"**Trend:** {trend.title()}")
    # If no performance data, show info
    if performance.get('status') == 'no_data':
        st.info("📊 Performance data is currently unavailable for this sector.")
    
    with st.expander("🤖 **AI Recommendation Breakdown**", expanded=False):
        if recommendations.get('status') not in ['no_data', 'insufficient_data']:
            col1, col2 = st.columns(2)
            with col1:
                st.metric("Buy Signals", f"{recommendations.get('buy_signals', 0)}")
                st.metric("Hold Signals", f"{recommendations.get('hold_signals', 0)}")
                st.metric("Sell Signals", f"{recommendations.get('sell_signals', 0)}")
            with col2:
                st.metric("Buy Percentage", f"{recommendations.get('buy_percentage', 0):.1f}%")
                st.metric("Confidence Level", f"{recommendations.get('confidence', 0):.0f}%")
                sentiment = recommendations.get('sentiment', 'Unknown')
                st.markdown(f"**Overall Sentiment:** `{sentiment}`")
        else:
            st.info("🤖 AI recommendation data is currently being processed.")
    
    with st.expander("📊 **Technical Analysis Details**", expanded=False):
        if technical.get('status') != 'insufficient_data':
            col1, col2 = st.columns(2)
            with col1:
                st.metric("Average RSI", f"{technical.get('average_rsi', 0):.1f}")
                st.metric("Bullish MACD %", f"{technical.get('bullish_macd_percentage', 0):.0f}%")
            with col2:
                st.metric("Technical Score", f"{technical.get('overall_technical_score', 0):.0f}/100")
                st.write(f"**Analysis Status:** Active")
        else:
            st.info("📊 Technical analysis data is being compiled.")

def render_sector_stocks_analysis(sector_name, sector_data):
    """Render analysis of representative stocks in the sector with improved visual design"""
    
    representative_tickers = sector_data.get('representative_tickers', [])
    
    if not representative_tickers:
        st.info("No representative stocks available for analysis.")
        return
    
    # Generate recommendations for sector stocks
    with st.spinner("Analyzing sector stocks..."):
        try:
            recommendations = generate_stock_recommendations(representative_tickers[:5])
            
            if recommendations:
                # Quick summary header
                st.markdown("### 🏢 Individual Stock Analysis")
                
                # Summary metrics in a compact row
                col1, col2, col3, col4 = st.columns(4)
                
                buy_count = len([r for r in recommendations if 'Buy' in r.get('decision', '')])
                sell_count = len([r for r in recommendations if 'Sell' in r.get('decision', '')])
                hold_count = len(recommendations) - buy_count - sell_count
                
                with col1:
                    st.metric("🟢 Buy Signals", buy_count)
                with col2:
                    st.metric("🔴 Sell Signals", sell_count)
                with col3:
                    st.metric("🟡 Hold Signals", hold_count)
                with col4:
                    # Safely calculate average confidence using helper function
                    confidence_values = [safe_numeric(r.get('confidence', 0)) for r in recommendations]
                    confidence_values = [c for c in confidence_values if c > 0]  # Filter out zeros/invalid values
                    
                    avg_confidence = sum(confidence_values) / len(confidence_values) if confidence_values else 0
                    st.metric("📊 Avg Confidence", f"{avg_confidence:.0f}%")
                
                # Individual recommendations in collapsible sections
                with st.expander("📈 **Individual Stock Recommendations**", expanded=True):
                    # Create a more compact, card-style layout
                    for i, rec in enumerate(recommendations):
                        with st.container():
                            # Determine colors based on recommendation
                            if 'Buy' in rec.get('decision', ''):
                                border_color = "#28a745"  # Green
                                bg_color = "#28a74510"
                                emoji = "🟢"
                            elif 'Sell' in rec.get('decision', ''):
                                border_color = "#dc3545"  # Red
                                bg_color = "#dc354510"
                                emoji = "🔴"
                            else:
                                border_color = "#ffc107"  # Yellow
                                bg_color = "#ffc10710"
                                emoji = "🟡"
                            
                            # Compact stock card
                            st.markdown(f"""
                            <div style="
                                border-left: 4px solid {border_color};
                                background: {bg_color};
                                padding: 1rem;
                                margin: 0.5rem 0;
                                border-radius: 0 8px 8px 0;
                            ">
                                <div style="display: flex; justify-content: space-between; align-items: center;">
                                    <h4 style="margin: 0; color: #333;">{emoji} {rec.get('ticker', 'Unknown')}</h4>
                                    <span style="
                                        background-color: {border_color};
                                        color: white;
                                        padding: 0.25rem 0.75rem;
                                        border-radius: 15px;
                                        font-size: 0.9em;
                                        font-weight: 600;
                                    ">{rec.get('decision', 'Hold')}</span>
                                </div>
                            </div>
                            """, unsafe_allow_html=True)
                            
                            # Stock details in compact columns
                            col1, col2, col3, col4 = st.columns(4)
                            
                            with col1:
                                price = rec.get('price', 'N/A')
                                st.write(f"**Price:** ${price}" if isinstance(price, (int, float)) else f"**Price:** {price}")
                            
                            with col2:
                                target = rec.get('target_price', rec.get('price_target', 'N/A'))
                                st.write(f"**Target:** ${target:.2f}" if isinstance(target, (int, float)) else f"**Target:** {target}")
                            
                            with col3:
                                confidence = safe_numeric(rec.get('confidence', 0))
                                if confidence > 0:
                                    st.write(f"**Confidence:** {confidence:.0f}%")
                                else:
                                    st.write("**Confidence:** N/A")
                            
                            with col4:
                                risk = rec.get('risk_level', rec.get('risk', 'Medium'))
                                st.write(f"**Risk:** {risk}")
                            
                            # Reason in a subtle box
                            reason = rec.get('reason', rec.get('rationale', 'No detailed analysis available.'))
                            st.markdown(f"""
                            <div style="
                                background-color: #f8f9fa;
                                padding: 0.75rem;
                                border-radius: 6px;
                                margin: 0.5rem 0;
                                font-size: 0.9em;
                                color: #666;
                                border-left: 2px solid {border_color};
                            ">
                                <strong>Analysis:</strong> {reason}
                            </div>
                            """, unsafe_allow_html=True)
                            
                            if i < len(recommendations) - 1:
                                st.markdown("---")
            
        except Exception as e:
            st.warning(f"Could not analyze sector stocks: {str(e)}")

def render_sector_news_analysis(sector_data):
    """Render enhanced news and sentiment analysis for the sector with Finnhub fallback"""
    
    news_sentiment = sector_data.get('news_sentiment', {})
    
    if news_sentiment.get('status') in ['no_news', 'error']:
        with st.expander("📰 **Enhanced News & Sentiment Analysis**", expanded=False):
            st.info("📰 No recent news data available for this sector.")
            st.write("Checked multiple sources: Alpha Vantage → EODHD → Finnhub → FMP")
        return
    
    # Enhanced news analysis with collapsible detailed view
    st.markdown("### 📰 Enhanced News & Sentiment Analysis")
    
    # Show data source information
    data_source = news_sentiment.get('data_source', 'Unknown')
    if data_source != 'Unknown':
        st.caption(f"📡 **Data Source:** {data_source}")
    else:
        st.caption("📡 **Enhanced Coverage:** Alpha Vantage → EODHD → Finnhub → FMP fallback system")
    
    # Quick sentiment overview
        articles_count = news_sentiment.get('articles_analyzed', 0)
        avg_sentiment = news_sentiment.get('average_sentiment', 0)
        
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("📰 Articles Analyzed", articles_count)
    
    with col2:
        sentiment_color = "#28a745" if avg_sentiment > 0.1 else "#dc3545" if avg_sentiment < -0.1 else "#ffc107"
        st.metric("📊 Avg Sentiment", f"{avg_sentiment:.2f}")
    
    with col3:
        sentiment_label = "Positive" if avg_sentiment > 0.1 else "Negative" if avg_sentiment < -0.1 else "Neutral"
        st.metric("💭 Overall Tone", sentiment_label)
    
    # Detailed news breakdown in collapsible section
    with st.expander("📈 **Detailed News Analysis**", expanded=False):
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("**📊 Sentiment Breakdown**")
        
        # Sentiment breakdown
        pos_articles = news_sentiment.get('positive_articles', 0)
        neg_articles = news_sentiment.get('negative_articles', 0)
        neu_articles = news_sentiment.get('neutral_articles', 0)
        
        # Create a visual breakdown
        if articles_count > 0:
            pos_pct = (pos_articles / articles_count) * 100 if articles_count > 0 else 0
            neg_pct = (neg_articles / articles_count) * 100 if articles_count > 0 else 0
            neu_pct = (neu_articles / articles_count) * 100 if articles_count > 0 else 0
            
            st.metric("🟢 Positive Articles", f"{pos_articles} ({pos_pct:.0f}%)")
            st.metric("🔴 Negative Articles", f"{neg_articles} ({neg_pct:.0f}%)")
            st.metric("🟡 Neutral Articles", f"{neu_articles} ({neu_pct:.0f}%)")
        else:
            st.info("No sentiment breakdown available.")
    
    with col2:
        st.markdown("**📑 Recent Headlines**")
        
        top_articles = news_sentiment.get('top_articles', [])
        
        if top_articles:
            for i, article in enumerate(top_articles[:5], 1):
                title = article.get('title', 'No Title')
                url = article.get('url', '')
                sentiment = article.get('sentiment', 0)
                
                # Color code based on sentiment
                if sentiment > 0.1:
                    emoji = "🟢"
                elif sentiment < -0.1:
                    emoji = "🔴"
                else:
                    emoji = "🟡"
                
                if url:
                    st.markdown(f"{emoji} [{title[:70]}...]({url})")
                else:
                    st.write(f"{emoji} {title[:70]}...")
                
                if i < min(len(top_articles), 5):
                    st.markdown("<hr style='margin: 0.5rem 0; border: 1px solid #eee;'>", unsafe_allow_html=True)
        else:
            st.info("📰 No article details available.")

def render_ai_recommendations_tab():
    """Render AI-powered investment recommendations"""
    
    st.subheader("🤖 AI Investment Recommendations")
    
    # Recommendation settings
    col1, col2, col3 = st.columns(3)
    
    with col1:
        recommendation_type = st.selectbox(
            "Recommendation Type",
            ["Cross-Sector Analysis", "Sector-Specific", "Market Overview"],
            index=0
        )
    
    with col2:
        risk_tolerance = st.selectbox(
            "Risk Tolerance",
            ["Conservative", "Moderate", "Aggressive"],
            index=1
        )
    
    with col3:
        time_horizon = st.selectbox(
            "Time Horizon",
            ["Short-term (1-3 months)", "Medium-term (3-12 months)", "Long-term (1+ years)"],
            index=1
        )
    
    # Sector-specific selection (show when sector-specific is selected)
    selected_sector = None
    if recommendation_type == "Sector-Specific":
        st.markdown("---")
        st.markdown("**🏢 Sector Selection**")
        
        col1, col2 = st.columns([3, 1])
        
        with col1:
            selected_sector = st.selectbox(
                "Select Industry Sector for Analysis",
                SP500_SECTORS,
                index=0,
                key="sector_rec_selector",
                help="Choose a specific sector to get targeted AI recommendations"
            )
        
        with col2:
            st.markdown("<br>", unsafe_allow_html=True)  # Add spacing
            auto_generate = st.checkbox(
                "Auto-generate on sector change", 
                value=True,
                key="auto_generate_sector"
        )
    
    # Generate recommendations
    should_generate = False
    
    if recommendation_type == "Sector-Specific":
        # For sector-specific, generate automatically when sector is selected (if auto-generate is on)
        if selected_sector and st.session_state.get("auto_generate_sector", True):
            should_generate = True
        elif selected_sector and st.button("🚀 Generate Sector Recommendations", key="generate_sector"):
            should_generate = True
    else:
        # For other types, use the generate button
        if st.button("🚀 Generate AI Recommendations", key="generate_general"):
            should_generate = True
    
    if should_generate:
        render_ai_recommendation_results(recommendation_type, risk_tolerance, time_horizon, selected_sector)

def render_ai_recommendation_results(rec_type, risk_tolerance, time_horizon, selected_sector=None):
    """Generate and display AI recommendations"""
    
    with st.spinner("AI is analyzing market conditions and generating recommendations..."):
        try:
            if rec_type == "Cross-Sector Analysis":
                # Get recommendations from multiple sectors
                tickers = DEFAULT_TICKERS + ["NVDA", "GOOGL", "JPM", "JNJ", "XOM"]
                st.info(f"🔍 **Analysis Type:** Cross-sector analysis using diversified portfolio approach")
                
            elif rec_type == "Sector-Specific":
                # Focus on specific sector using the pre-selected sector
                if not selected_sector:
                    st.error("Please select a sector for sector-specific analysis.")
                    return
                
                st.info(f"🏢 **Analysis Type:** Sector-specific analysis for **{selected_sector}** industry")
                
                sector_analyzer_obj = SectorAnalyzer()
                sector_tickers = sector_analyzer_obj.analyze_sector(selected_sector, 8)
                tickers = [rec['ticker'] for rec in sector_tickers] if sector_tickers else DEFAULT_TICKERS
                
                # Add some sector context
                if sector_tickers:
                    st.success(f"✅ Found {len(tickers)} companies in {selected_sector} sector for analysis")
                else:
                    st.warning(f"⚠️ Using default tickers as fallback for {selected_sector} sector")
                    
            else:  # Market Overview
                # Broad market analysis
                tickers = ["SPY", "QQQ", "IWM", "VTI"] + DEFAULT_TICKERS[:3]
                st.info(f"📊 **Analysis Type:** Broad market overview using major ETFs and indices")
            
            # Generate recommendations
            recommendations = generate_stock_recommendations(tickers[:8])  # Limit for performance
            
            if recommendations:
                # Display comprehensive dashboard
                display_recommendations_dashboard(recommendations)
                
                # Market overview insights
                render_market_insights(recommendations)
                
                # Risk assessment based on tolerance
                render_risk_assessment(recommendations, risk_tolerance)
            else:
                st.error("Could not generate recommendations. Please try again.")
        
        except Exception as e:
            st.error(f"Error generating recommendations: {str(e)}")

def render_market_insights(recommendations):
    """Render market insights based on recommendations"""
    
    st.subheader("🌐 Market Insights")
    
    # Calculate market metrics
    total_recs = len(recommendations)
    buy_count = len([r for r in recommendations if 'Buy' in r.get('decision', '')])
    sell_count = len([r for r in recommendations if 'Sell' in r.get('decision', '')])
    
    # Market sentiment
    if buy_count > sell_count:
        market_sentiment = "Bullish 📈"
        sentiment_color = "#28a745"
    elif sell_count > buy_count:
        market_sentiment = "Bearish 📉"
        sentiment_color = "#dc3545"
    else:
        market_sentiment = "Neutral ➡️"
        sentiment_color = "#6c757d"
    
    # Display insights
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown(f"**Market Sentiment:** <span style='color: {sentiment_color}; font-weight: 600;'>{market_sentiment}</span>", unsafe_allow_html=True)
    
    with col2:
        bullish_pct = (buy_count / total_recs) * 100 if total_recs > 0 else 0
        st.write(f"**Bullish Signals:** {bullish_pct:.0f}% ({buy_count}/{total_recs})")
    
    with col3:
        bearish_pct = (sell_count / total_recs) * 100 if total_recs > 0 else 0
        st.write(f"**Bearish Signals:** {bearish_pct:.0f}% ({sell_count}/{total_recs})")
    
    # Investment recommendations
    st.markdown("### 💡 AI Investment Insights")
    
    insights = []
    
    if bullish_pct > 60:
        insights.append("🟢 **Strong buying opportunity detected across multiple sectors**")
    elif bullish_pct > 40:
        insights.append("🟡 **Selective buying opportunities in certain sectors**")
    
    if bearish_pct > 40:
        insights.append("🔴 **Exercise caution - consider defensive positions**")
    
    if bullish_pct < 30 and bearish_pct < 30:
        insights.append("⚪ **Market in consolidation phase - wait for clearer signals**")
    
    for insight in insights:
        st.markdown(insight)

def render_risk_assessment(recommendations, risk_tolerance):
    """Render risk assessment based on tolerance"""
    
    st.subheader("⚖️ Risk Assessment")
    
    # Filter recommendations based on risk tolerance
    if risk_tolerance == "Conservative":
        suitable_recs = [r for r in recommendations if r.get('decision') in ['Buy', 'Hold']]
        risk_message = "Focusing on stable, lower-risk opportunities with steady growth potential."
    elif risk_tolerance == "Aggressive":
        suitable_recs = [r for r in recommendations if r.get('decision') == 'Buy']
        risk_message = "Highlighting high-growth potential opportunities with higher volatility."
    else:  # Moderate
        suitable_recs = recommendations
        risk_message = "Balanced approach considering both growth and stability factors."
    
    st.info(f"🎯 **{risk_tolerance} Strategy:** {risk_message}")
    
    if suitable_recs:
        st.markdown(f"**Recommendations matching your risk profile:** {len(suitable_recs)}")
        
        # Display filtered recommendations
        rec_cards = RecommendationCards()
        rec_cards.render_recommendation_grid(suitable_recs[:4], columns=2)
    else:
        st.warning("No recommendations match your current risk tolerance. Consider adjusting parameters.")

def render_crypto_sectors_tab():
    """Render cryptocurrency sector analysis using yfinance data"""
    
    st.subheader("₿ Cryptocurrency Sector Analysis")
    st.markdown("*Powered by Yahoo Finance Real-Time Crypto Data*")
    
    # Data source indicator
    col1, col2 = st.columns([3, 1])
    
    with col1:
        st.markdown("Real-time analysis of major cryptocurrency categories using **Yahoo Finance (yfinance)** for reliable pricing and volume data.")
        st.info("📊 **Data Source:** Yahoo Finance provides free, reliable crypto market data without API keys required.")
    
    with col2:
        if st.button("🔄 Refresh Analysis", help="Update crypto analysis with latest market data"):
            st.session_state.crypto_refresh = True
            st.cache_data.clear()
    
    # Load crypto sector analysis
    with st.spinner("Fetching real-time crypto data from Yahoo Finance..."):
        try:
            crypto_analysis = crypto_analyzer.analyze_crypto_categories()
            
            if crypto_analysis:
                render_crypto_sector_results(crypto_analysis)
            else:
                st.warning("⚠️ Crypto sector data not available at the moment.")
                with st.expander("🔧 Troubleshooting", expanded=False):
                    st.write("**Possible issues:**")
                    st.write("- Network connectivity issues")
                    st.write("- Yahoo Finance temporary outage")
                    st.write("- Invalid crypto symbols")
                    st.write("- Rate limiting from Yahoo Finance")
                
        except Exception as e:
            st.error(f"Error loading crypto analysis: {str(e)}")
            st.info("💡 **Tip:** Try refreshing in a few minutes if you're experiencing rate limits.")

def render_crypto_sector_results(crypto_analysis):
    """Render enhanced crypto sector analysis results from Yahoo Finance"""
    
    valid_categories = {k: v for k, v in crypto_analysis.items() if v.get('status') == 'success'}
    error_categories = {k: v for k, v in crypto_analysis.items() if v.get('status') != 'success'}
    
    # Show data source confirmation with success rate
    if valid_categories:
        total_categories = len(valid_categories) + len(error_categories)
        # Safely calculate total tokens using helper function
        total_tokens_analyzed = sum([safe_numeric(cat.get('coins_analyzed', 0)) for cat in valid_categories.values()])
        st.success(f"✅ Successfully analyzed {len(valid_categories)}/{total_categories} crypto categories ({total_tokens_analyzed} tokens) using Yahoo Finance")
        
        # Show data availability info
        if error_categories and len(error_categories) < len(valid_categories):
            st.info(f"💡 Some tokens may have limited data availability - showing results for {total_tokens_analyzed} tokens with reliable data.")
    elif error_categories:
        st.warning(f"⚠️ {len(error_categories)} categories had data issues")
    
    if not valid_categories:
        st.info("📊 No crypto sector data available from Yahoo Finance at the moment.")
        if error_categories:
            with st.expander("🔍 View Error Details", expanded=False):
                for category, error_data in error_categories.items():
                    st.write(f"**{category}:** {error_data.get('message', 'Unknown error')}")
        return
    
    # Sector performance overview cards
    st.markdown("### 📊 Real-Time Crypto Sector Performance")
    
    # Sort categories by performance score
    sorted_categories = sorted(valid_categories.items(), 
                             key=lambda x: x[1].get('performance_score', 0), 
                             reverse=True)
    
    for category, data in sorted_categories:
        # Create enhanced category card
        with st.container():
            # Header with performance indicators
            col1, col2 = st.columns([3, 1])
        
        with col1:
                # Category name with trend indicator
                trend = data.get('trend_direction', 'neutral')
                trend_emoji = "🚀" if trend == 'bullish' else "📉" if trend == 'bearish' else "➡️"
                
                st.markdown(f"""
                <div style="
                    background: linear-gradient(90deg, {'#28a74515' if trend == 'bullish' else '#dc354515' if trend == 'bearish' else '#ffc10715'}, transparent);
                    padding: 0.75rem;
                    border-left: 4px solid {'#28a745' if trend == 'bullish' else '#dc3545' if trend == 'bearish' else '#ffc107'};
                    border-radius: 0 8px 8px 0;
                    margin-bottom: 1rem;
                ">
                    <h4 style="margin: 0; color: #333;">{trend_emoji} {category.replace('-', ' ').title()}</h4>
                    <small style="color: #666;">Data Source: Yahoo Finance • Last Updated: {data.get('last_updated', 'Unknown')}</small>
                </div>
                """, unsafe_allow_html=True)
        
        with col2:
                # Performance score badge
                score = data.get('performance_score', 0)
                score_color = "#28a745" if score >= 70 else "#ffc107" if score >= 40 else "#dc3545"
                st.markdown(f"""
                <div style="
                    background-color: {score_color};
                    color: white;
                    padding: 0.5rem 1rem;
                    border-radius: 20px;
                    text-align: center;
                    font-weight: 600;
                    margin-bottom: 1rem;
                ">
                    Score: {score:.0f}/100
                </div>
                """, unsafe_allow_html=True)

        # Key metrics row
        col1, col2, col3, col4, col5 = st.columns(5)

        with col1:
            weekly_return = data.get('avg_weekly_return', 0)
            delta_color = "normal" if weekly_return >= 0 else "inverse"
            st.metric("7-Day Return", f"{weekly_return:.1f}%", delta=f"{weekly_return:+.1f}%")

        with col2:
            monthly_return = data.get('avg_monthly_return', 0)
            st.metric("30-Day Return", f"{monthly_return:.1f}%")
        
        with col3:
            volatility = data.get('avg_volatility', 0)
            risk_level = data.get('risk_level', 'Unknown')
            st.metric(f"Risk ({risk_level.title()})", f"{volatility:.1f}%")
        
        with col4:
            coins_analyzed = data.get('coins_analyzed', 0)
            st.metric("Tokens Analyzed", coins_analyzed)

        with col5:
            total_volume = data.get('total_volume', 0)
            if total_volume > 0:
                volume_display = f"${total_volume/1e9:.1f}B" if total_volume > 1e9 else f"${total_volume/1e6:.1f}M"
                st.metric("24h Volume", volume_display)
            else:
                st.metric("24h Volume", "N/A")

        # Detailed analysis in collapsible section
        with st.expander(f"📈 **{category.replace('-', ' ').title()} Deep Dive**", expanded=False):

            # Top and worst performers
            col1, col2 = st.columns(2)

            with col1:
                st.markdown("**🏆 Top Performers**")
                top_performers = data.get('top_performers', [])
                for i, coin in enumerate(top_performers[:3], 1):
                    return_val = coin.get('weekly_return', 0)
                    color = "#28a745" if return_val > 0 else "#dc3545"
                    st.markdown(f"{i}. **{coin.get('symbol', 'Unknown')}**: "
                                f"<span style='color: {color};'>{return_val:+.1f}%</span> "
                                f"(${coin.get('current_price', 0):.4f})", unsafe_allow_html=True)

            with col2:
                st.markdown("**📉 Worst Performers**")
                worst_performers = data.get('worst_performers', [])
                for i, coin in enumerate(worst_performers[:2], 1):
                    return_val = coin.get('weekly_return', 0)
                    color = "#28a745" if return_val > 0 else "#dc3545"
                    st.markdown(f"{i}. **{coin.get('symbol', 'Unknown')}**: "
                                f"<span style='color: {color};'>{return_val:+.1f}%</span> "
                                f"(${coin.get('current_price', 0):.4f})", unsafe_allow_html=True)

            # All tokens performance table
            st.markdown("**📊 Complete Token Analysis**")
            performance_data = data.get('performance_data', [])
            
            if performance_data:
                # Create performance DataFrame
                perf_df = pd.DataFrame(performance_data)
                
                # Rename columns for better display
                display_df = perf_df.copy()
                display_df = display_df.rename(columns={
                    'symbol': 'Token',
                    'current_price': 'Price (USD)',
                    'weekly_return': '7-Day Return (%)',
                    'monthly_return': '30-Day Return (%)',
                    'volatility': 'Volatility (%)',
                    'volume': '24h Volume'
                })

                # Format numeric columns
                display_df['Price (USD)'] = display_df['Price (USD)'].apply(lambda x: f"${x:.4f}")
                display_df['7-Day Return (%)'] = display_df['7-Day Return (%)'].apply(lambda x: f"{x:+.1f}%")
                display_df['30-Day Return (%)'] = display_df['30-Day Return (%)'].apply(lambda x: f"{x:+.1f}%")
                display_df['Volatility (%)'] = display_df['Volatility (%)'].apply(lambda x: f"{x:.1f}%")

                # Format volume
                def format_volume(vol):
                    if vol > 1e9:
                        return f"${vol/1e9:.1f}B"
                    elif vol > 1e6:
                        return f"${vol/1e6:.1f}M"
                    elif vol > 1e3:
                        return f"${vol/1e3:.1f}K"
                    else:
                        return f"${vol:.0f}" if vol > 0 else "N/A"

                display_df['24h Volume'] = display_df['24h Volume'].apply(format_volume)
                
                st.dataframe(
                    display_df[['Token', 'Price (USD)', '7-Day Return (%)', '30-Day Return (%)', 'Volatility (%)', '24h Volume']],
                    use_container_width=True,
                    hide_index=True
                )
            else:
                st.info("📊 No detailed performance data available.")

        # Add separator between categories
        st.markdown("---")

def render_sector_compare_tab():
    """Render sector comparison functionality"""
    
    st.subheader("⚖️ Sector Comparison Tool")
    
    # Sector selection for comparison
    col1, col2 = st.columns(2)
    
    with col1:
        sector1 = st.selectbox(
            "Select First Sector",
            SP500_SECTORS,
            index=0,
            key="sector1"
        )
    
    with col2:
        sector2 = st.selectbox(
            "Select Second Sector",
            SP500_SECTORS,
            index=1,
            key="sector2"
        )
    
    # Comparison controls
    comparison_aspects = st.multiselect(
        "Select Comparison Aspects",
        ["Performance", "AI Recommendations", "Technical Indicators", "News Sentiment", "Risk Metrics"],
        default=["Performance", "AI Recommendations"]
    )
    
    if st.button("🔍 Compare Sectors") and sector1 != sector2:
        render_sector_comparison_results(sector1, sector2, comparison_aspects)
    elif sector1 == sector2:
        st.warning("Please select two different sectors to compare.")

def render_sector_comparison_results(sector1, sector2, aspects):
    """Render sector comparison results"""
    
    st.markdown("---")
    st.subheader(f"⚖️ {sector1} vs {sector2}")
    
    with st.spinner("Comparing sectors..."):
        try:
            # Get comparison data
            comparison = compare_sectors(sector1, sector2)
            
            if not comparison:
                st.error("Could not load comparison data.")
                return
            
            data1 = comparison['sector1']
            data2 = comparison['sector2']
            comparison_result = comparison['comparison']
            
            # Display winner
            winner = comparison_result['performance_winner']
            score_diff = comparison_result['score_difference']
            
            st.success(f"🏆 **Winner:** {winner} (by {score_diff:.1f} points)")
            
            # Side-by-side comparison
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown(f"### {sector1}")
                if data1.get('status') == 'success':
                    render_sector_comparison_card(data1)
                else:
                    st.error("Data unavailable")
            
            with col2:
                st.markdown(f"### {sector2}")
                if data2.get('status') == 'success':
                    render_sector_comparison_card(data2)
                else:
                    st.error("Data unavailable")
            
            # Detailed comparison table
            render_comparison_table(data1, data2, aspects)
            
        except Exception as e:
            st.error(f"Comparison failed: {str(e)}")

def render_sector_comparison_card(sector_data):
    """Render individual sector card for comparison"""
    
    overall_score = sector_data.get('overall_score', 0)
    companies_analyzed = sector_data.get('companies_analyzed', 0)
    
    # Performance
    performance = sector_data.get('performance', {})
    weekly_return = performance.get('avg_1w_return', 0)
    
    # Recommendations  
    recommendations = sector_data.get('recommendations', {})
    buy_percentage = recommendations.get('buy_percentage', 0)
    
    # Display metrics
    st.metric("Overall Score", f"{overall_score:.0f}/100")
    st.metric("1W Return", f"{weekly_return:.1f}%")
    st.metric("Buy Signals", f"{buy_percentage:.0f}%")
    st.metric("Companies", companies_analyzed)

def render_comparison_table(data1, data2, aspects):
    """Render detailed comparison table"""
    
    st.subheader("📊 Detailed Comparison")
    
    # Create comparison DataFrame
    comparison_data = {
        'Metric': [],
        data1.get('sector_name', 'Sector 1'): [],
        data2.get('sector_name', 'Sector 2'): []
    }
    
    # Overall scores
    comparison_data['Metric'].append('Overall Score')
    comparison_data[data1.get('sector_name', 'Sector 1')].append(f"{data1.get('overall_score', 0):.0f}/100")
    comparison_data[data2.get('sector_name', 'Sector 2')].append(f"{data2.get('overall_score', 0):.0f}/100")
    
    # Performance metrics
    if 'Performance' in aspects:
        perf1 = data1.get('performance', {})
        perf2 = data2.get('performance', {})
        
        comparison_data['Metric'].append('1W Return')
        comparison_data[data1.get('sector_name', 'Sector 1')].append(f"{perf1.get('avg_1w_return', 0):.1f}%")
        comparison_data[data2.get('sector_name', 'Sector 2')].append(f"{perf2.get('avg_1w_return', 0):.1f}%")
        
        comparison_data['Metric'].append('Volatility')
        comparison_data[data1.get('sector_name', 'Sector 1')].append(f"{perf1.get('avg_volatility', 0):.1f}%")
        comparison_data[data2.get('sector_name', 'Sector 2')].append(f"{perf2.get('avg_volatility', 0):.1f}%")
    
    # AI Recommendations
    if 'AI Recommendations' in aspects:
        rec1 = data1.get('recommendations', {})
        rec2 = data2.get('recommendations', {})
        
        comparison_data['Metric'].append('Buy Percentage')
        comparison_data[data1.get('sector_name', 'Sector 1')].append(f"{rec1.get('buy_percentage', 0):.0f}%")
        comparison_data[data2.get('sector_name', 'Sector 2')].append(f"{rec2.get('buy_percentage', 0):.0f}%")
        
        comparison_data['Metric'].append('AI Confidence')
        comparison_data[data1.get('sector_name', 'Sector 1')].append(f"{rec1.get('confidence', 0):.0f}%")
        comparison_data[data2.get('sector_name', 'Sector 2')].append(f"{rec2.get('confidence', 0):.0f}%")
    
    # Create and display DataFrame
    comparison_df = pd.DataFrame(comparison_data)
    st.dataframe(comparison_df, use_container_width=True)

if __name__ == "__main__":
    main()


