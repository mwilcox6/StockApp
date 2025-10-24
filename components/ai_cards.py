"""
AI Cards Component
Formatted recommendation panels and AI model result displays
"""

import streamlit as st
import pandas as pd
from typing import Dict, List, Optional, Any
import plotly.graph_objects as go

# Import utilities
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from utils.formatting import StyleFormatter, DataFormatter, create_progress_bar
from utils.constants import CHART_CONFIG

class RecommendationCards:
    """Display AI recommendation results as cards"""
    
    def __init__(self):
        self.style_formatter = StyleFormatter()
        self.data_formatter = DataFormatter()
    
    def render_recommendation_card(self, recommendation: Dict, 
                                 show_details: bool = True) -> None:
        """Render a single recommendation as a card"""
        
        ticker = recommendation.get('ticker', 'N/A')
        decision = recommendation.get('decision', 'N/A')
        current = recommendation.get('current', 'N/A')
        predicted = recommendation.get('predicted', 'N/A')
        reason = recommendation.get('reason', 'No reason provided')
        
        # Color mapping for decisions
        color_map = {
            'Buy': '#28a745',
            'Strong Buy': '#198754',
            'Sell': '#dc3545',
            'Strong Sell': '#b02a37',
            'Hold': '#ffc107',
            'Error': '#6c757d',
            'Insufficient Data': '#6c757d'
        }
        
        decision_color = color_map.get(decision, '#6c757d')
        
        # Card container with styling
        st.markdown(f"""
        <div style="
            border: 2px solid {decision_color};
            border-radius: 12px;
            padding: 20px;
            margin-bottom: 16px;
            background: linear-gradient(135deg, {decision_color}08, #ffffff);
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
        ">
        """, unsafe_allow_html=True)
        
        # Header with ticker and decision
        col1, col2 = st.columns([2, 1])
        
        with col1:
            st.markdown(f"""
            <h3 style="margin: 0; color: #333; font-size: 1.4em;">
                📈 {ticker}
            </h3>
            """, unsafe_allow_html=True)
        
        with col2:
            # Decision badge
            st.markdown(f"""
            <div style="text-align: right;">
                <span style="
                    background-color: {decision_color};
                    color: white;
                    padding: 8px 16px;
                    border-radius: 20px;
                    font-weight: 600;
                    font-size: 0.9em;
                    display: inline-block;
                ">
                    {decision}
                </span>
            </div>
            """, unsafe_allow_html=True)
        
        # Price information
        st.markdown("---")
        
        price_col1, price_col2 = st.columns(2)
        
        with price_col1:
            st.markdown(f"""
            <div>
                <div style="color: #666; font-size: 0.8em; margin-bottom: 4px;">Current Price</div>
                <div style="font-size: 1.2em; font-weight: 600; color: #333;">{current}</div>
            </div>
            """, unsafe_allow_html=True)
        
        with price_col2:
            st.markdown(f"""
            <div>
                <div style="color: #666; font-size: 0.8em; margin-bottom: 4px;">Predicted Price</div>
                <div style="font-size: 1.2em; font-weight: 600; color: {decision_color};">{predicted}</div>
            </div>
            """, unsafe_allow_html=True)
        
        # Reason/Details
        if show_details and reason:
            st.markdown("---")
            st.markdown(f"""
            <div style="margin-top: 12px;">
                <div style="color: #666; font-size: 0.8em; margin-bottom: 6px;">
                    <strong>Analysis:</strong>
                </div>
                <div style="color: #555; font-size: 0.9em; line-height: 1.4;">
                    {reason}
                </div>
            </div>
            """, unsafe_allow_html=True)
        
        st.markdown("</div>", unsafe_allow_html=True)
    
    def render_recommendation_grid(self, recommendations: List[Dict], 
                                 columns: int = 2) -> None:
        """Render recommendations in a grid layout"""
        
        if not recommendations:
            st.info("No recommendations available.")
            return
        
        # Create columns
        cols = st.columns(columns)
        
        for idx, rec in enumerate(recommendations):
            col_idx = idx % columns
            
            with cols[col_idx]:
                self.render_recommendation_card(rec)
    
    def render_recommendation_summary(self, recommendations: List[Dict]) -> None:
        """Render summary statistics for recommendations"""
        
        if not recommendations:
            return
        
        # Count decisions
        decisions = [rec.get('decision', 'Unknown') for rec in recommendations]
        decision_counts = pd.Series(decisions).value_counts()
        
        # Summary metrics
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            buy_count = decision_counts.get('Buy', 0) + decision_counts.get('Strong Buy', 0)
            st.metric("Buy Signals", buy_count)
        
        with col2:
            sell_count = decision_counts.get('Sell', 0) + decision_counts.get('Strong Sell', 0)
            st.metric("Sell Signals", sell_count)
        
        with col3:
            hold_count = decision_counts.get('Hold', 0)
            st.metric("Hold Signals", hold_count)
        
        with col4:
            total_analyzed = len([r for r in recommendations if r.get('decision') not in ['Error', 'Insufficient Data']])
            st.metric("Total Analyzed", total_analyzed)
        
        # Recommendation distribution chart
        if len(decision_counts) > 0:
            self._render_distribution_chart(decision_counts)
    
    def _render_distribution_chart(self, decision_counts: pd.Series) -> None:
        """Render recommendation distribution pie chart"""
        
        colors = {
            'Buy': '#28a745',
            'Strong Buy': '#198754',
            'Sell': '#dc3545',
            'Strong Sell': '#b02a37',
            'Hold': '#ffc107',
            'Error': '#6c757d',
            'Insufficient Data': '#adb5bd'
        }
        
        fig = go.Figure(data=[
            go.Pie(
                labels=decision_counts.index,
                values=decision_counts.values,
                hole=0.4,
                marker_colors=[colors.get(label, '#6c757d') for label in decision_counts.index],
                textinfo='label+percent',
                hovertemplate='<b>%{label}</b><br>Count: %{value}<br>Percentage: %{percent}<extra></extra>'
            )
        ])
        
        fig.update_layout(
            title="Recommendation Distribution",
            height=300,
            showlegend=True,
            template="plotly_white"
        )
        
        st.plotly_chart(fig, use_container_width=True)

