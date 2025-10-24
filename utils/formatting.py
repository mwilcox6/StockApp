"""
Formatting Utilities
Helper functions for data formatting, styling, and display utilities
"""

import streamlit as st
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Union

from .constants import (
    ANALYST_RATING_CLASSES, CHART_CONFIG, 
    SUCCESS_MESSAGES, ERROR_MESSAGES
)

class DataFormatter:
    """Format data for display in Streamlit"""
    
    @staticmethod
    def format_price(price: Union[float, str], currency: str = "$") -> str:
        """Format price with currency symbol"""
        try:
            if isinstance(price, str):
                # Try to extract numeric value
                numeric_price = float(price.replace('$', '').replace(',', ''))
            else:
                numeric_price = float(price)
            
            if numeric_price >= 1e9:
                return f"{currency}{numeric_price/1e9:.2f}B"
            elif numeric_price >= 1e6:
                return f"{currency}{numeric_price/1e6:.2f}M"
            elif numeric_price >= 1e3:
                return f"{currency}{numeric_price/1e3:.2f}K"
            else:
                return f"{currency}{numeric_price:.2f}"
        except (ValueError, TypeError):
            return f"{currency}--"
    
    @staticmethod
    def format_percentage(value: Union[float, str], decimal_places: int = 2) -> str:
        """Format percentage with proper sign and color coding"""
        try:
            if isinstance(value, str):
                numeric_value = float(value.replace('%', ''))
            else:
                numeric_value = float(value)
            
            formatted = f"{numeric_value:.{decimal_places}f}%"
            
            # Add color coding for Streamlit
            if numeric_value > 0:
                return f":green[+{formatted}]"
            elif numeric_value < 0:
                return f":red[{formatted}]"
            else:
                return formatted
        except (ValueError, TypeError):
            return "N/A"
    
    @staticmethod
    def format_volume(volume: Union[int, float, str]) -> str:
        """Format trading volume with appropriate units"""
        try:
            if isinstance(volume, str):
                numeric_volume = float(volume.replace(',', ''))
            else:
                numeric_volume = float(volume)
            
            if numeric_volume >= 1e9:
                return f"{numeric_volume/1e9:.2f}B"
            elif numeric_volume >= 1e6:
                return f"{numeric_volume/1e6:.2f}M"
            elif numeric_volume >= 1e3:
                return f"{numeric_volume/1e3:.2f}K"
            else:
                return f"{int(numeric_volume):,}"
        except (ValueError, TypeError):
            return "N/A"
    
    @staticmethod
    def format_market_cap(market_cap: Union[int, float, str]) -> str:
        """Format market capitalization"""
        return DataFormatter.format_price(market_cap, "$")
    
    @staticmethod
    def format_date(date_str: Union[str, datetime], format_type: str = "short") -> str:
        """Format date strings for display"""
        try:
            if isinstance(date_str, str):
                # Try different date formats
                try:
                    dt = datetime.fromisoformat(date_str.replace('Z', '+00:00'))
                except ValueError:
                    try:
                        dt = datetime.strptime(date_str, '%Y-%m-%d')
                    except ValueError:
                        dt = datetime.strptime(date_str, '%Y%m%dT%H%M%S')
            else:
                dt = date_str
            
            if format_type == "short":
                return dt.strftime('%m/%d/%Y')
            elif format_type == "long":
                return dt.strftime('%B %d, %Y')
            elif format_type == "time":
                return dt.strftime('%m/%d/%Y %H:%M')
            else:
                return dt.strftime(format_type)
        except (ValueError, TypeError):
            return str(date_str) if date_str else "N/A"