class ModelMetricsCards:
    """Display model performance metrics as cards"""
    
    def __init__(self):
        pass
    
    def render_model_metrics(self, metrics: Dict, model_name: str = "ML Model") -> None:
        """Render model performance metrics"""
        
        st.subheader(f"📊 {model_name} Performance")
        
        # Extract metrics
        mae = metrics.get('mae', 0)
        r2 = metrics.get('r2', 0)
        rmse = metrics.get('rmse', 0)
        accuracy = metrics.get('accuracy', 0)
        
        # Metrics cards
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            self._render_metric_card("MAE", f"{mae:.2f}", "Lower is better", mae <= 5)
        
        with col2:
            r2_percentage = r2 * 100 if r2 else 0
            self._render_metric_card("R²", f"{r2_percentage:.1f}%", "Higher is better", r2 >= 0.7)
        
        with col3:
            self._render_metric_card("RMSE", f"{rmse:.2f}", "Lower is better", rmse <= 10)
        
        with col4:
            acc_percentage = accuracy * 100 if accuracy else 0
            self._render_metric_card("Accuracy", f"{acc_percentage:.1f}%", "Higher is better", accuracy >= 0.8)
    
    def _render_metric_card(self, title: str, value: str, description: str, is_good: bool) -> None:
        """Render individual metric card"""
        
        color = "#28a745" if is_good else "#ffc107"
        icon = "✅" if is_good else "⚠️"
        
        st.markdown(f"""
        <div style="
            border: 1px solid {color};
            border-radius: 8px;
            padding: 16px;
            text-align: center;
            background: {color}10;
        ">
            <div style="color: #666; font-size: 0.8em; margin-bottom: 4px;">{title}</div>
            <div style="font-size: 1.5em; font-weight: 600; color: {color}; margin-bottom: 4px;">
                {icon} {value}
            </div>
            <div style="color: #666; font-size: 0.7em;">{description}</div>
        </div>
        """, unsafe_allow_html=True)
    
    def render_model_comparison(self, models_metrics: Dict[str, Dict]) -> None:
        """Compare multiple models side by side"""
        
        if not models_metrics:
            st.info("No model metrics available for comparison.")
            return
        
        st.subheader("🏆 Model Comparison")
        
        # Create comparison DataFrame
        comparison_data = []
        for model_name, metrics in models_metrics.items():
            comparison_data.append({
                'Model': model_name,
                'MAE': metrics.get('mae', 0),
                'R²': metrics.get('r2', 0),
                'RMSE': metrics.get('rmse', 0),
                'Accuracy': metrics.get('accuracy', 0)
            })
        
        df = pd.DataFrame(comparison_data)
        
        # Style the DataFrame
        styled_df = df.style.format({
            'MAE': '{:.2f}',
            'R²': '{:.2f}',
            'RMSE': '{:.2f}',
            'Accuracy': '{:.2f}'
        }).highlight_max(subset=['R²', 'Accuracy'], color='lightgreen')\
          .highlight_min(subset=['MAE', 'RMSE'], color='lightgreen')
        
        st.dataframe(styled_df, use_container_width=True)