class StyleFormatter:
    """Handle CSS styling and HTML formatting"""
    
    @staticmethod
    def get_analyst_rating_badge(rating: str) -> str:
        """Create HTML badge for analyst ratings"""
        if not rating or rating == "N/A":
            return "N/A"
        
        # Normalize rating
        rating_norm = rating.lower().replace("_", "-")
        color = ANALYST_RATING_CLASSES.get(rating_norm, ANALYST_RATING_CLASSES["default"])
        
        return f'''
        <span style="
            padding: 4px 10px; 
            border-radius: 12px; 
            background-color: {color}; 
            color: white; 
            font-weight: 600; 
            font-size: 0.85em;
            display: inline-block;
        ">
            {rating.replace("_", " ").title()}
        </span>
        '''
    
    @staticmethod
    def get_sentiment_badge(sentiment: str, score: Optional[float] = None) -> str:
        """Create HTML badge for sentiment analysis"""
        color_map = {
            'positive': '#28a745',
            'bullish': '#28a745',
            'buy': '#28a745',
            'negative': '#dc3545',
            'bearish': '#dc3545', 
            'sell': '#dc3545',
            'neutral': '#6c757d',
            'hold': '#ffc107'
        }
        
        sentiment_lower = sentiment.lower()
        color = color_map.get(sentiment_lower, '#6c757d')
        
        display_text = sentiment.title()
        if score is not None:
            display_text += f" ({score:.2f})"
        
        return f'''
        <span style="
            padding: 4px 8px; 
            border-radius: 8px; 
            background-color: {color}; 
            color: white; 
            font-weight: 500; 
            font-size: 0.8em;
            display: inline-block;
        ">
            {display_text}
        </span>
        '''
    
    @staticmethod
    def get_recommendation_card(recommendation: Dict) -> str:
        """Create a formatted recommendation card"""
        ticker = recommendation.get('ticker', 'N/A')
        decision = recommendation.get('decision', 'N/A')
        current = recommendation.get('current', 'N/A')
        predicted = recommendation.get('predicted', 'N/A')
        reason = recommendation.get('reason', 'No reason provided')
        
        # Color based on decision
        color_map = {
            'Buy': '#28a745',
            'Sell': '#dc3545', 
            'Hold': '#ffc107',
            'Error': '#6c757d',
            'Insufficient Data': '#6c757d'
        }
        
        border_color = color_map.get(decision, '#6c757d')
        
        return f'''
        <div style="
            border: 2px solid {border_color}; 
            border-radius: 8px; 
            padding: 16px; 
            margin-bottom: 12px; 
            background: #f8fafd;
        ">
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
                <h4 style="margin: 0; color: #333;">{ticker}</h4>
                <span style="
                    padding: 4px 12px; 
                    background-color: {border_color}; 
                    color: white; 
                    border-radius: 16px; 
                    font-weight: 600;
                    font-size: 0.9em;
                ">{decision}</span>
            </div>
            <div style="margin-bottom: 8px;">
                <strong>Current:</strong> {current} | <strong>Predicted:</strong> {predicted}
            </div>
            <div style="color: #666; font-size: 0.9em;">
                <strong>Reason:</strong> {reason}
            </div>
        </div>
        '''
    
    @staticmethod
    def get_metric_card(title: str, value: str, change: Optional[str] = None, 
                       trend: Optional[str] = None) -> str:
        """Create a metric display card"""
        
        trend_color = '#28a745' if trend == 'up' else '#dc3545' if trend == 'down' else '#6c757d'
        trend_icon = '↗️' if trend == 'up' else '↘️' if trend == 'down' else '➡️'
        
        change_html = ""
        if change:
            change_html = f'''
            <div style="color: {trend_color}; font-size: 0.85em; margin-top: 4px;">
                {trend_icon} {change}
            </div>
            '''
        
        return f'''
        <div style="
            background: white; 
            border-radius: 8px; 
            padding: 16px; 
            border: 1px solid #e1e5e9;
            text-align: center;
        ">
            <div style="color: #666; font-size: 0.8em; margin-bottom: 4px;">
                {title}
            </div>
            <div style="font-size: 1.5em; font-weight: 600; color: #333;">
                {value}
            </div>
            {change_html}
        </div>
        '''