class EntryExitCards:
    """Display entry/exit recommendations as cards"""
    
    def __init__(self):
        self.style_formatter = StyleFormatter()
    
    def render_entry_exit_card(self, recommendation: Dict) -> None:
        """Render entry/exit recommendation card"""
        
        ticker = recommendation.get('ticker', 'N/A')
        entry_price = recommendation.get('entry_price', 'N/A')
        exit_price = recommendation.get('exit_price', 'N/A')
        suggested_volume = recommendation.get('suggested_volume', 'N/A')
        investment_amount = recommendation.get('investment_amount', 5000)
        reason = recommendation.get('reason', 'No analysis available')
        
        # Calculate potential profit based on fractional shares
        potential_profit = "N/A"
        profit_percentage = "N/A"
        total_profit = "N/A"
        actual_investment_display = "N/A"
        target_vs_actual = ""
        
        try:
            if entry_price != 'N/A' and exit_price != 'N/A' and suggested_volume != 'N/A':
                entry_val = float(entry_price.replace('$', ''))
                exit_val = float(exit_price.replace('$', ''))
                
                # Handle fractional shares (suggested_volume is now a string with decimals)
                volume = float(str(suggested_volume))
                
                # Get actual investment amount if available (from new recommender output)
                actual_investment_val = recommendation.get('actual_investment', volume * entry_val)
                actual_investment_display = f"${actual_investment_val:,.2f}"
                
                # Show target vs actual if they differ significantly
                target_amount = recommendation.get('investment_amount', investment_amount)
                if abs(actual_investment_val - target_amount) > 0.01:
                    target_vs_actual = f" (Target: ${target_amount:,.2f})"
                
                # Calculate total profit (volume * price difference)
                profit_per_share = exit_val - entry_val
                total_profit_val = volume * profit_per_share
                total_profit = f"${total_profit_val:,.2f}"
                
                # Calculate percentage return
                if actual_investment_val > 0:
                    profit_pct = (total_profit_val / actual_investment_val) * 100
                    profit_percentage = f"{profit_pct:.2f}%"
                
                # Per share profit for display
                potential_profit = f"${profit_per_share:.3f}"
                
        except (ValueError, TypeError, AttributeError):
            pass
        
        # Determine card color based on potential profit
        card_color = "#28a745" if "%" in profit_percentage and float(profit_percentage.replace('%', '')) > 0 else "#6c757d"
        
        # Use Streamlit native components to avoid formatting issues
        st.markdown("---")
        st.subheader("🎯 " + str(ticker) + " Entry/Exit Strategy")
        
        # Investment overview  
        st.write("**💰 Investment Overview**")
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("Available Capital", f"${investment_amount:,.2f}")
            
        with col2:
            st.metric("Actual Investment", str(actual_investment_display) + str(target_vs_actual))
            
        with col3:
            # Format shares for display (fractional or whole)
            if suggested_volume != 'N/A':
                # Check if fractional shares are being used
                use_fractional = recommendation.get('use_fractional_shares', True)
                share_type_label = "Fractional" if use_fractional else "Whole"
                
                try:
                    # Handle both numeric and string formats (including remaining cash info)
                    volume_str = str(suggested_volume)
                    
                    if '(' in volume_str and 'remaining' in volume_str:
                        # Whole shares with remaining cash info
                        st.metric(f"{share_type_label} Shares", volume_str)
                    else:
                        # Regular fractional shares
                        try:
                            vol_float = float(volume_str)
                            if vol_float >= 1:
                                shares_label = f"{vol_float:.4f}".rstrip('0').rstrip('.')
                            else:
                                shares_label = f"{vol_float:.6f}".rstrip('0').rstrip('.')
                            
                            # Clean up the display
                            if shares_label.endswith('.'):
                                shares_label = shares_label[:-1]
                            
                            shares_label += " shares"
                            st.metric(f"{share_type_label} Shares", shares_label)
                        except ValueError:
                            st.metric(f"{share_type_label} Shares", volume_str)
                            
                except (ValueError, TypeError):
                    st.metric("Shares to Buy", str(suggested_volume))
            else:
                st.metric("Shares to Buy", str(suggested_volume))
        
        st.write("**📊 Price Targets & Returns**")
        # Create columns for price information
        col1, col2 = st.columns(2)
        
        with col1:
            st.metric("Entry Price", str(entry_price))
            st.metric("Total Profit", str(total_profit), delta=str(profit_percentage))
        
        with col2:
            st.metric("Exit Target", str(exit_price))
            st.metric("Per Share Profit", str(potential_profit))
        
        # Analysis section
        st.write("**🔍 Analysis:**")
        st.write(str(reason))
        st.markdown("---")
    
    def render_entry_exit_grid(self, recommendations: List[Dict], columns: int = 2) -> None:
        """Render entry/exit recommendations in grid"""
        
        if not recommendations:
            st.info("No entry/exit recommendations available.")
            return
        
        # Create columns
        cols = st.columns(columns)
        
        for idx, rec in enumerate(recommendations):
            col_idx = idx % columns
            
            with cols[col_idx]:
                self.render_entry_exit_card(rec)