class TableFormatter:
    """Format tables and DataFrames for display"""
    
    @staticmethod
    def style_dataframe(df: pd.DataFrame, 
                       highlight_columns: Optional[List[str]] = None,
                       format_columns: Optional[Dict[str, str]] = None) -> pd.DataFrame:
        """Apply styling to a pandas DataFrame"""
        
        if df.empty:
            return df
        
        styled_df = df.copy()
        
        # Apply number formatting
        if format_columns:
            for col, fmt in format_columns.items():
                if col in styled_df.columns:
                    if fmt == 'percentage':
                        styled_df[col] = styled_df[col].apply(
                            lambda x: DataFormatter.format_percentage(x) if pd.notna(x) else 'N/A'
                        )
                    elif fmt == 'currency':
                        styled_df[col] = styled_df[col].apply(
                            lambda x: DataFormatter.format_price(x) if pd.notna(x) else 'N/A'
                        )
                    elif fmt == 'volume':
                        styled_df[col] = styled_df[col].apply(
                            lambda x: DataFormatter.format_volume(x) if pd.notna(x) else 'N/A'
                        )
        
        return styled_df
    
    @staticmethod
    def create_comparison_table(data1: Dict, data2: Dict, 
                              title1: str, title2: str) -> pd.DataFrame:
        """Create a side-by-side comparison table"""
        
        comparison_data = {
            'Metric': [],
            title1: [],
            title2: []
        }
        
        # Find common keys
        common_keys = set(data1.keys()) & set(data2.keys())
        
        for key in sorted(common_keys):
            comparison_data['Metric'].append(key.replace('_', ' ').title())
            comparison_data[title1].append(str(data1[key]))
            comparison_data[title2].append(str(data2[key]))
        
        return pd.DataFrame(comparison_data)

class ChartFormatter:
    """Format data for charts and visualizations"""
    
    @staticmethod
    def prepare_price_data(df: pd.DataFrame) -> Dict:
        """Prepare price data for charting"""
        if df is None or df.empty:
            return {}
        
        return {
            'dates': df.index.tolist(),
            'prices': df['Close'].tolist(),
            'volume': df['Volume'].tolist() if 'Volume' in df.columns else [],
            'ma50': df['50_MA'].tolist() if '50_MA' in df.columns else [],
            'ma200': df['200_MA'].tolist() if '200_MA' in df.columns else [],
            'rsi': df['RSI'].tolist() if 'RSI' in df.columns else []
        }
    
    @staticmethod
    def prepare_sector_chart_data(sector_data: Dict) -> Dict:
        """Prepare sector data for visualization"""
        if not sector_data:
            return {}
        
        sectors = list(sector_data.keys())
        scores = [data.get('overall_score', 0) for data in sector_data.values()]
        
        return {
            'sectors': sectors,
            'scores': scores,
            'colors': [ChartFormatter._get_score_color(score) for score in scores]
        }
    
    @staticmethod
    def _get_score_color(score: float) -> str:
        """Get color based on score value"""
        if score >= 75:
            return '#28a745'  # Green
        elif score >= 50:
            return '#ffc107'  # Yellow
        else:
            return '#dc3545'  # Red

class NotificationFormatter:
    """Format notifications and alerts"""
    
    @staticmethod
    def success_message(message: str, details: Optional[str] = None) -> None:
        """Display success message"""
        if details:
            st.success(f"✅ {message}")
            st.info(details)
        else:
            st.success(f"✅ {message}")
    
    @staticmethod
    def error_message(message: str, details: Optional[str] = None) -> None:
        """Display error message"""
        if details:
            st.error(f"❌ {message}")
            st.error(f"Details: {details}")
        else:
            st.error(f"❌ {message}")
    
    @staticmethod
    def warning_message(message: str, details: Optional[str] = None) -> None:
        """Display warning message"""
        if details:
            st.warning(f"⚠️ {message}")
            st.info(details)
        else:
            st.warning(f"⚠️ {message}")
    
    @staticmethod
    def info_message(message: str, details: Optional[str] = None) -> None:
        """Display info message"""
        if details:
            st.info(f"ℹ️ {message}")
            st.write(details)
        else:
            st.info(f"ℹ️ {message}")