class SectorInsightCards:
    """Display sector analysis insights as cards"""
    
    def __init__(self):
        pass
    
    def render_sector_card(self, sector_name: str, sector_data: Dict) -> None:
        """Render sector analysis card"""
        
        if sector_data.get('status') != 'success':
            st.warning(f"⚠️ Could not analyze {sector_name}: {sector_data.get('message', 'Unknown error')}")
            return
        
        # Safely extract data with defaults
        overall_score = float(sector_data.get('overall_score', 0))
        companies_analyzed = int(sector_data.get('companies_analyzed', 0))
        
        # Performance metrics
        performance = sector_data.get('performance', {})
        avg_1w_return = float(performance.get('avg_1w_return', 0)) if performance else 0
        
        # Recommendations
        recommendations = sector_data.get('recommendations', {})
        buy_percentage = float(recommendations.get('buy_percentage', 0)) if recommendations else 0
        sentiment_label = str(recommendations.get('sentiment', 'Unknown')) if recommendations else 'Unknown'
        
        # News sentiment
        news_sentiment = sector_data.get('news_sentiment', {})
        news_articles = int(news_sentiment.get('articles_analyzed', 0)) if news_sentiment else 0
        
        # Determine card color based on overall score
        if overall_score >= 75:
            card_color = "#28a745"
            score_label = "Strong"
        elif overall_score >= 50:
            card_color = "#ffc107"
            score_label = "Moderate"
        else:
            card_color = "#dc3545"
            score_label = "Weak"
        
        # Create a compact, elegant card design
        with st.container():
            # Compact header with score badge inline
            col1, col2 = st.columns([3, 1])
            with col1:
                st.markdown(f"""
                <div style="
                    background: linear-gradient(90deg, {card_color}15, transparent);
                    padding: 0.5rem 0.75rem;
                    border-left: 4px solid {card_color};
                    border-radius: 4px;
                    margin-bottom: 0.5rem;
                ">
                    <strong style="color: #333; font-size: 1.1em;">🏢 {sector_name}</strong>
                </div>
                """, unsafe_allow_html=True)
            with col2:
                # Compact score badge
                st.markdown(f"""
                <div style="
                    background-color: {card_color};
                    color: white;
                    padding: 0.25rem 0.75rem;
                    border-radius: 20px;
                    text-align: center;
                    font-size: 0.9em;
                    font-weight: 600;
                    margin-bottom: 0.5rem;
                ">
                    {overall_score:.0f}/100 • {score_label}
                </div>
                """, unsafe_allow_html=True)
            
            # Compact metrics in a more condensed layout
            col1, col2, col3 = st.columns(3)
            with col1:
                st.markdown(f"""
                <div style="text-align: center; padding: 0.5rem;">
                    <div style="font-size: 1.5em; font-weight: 600; color: #333;">{companies_analyzed}</div>
                    <div style="font-size: 0.8em; color: #666;">Companies</div>
                </div>
                """, unsafe_allow_html=True)
            with col2:
                return_color = "#28a745" if avg_1w_return >= 0 else "#dc3545"
                st.markdown(f"""
                <div style="text-align: center; padding: 0.5rem;">
                    <div style="font-size: 1.5em; font-weight: 600; color: {return_color};">{avg_1w_return:+.1f}%</div>
                    <div style="font-size: 0.8em; color: #666;">1W Return</div>
                </div>
                """, unsafe_allow_html=True)
            with col3:
                st.markdown(f"""
                <div style="text-align: center; padding: 0.5rem;">
                    <div style="font-size: 1.5em; font-weight: 600; color: #333;">{buy_percentage:.0f}%</div>
                    <div style="font-size: 0.8em; color: #666;">Buy Signals</div>
                </div>
                """, unsafe_allow_html=True)
            
            # Bottom row with sentiment and news
            col1, col2 = st.columns(2)
            with col1:
                st.markdown(f"""
                <div style="padding: 0.25rem 0;">
                    <span style="color: #666; font-size: 0.9em;">Sentiment:</span>
                    <strong style="color: {card_color}; margin-left: 0.5rem;">{sentiment_label}</strong>
                </div>
                """, unsafe_allow_html=True)
            with col2:
                st.markdown(f"""
                <div style="padding: 0.25rem 0; text-align: right;">
                    <span style="color: #666; font-size: 0.9em;">📰 {news_articles} articles</span>
                </div>
                """, unsafe_allow_html=True)
            
            # Subtle separator
            st.markdown(f"""
            <div style="
                height: 1px;
                background: linear-gradient(90deg, transparent, {card_color}30, transparent);
                margin: 1rem 0;
            "></div>
            """, unsafe_allow_html=True)
    
    def render_top_sectors(self, sector_rankings: List[tuple], limit: int = 5) -> None:
        """Render top performing sectors"""
        
        st.subheader(f"🏆 Top {limit} Sectors")
        
        top_sectors = sector_rankings[:limit]
        
        for rank, (sector_name, score) in enumerate(top_sectors, 1):
            # Medal emojis for top 3
            medal = "🥇" if rank == 1 else "🥈" if rank == 2 else "🥉" if rank == 3 else f"{rank}."
            
            # Progress bar for score
            progress_html = create_progress_bar(score, 100)
            
            st.markdown(f"""
            <div style="
                display: flex;
                align-items: center;
                padding: 12px;
                margin-bottom: 8px;
                border-radius: 8px;
                background: #f8f9fa;
                border-left: 4px solid {'#28a745' if score >= 75 else '#ffc107' if score >= 50 else '#dc3545'};
            ">
                <div style="font-size: 1.2em; margin-right: 12px; min-width: 40px;">
                    {medal}
                </div>
                <div style="flex: 1;">
                    <div style="font-weight: 600; margin-bottom: 4px;">{sector_name}</div>
                    {progress_html}
                </div>
                <div style="font-weight: 600; color: #333; margin-left: 12px;">
                    {score:.0f}/100
                </div>
            </div>
            """, unsafe_allow_html=True)

class AlertCards:
    """Display alerts and notifications as cards"""
    
    def __init__(self):
        pass
    
    def render_price_alert(self, ticker: str, current_price: float, 
                          target_price: float, alert_type: str = "above") -> None:
        """Render price alert card"""
        
        price_diff = current_price - target_price
        percentage_diff = (price_diff / target_price) * 100
        
        if alert_type == "above" and current_price > target_price:
            alert_color = "#28a745"
            alert_text = f"{ticker} is above your target!"
            icon = "📈"
        elif alert_type == "below" and current_price < target_price:
            alert_color = "#dc3545"
            alert_text = f"{ticker} is below your target!"
            icon = "📉"
        else:
            alert_color = "#6c757d"
            alert_text = f"{ticker} has not reached target yet"
            icon = "⏳"
        
        st.markdown(f"""
        <div style="
            border: 2px solid {alert_color};
            border-radius: 8px;
            padding: 16px;
            margin-bottom: 12px;
            background: {alert_color}10;
        ">
            <div style="display: flex; align-items: center; margin-bottom: 8px;">
                <span style="font-size: 1.5em; margin-right: 8px;">{icon}</span>
                <span style="font-weight: 600; color: {alert_color};">{alert_text}</span>
            </div>
            <div style="font-size: 0.9em; color: #666;">
                Current: ${current_price:.2f} | Target: ${target_price:.2f} | 
                Difference: {percentage_diff:+.1f}%
            </div>
        </div>
        """, unsafe_allow_html=True)
    
    def render_news_alert(self, ticker: str, news_count: int, 
                         sentiment_score: float) -> None:
        """Render news alert card"""
        
        if sentiment_score > 0.3:
            alert_color = "#28a745"
            sentiment_text = "Very Positive"
            icon = "📰🔥"
        elif sentiment_score < -0.3:
            alert_color = "#dc3545"
            sentiment_text = "Very Negative"
            icon = "📰⚠️"
        else:
            alert_color = "#ffc107"
            sentiment_text = "Mixed"
            icon = "📰"
        
        st.markdown(f"""
        <div style="
            border: 2px solid {alert_color};
            border-radius: 8px;
            padding: 16px;
            margin-bottom: 12px;
            background: {alert_color}10;
        ">
            <div style="display: flex; align-items: center; margin-bottom: 8px;">
                <span style="font-size: 1.2em; margin-right: 8px;">{icon}</span>
                <span style="font-weight: 600; color: {alert_color};">
                    Breaking news for {ticker}!
                </span>
            </div>
            <div style="font-size: 0.9em; color: #666;">
                {news_count} new articles | Sentiment: {sentiment_text} ({sentiment_score:.2f})
            </div>
        </div>
        """, unsafe_allow_html=True)