class NewsFormatter:
    """Format news articles and sentiment data"""
    
    @staticmethod
    def format_news_article(article: Dict) -> str:
        """Format a single news article for display"""
        title = article.get('title', 'No Title')
        url = article.get('url', '')
        source = article.get('source', 'Unknown Source')
        time_published = article.get('time_published', '')
        summary = article.get('summary', '')
        
        # Format time
        formatted_time = DataFormatter.format_date(time_published, 'time') if time_published else ''
        
        # Create article HTML
        article_html = f'''
        <div style="
            border: 1px solid #e1e5e9; 
            border-radius: 8px; 
            padding: 16px; 
            margin-bottom: 16px;
            background: white;
        ">
            <h4 style="margin: 0 0 8px 0; color: #333;">
                <a href="{url}" target="_blank" style="text-decoration: none; color: #0066cc;">
                    {title}
                </a>
            </h4>
            <div style="color: #666; font-size: 0.85em; margin-bottom: 8px;">
                <strong>{source}</strong> • {formatted_time}
            </div>
            {f'<p style="color: #555; font-size: 0.9em; margin: 0;">{summary[:200]}...</p>' if summary else ''}
        </div>
        '''
        
        return article_html
    
    @staticmethod
    def format_sentiment_summary(sentiment_data: Dict) -> str:
        """Format sentiment analysis summary"""
        if not sentiment_data or sentiment_data.get('status') in ['no_news', 'error']:
            return "No sentiment data available."
        
        total_articles = sentiment_data.get('total_articles', 0)
        positive_count = sentiment_data.get('positive_count', 0)
        negative_count = sentiment_data.get('negative_count', 0)
        neutral_count = sentiment_data.get('neutral_count', 0)
        overall_score = sentiment_data.get('overall_score', 0)
        
        # Determine overall sentiment
        if overall_score > 0.1:
            overall_sentiment = "Positive"
            sentiment_color = "#28a745"
        elif overall_score < -0.1:
            overall_sentiment = "Negative"
            sentiment_color = "#dc3545"
        else:
            overall_sentiment = "Neutral"
            sentiment_color = "#6c757d"
        
        return f'''
        <div style="
            background: #f8f9fa; 
            border-radius: 8px; 
            padding: 16px; 
            border-left: 4px solid {sentiment_color};
        ">
            <h4 style="margin: 0 0 12px 0; color: #333;">Sentiment Analysis</h4>
            <div style="margin-bottom: 8px;">
                <strong>Overall Sentiment:</strong> 
                <span style="color: {sentiment_color}; font-weight: 600;">
                    {overall_sentiment} ({overall_score:.2f})
                </span>
            </div>
            <div style="display: flex; gap: 20px; font-size: 0.9em;">
                <span>📈 Positive: {positive_count}</span>
                <span>📉 Negative: {negative_count}</span>
                <span>➡️ Neutral: {neutral_count}</span>
            </div>
            <div style="margin-top: 8px; font-size: 0.85em; color: #666;">
                Based on {total_articles} articles analyzed
            </div>
        </div>
        '''

# Utility functions
def format_number_with_trend(current: float, previous: float, 
                           format_type: str = 'currency') -> str:
    """Format number with trend indicator"""
    if format_type == 'currency':
        current_formatted = DataFormatter.format_price(current)
    elif format_type == 'percentage':
        current_formatted = DataFormatter.format_percentage(current)
    else:
        current_formatted = f"{current:.2f}"
    
    if previous and previous != 0:
        change = ((current - previous) / previous) * 100
        trend = 'up' if change > 0 else 'down' if change < 0 else 'neutral'
        change_formatted = DataFormatter.format_percentage(change)
        
        trend_icon = '↗️' if trend == 'up' else '↘️' if trend == 'down' else '➡️'
        return f"{current_formatted} {trend_icon} {change_formatted}"
    
    return current_formatted

def create_progress_bar(value: float, max_value: float = 100, 
                       color: str = None) -> str:
    """Create an HTML progress bar"""
    percentage = min((value / max_value) * 100, 100)
    
    if color is None:
        if percentage >= 75:
            color = '#28a745'
        elif percentage >= 50:
            color = '#ffc107' 
        else:
            color = '#dc3545'
    
    return f'''
    <div style="
        width: 100%; 
        background-color: #e9ecef; 
        border-radius: 4px; 
        height: 20px;
        margin: 4px 0;
    ">
        <div style="
            width: {percentage}%; 
            background-color: {color}; 
            height: 100%; 
            border-radius: 4px;
            display: flex;
            align-items: center;
            justify-content: center;
            color: white;
            font-size: 0.75em;
            font-weight: 600;
        ">
            {value:.1f}
        </div>
    </div>
    '''

def validate_and_format_data(data: Any, data_type: str) -> str:
    """Validate and format data based on type"""
    if pd.isna(data) or data is None or data == "":
        return "N/A"
    
    try:
        if data_type == 'price':
            return DataFormatter.format_price(data)
        elif data_type == 'percentage':
            return DataFormatter.format_percentage(data)
        elif data_type == 'volume':
            return DataFormatter.format_volume(data)
        elif data_type == 'date':
            return DataFormatter.format_date(data)
        else:
            return str(data)
    except (ValueError, TypeError):
        return "N/A"