# Utility functions
def display_recommendations_dashboard(recommendations: List[Dict], 
                                   entry_exit_recs: Optional[List[Dict]] = None) -> None:
    """Display complete recommendations dashboard"""
    
    st.title("🤖 AI Recommendations Dashboard")
    
    # Summary
    rec_cards = RecommendationCards()
    rec_cards.render_recommendation_summary(recommendations)
    
    # Main recommendations
    st.subheader("📊 Stock Recommendations")
    rec_cards.render_recommendation_grid(recommendations)
    
    # Entry/Exit recommendations
    if entry_exit_recs:
        st.subheader("🎯 Entry/Exit Strategies")
        ee_cards = EntryExitCards()
        ee_cards.render_entry_exit_grid(entry_exit_recs)

def create_ai_insights_summary(recommendations: List[Dict], 
                             sector_data: Optional[Dict] = None) -> Dict:
    """Create summary of AI insights for dashboard"""
    
    total_recommendations = len(recommendations)
    buy_count = len([r for r in recommendations if 'Buy' in r.get('decision', '')])
    sell_count = len([r for r in recommendations if 'Sell' in r.get('decision', '')])
    
    # Calculate success metrics (if available)
    success_rate = 0.75  # Placeholder - would be calculated from historical data
    
    summary = {
        'total_analyzed': total_recommendations,
        'buy_signals': buy_count,
        'sell_signals': sell_count,
        'hold_signals': total_recommendations - buy_count - sell_count,
        'success_rate': success_rate,
        'market_sentiment': 'Bullish' if buy_count > sell_count else 'Bearish' if sell_count > buy_count else 'Neutral'
    }
    
    if sector_data:
        summary['sectors_analyzed'] = len(sector_data)
        summary['top_sector'] = max(sector_data.keys(), key=lambda k: sector_data[k].get('overall_score', 0))
    
    return summary


