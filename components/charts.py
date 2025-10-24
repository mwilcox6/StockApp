"""
Charts Component  
Stock and crypto chart components using Plotly
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
from typing import Dict, List, Optional, Tuple
import numpy as np

# Import utilities
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from utils.constants import CHART_CONFIG
from utils.formatting import DataFormatter, ChartFormatter

class StockCharts:
    """Stock and crypto price charts using Plotly"""
    
    def __init__(self):
        self.colors = CHART_CONFIG['colors']
        self.height = CHART_CONFIG['height']
    
    def plot_price_with_ma(self, df: pd.DataFrame, ticker: str, 
                          show_volume: bool = True) -> go.Figure:
        """Plot price chart with moving averages"""
        
        if df is None or df.empty:
            return self._create_empty_chart("No data available")
        
        # Create subplots
        if show_volume and 'Volume' in df.columns:
            fig = make_subplots(
                rows=2, cols=1,
                shared_xaxes=True,
                vertical_spacing=0.03,
                subplot_titles=(f'{ticker} Price & Moving Averages', 'Volume'),
                row_width=[0.7, 0.3]
            )
        else:
            fig = go.Figure()
        
        # Price line
        fig.add_trace(
            go.Scatter(
                x=df.index,
                y=df['Close'],
                mode='lines',
                name='Price',
                line=dict(color=self.colors['price'], width=2),
                hovertemplate='<b>Price</b>: $%{y:.2f}<br><b>Date</b>: %{x}<extra></extra>'
            ),
            row=1, col=1 if show_volume else None
        )
        
        # 50-day MA
        if '50_MA' in df.columns:
            fig.add_trace(
                go.Scatter(
                    x=df.index,
                    y=df['50_MA'],
                    mode='lines',
                    name='50 MA',
                    line=dict(color=self.colors['ma50'], width=1),
                    hovertemplate='<b>50 MA</b>: $%{y:.2f}<br><b>Date</b>: %{x}<extra></extra>'
                ),
                row=1, col=1 if show_volume else None
            )
        
        # 200-day MA
        if '200_MA' in df.columns:
            fig.add_trace(
                go.Scatter(
                    x=df.index,
                    y=df['200_MA'],
                    mode='lines',
                    name='200 MA',
                    line=dict(color=self.colors['ma200'], width=1),
                    hovertemplate='<b>200 MA</b>: $%{y:.2f}<br><b>Date</b>: %{x}<extra></extra>'
                ),
                row=1, col=1 if show_volume else None
            )
        
        # Volume bars
        if show_volume and 'Volume' in df.columns:
            fig.add_trace(
                go.Bar(
                    x=df.index,
                    y=df['Volume'],
                    name='Volume',
                    marker_color=self.colors['volume'],
                    opacity=0.7,
                    hovertemplate='<b>Volume</b>: %{y:,.0f}<br><b>Date</b>: %{x}<extra></extra>'
                ),
                row=2, col=1
            )
        
        # Update layout
        fig.update_layout(
            title=f"{ticker} - Price and Moving Averages",
            xaxis_title="Date",
            yaxis_title="Price ($)",
            hovermode="x unified",
            height=self.height + (150 if show_volume else 0),
            showlegend=True,
            template="plotly_white"
        )
        
        return fig
    
    def plot_rsi(self, df: pd.DataFrame, ticker: str) -> go.Figure:
        """Plot RSI indicator"""
        
        if df is None or df.empty or 'RSI' not in df.columns:
            return self._create_empty_chart("RSI data not available")
        
        fig = go.Figure()
        
        # RSI line
        fig.add_trace(
            go.Scatter(
                x=df.index,
                y=df['RSI'],
                mode='lines',
                name='RSI',
                line=dict(color=self.colors['rsi'], width=2),
                hovertemplate='<b>RSI</b>: %{y:.2f}<br><b>Date</b>: %{x}<extra></extra>'
            )
        )
        
        # Overbought line (70)
        fig.add_hline(
            y=70, 
            line_dash="dash", 
            line_color="red",
            annotation_text="Overbought (70)"
        )
        
        # Oversold line (30)
        fig.add_hline(
            y=30, 
            line_dash="dash", 
            line_color="green",
            annotation_text="Oversold (30)"
        )
        
        # Midline (50)
        fig.add_hline(
            y=50, 
            line_dash="dot", 
            line_color="gray",
            annotation_text="Midline (50)"
        )
        
        fig.update_layout(
            title=f"{ticker} - Relative Strength Index (RSI)",
            xaxis_title="Date",
            yaxis_title="RSI",
            yaxis_range=[0, 100],
            hovermode="x unified",
            height=self.height,
            template="plotly_white"
        )
        
        return fig
    
    def plot_macd(self, df: pd.DataFrame, ticker: str) -> go.Figure:
        """Plot MACD indicator"""
        
        if df is None or df.empty or 'MACD' not in df.columns:
            return self._create_empty_chart("MACD data not available")
        
        fig = make_subplots(
            rows=2, cols=1,
            shared_xaxes=True,
            vertical_spacing=0.05,
            subplot_titles=(f'{ticker} MACD', 'MACD Histogram'),
            row_heights=[0.7, 0.3]
        )
        
        # MACD line
        fig.add_trace(
            go.Scatter(
                x=df.index,
                y=df['MACD'],
                mode='lines',
                name='MACD',
                line=dict(color='blue', width=2)
            ),
            row=1, col=1
        )
        
        # Signal line
        if 'MACD_Signal' in df.columns:
            fig.add_trace(
                go.Scatter(
                    x=df.index,
                    y=df['MACD_Signal'],
                    mode='lines',
                    name='Signal',
                    line=dict(color='red', width=2)
                ),
                row=1, col=1
            )
            
            # MACD Histogram
            macd_histogram = df['MACD'] - df['MACD_Signal']
            colors = ['green' if x >= 0 else 'red' for x in macd_histogram]
            
            fig.add_trace(
                go.Bar(
                    x=df.index,
                    y=macd_histogram,
                    name='Histogram',
                    marker_color=colors,
                    opacity=0.7
                ),
                row=2, col=1
            )
        
        fig.update_layout(
            title=f"{ticker} - MACD Analysis",
            hovermode="x unified",
            height=self.height + 150,
            template="plotly_white"
        )
        
        return fig
    
    def plot_bollinger_bands(self, df: pd.DataFrame, ticker: str) -> go.Figure:
        """Plot Bollinger Bands"""
        
        if df is None or df.empty:
            return self._create_empty_chart("Bollinger Bands data not available")
        
        fig = go.Figure()
        
        # Price line
        fig.add_trace(
            go.Scatter(
                x=df.index,
                y=df['Close'],
                mode='lines',
                name='Close Price',
                line=dict(color='blue', width=2)
            )
        )
        
        # Bollinger Bands if available
        if all(col in df.columns for col in ['Bollinger_High', 'Bollinger_Low', 'Bollinger_Mid']):
            # Upper band
            fig.add_trace(
                go.Scatter(
                    x=df.index,
                    y=df['Bollinger_High'],
                    mode='lines',
                    name='Upper Band',
                    line=dict(color='red', width=1),
                    fill=None
                )
            )
            
            # Lower band
            fig.add_trace(
                go.Scatter(
                    x=df.index,
                    y=df['Bollinger_Low'],
                    mode='lines',
                    name='Lower Band',
                    line=dict(color='red', width=1),
                    fill='tonexty',
                    fillcolor='rgba(255,0,0,0.1)'
                )
            )
            
            # Middle band (SMA)
            fig.add_trace(
                go.Scatter(
                    x=df.index,
                    y=df['Bollinger_Mid'],
                    mode='lines',
                    name='Middle Band (SMA)',
                    line=dict(color='orange', width=1, dash='dash')
                )
            )
        
        fig.update_layout(
            title=f"{ticker} - Bollinger Bands",
            xaxis_title="Date",
            yaxis_title="Price ($)",
            hovermode="x unified",
            height=self.height,
            template="plotly_white"
        )
        
        return fig
    
    def plot_volume_analysis(self, df: pd.DataFrame, ticker: str) -> go.Figure:
        """Plot volume analysis with spikes"""
        
        if df is None or df.empty or 'Volume' not in df.columns:
            return self._create_empty_chart("Volume data not available")
        
        fig = make_subplots(
            rows=2, cols=1,
            shared_xaxes=True,
            vertical_spacing=0.05,
            subplot_titles=(f'{ticker} Price', 'Volume Analysis'),
            row_heights=[0.6, 0.4]
        )
        
        # Price
        fig.add_trace(
            go.Scatter(
                x=df.index,
                y=df['Close'],
                mode='lines',
                name='Price',
                line=dict(color='blue', width=2)
            ),
            row=1, col=1
        )
        
        # Volume bars with color coding for spikes
        if 'Volume_Spike' in df.columns:
            colors = ['red' if spike else 'lightblue' for spike in df['Volume_Spike']]
        else:
            colors = 'lightblue'
        
        fig.add_trace(
            go.Bar(
                x=df.index,
                y=df['Volume'],
                name='Volume',
                marker_color=colors,
                opacity=0.7
            ),
            row=2, col=1
        )
        
        # Volume average line
        if 'Volume_Avg10' in df.columns:
            fig.add_trace(
                go.Scatter(
                    x=df.index,
                    y=df['Volume_Avg10'],
                    mode='lines',
                    name='10-day Average',
                    line=dict(color='orange', width=1)
                ),
                row=2, col=1
            )
        
        fig.update_layout(
            title=f"{ticker} - Volume Analysis",
            hovermode="x unified",
            height=self.height + 150,
            template="plotly_white"
        )
        
        return fig
    
    def plot_candlestick(self, df: pd.DataFrame, ticker: str, 
                        show_volume: bool = True) -> go.Figure:
        """Plot candlestick chart"""
        
        if df is None or df.empty:
            return self._create_empty_chart("OHLC data not available")
        
        # Check for OHLC columns
        required_cols = ['Open', 'High', 'Low', 'Close']
        if not all(col in df.columns for col in required_cols):
            return self._create_empty_chart("OHLC data incomplete")
        
        # Create subplots
        if show_volume and 'Volume' in df.columns:
            fig = make_subplots(
                rows=2, cols=1,
                shared_xaxes=True,
                vertical_spacing=0.03,
                subplot_titles=(f'{ticker} Candlestick Chart', 'Volume'),
                row_heights=[0.7, 0.3]
            )
        else:
            fig = go.Figure()
        
        # Candlestick chart
        fig.add_trace(
            go.Candlestick(
                x=df.index,
                open=df['Open'],
                high=df['High'], 
                low=df['Low'],
                close=df['Close'],
                name='Price',
                increasing_line_color='green',
                decreasing_line_color='red'
            ),
            row=1, col=1 if show_volume else None
        )
        
        # Volume
        if show_volume and 'Volume' in df.columns:
            fig.add_trace(
                go.Bar(
                    x=df.index,
                    y=df['Volume'],
                    name='Volume',
                    marker_color='lightblue',
                    opacity=0.7
                ),
                row=2, col=1
            )
        
        fig.update_layout(
            title=f"{ticker} - Candlestick Chart",
            xaxis_rangeslider_visible=False,
            height=self.height + (150 if show_volume else 0),
            template="plotly_white"
        )
        
        return fig
    
    def plot_signals(self, df: pd.DataFrame, signals_df: pd.DataFrame, 
                    ticker: str) -> go.Figure:
        """Plot price with buy/sell signals"""
        
        if df is None or df.empty:
            return self._create_empty_chart("Price data not available")
        
        fig = go.Figure()
        
        # Price line
        fig.add_trace(
            go.Scatter(
                x=df.index,
                y=df['Close'],
                mode='lines',
                name='Price',
                line=dict(color='blue', width=2)
            )
        )
        
        # Buy/Sell signals
        if signals_df is not None and not signals_df.empty:
            for _, signal in signals_df.iterrows():
                signal_type = signal.get('Type', 'Unknown')
                date = signal.get('Date')
                price = signal.get('Entry_Price', 0)
                
                color = self.colors.get(f'{signal_type.lower()}_signal', 'gray')
                symbol = 'triangle-up' if signal_type == 'Buy' else 'triangle-down'
                
                fig.add_trace(
                    go.Scatter(
                        x=[date],
                        y=[price],
                        mode='markers',
                        name=f'{signal_type} Signal',
                        marker=dict(
                            symbol=symbol,
                            size=12,
                            color=color
                        ),
                        hovertemplate=f'<b>{signal_type}</b><br>Price: ${price:.2f}<br>Date: %{{x}}<extra></extra>'
                    )
                )
        
        fig.update_layout(
            title=f"{ticker} - Price with Trading Signals",
            xaxis_title="Date",
            yaxis_title="Price ($)",
            hovermode="x unified",
            height=self.height,
            template="plotly_white"
        )
        
        return fig
    
    def _create_empty_chart(self, message: str) -> go.Figure:
        """Create an empty chart with a message"""
        fig = go.Figure()
        fig.add_annotation(
            text=message,
            xref="paper", yref="paper",
            x=0.5, y=0.5,
            showarrow=False,
            font=dict(size=16, color="gray")
        )
        fig.update_layout(
            xaxis=dict(visible=False),
            yaxis=dict(visible=False),
            height=self.height,
            template="plotly_white"
        )
        return fig

class SectorCharts:
    """Charts for sector analysis and comparison"""
    
    def __init__(self):
        self.colors = CHART_CONFIG['colors']
        self.height = CHART_CONFIG['height']
    
    def plot_sector_performance(self, sector_data: Dict) -> go.Figure:
        """Plot sector performance comparison"""
        
        if not sector_data:
            return self._create_empty_chart("No sector data available")
        
        # Extract sector names and scores
        sectors = []
        scores = []
        
        for sector, data in sector_data.items():
            if data.get('status') == 'success':
                sectors.append(sector)
                scores.append(data.get('overall_score', 0))
        
        if not sectors:
            return self._create_empty_chart("No valid sector data")
        
        # Create horizontal bar chart
        fig = go.Figure(data=[
            go.Bar(
                y=sectors,
                x=scores,
                orientation='h',
                marker_color=[self._get_score_color(score) for score in scores],
                text=[f'{score:.1f}' for score in scores],
                textposition='auto'
            )
        ])
        
        fig.update_layout(
            title="Sector Performance Comparison",
            xaxis_title="Overall Score",
            yaxis_title="Sectors",
            height=max(400, len(sectors) * 30),
            template="plotly_white"
        )
        
        return fig
    
    def plot_sector_heatmap(self, sector_data: Dict) -> go.Figure:
        """Create a heatmap of sector metrics"""
        
        if not sector_data:
            return self._create_empty_chart("No sector data available")
        
        # Prepare data for heatmap
        sectors = []
        metrics = ['Performance', 'Recommendations', 'News Sentiment', 'Technical']
        values = []
        
        for sector, data in sector_data.items():
            if data.get('status') == 'success':
                sectors.append(sector.replace(' ', '<br>'))  # Break long names
                
                # Extract metric values (normalize to 0-100 scale)
                perf_score = data.get('performance', {}).get('avg_1w_return', 0) * 10 + 50
                rec_score = data.get('recommendations', {}).get('buy_percentage', 50)
                news_score = (data.get('news_sentiment', {}).get('average_sentiment', 0) + 1) * 50
                tech_score = data.get('technical_indicators', {}).get('overall_technical_score', 50)
                
                values.append([perf_score, rec_score, news_score, tech_score])
        
        if not sectors:
            return self._create_empty_chart("No valid sector data for heatmap")
        
        # Create heatmap
        fig = go.Figure(data=go.Heatmap(
            z=values,
            x=metrics,
            y=sectors,
            colorscale='RdYlGn',
            zmid=50,
            colorbar=dict(title="Score"),
            hovertemplate='<b>%{y}</b><br>%{x}: %{z:.1f}<extra></extra>'
        ))
        
        fig.update_layout(
            title="Sector Metrics Heatmap",
            height=max(400, len(sectors) * 40),
            template="plotly_white"
        )
        
        return fig
    
    def plot_sector_trends(self, sector_performance: Dict) -> go.Figure:
        """Plot sector performance trends"""
        
        if not sector_performance:
            return self._create_empty_chart("No trend data available")
        
        fig = go.Figure()
        
        # Plot trends for each sector (if historical data was available)
        for sector, data in sector_performance.items():
            if data.get('status') == 'success':
                # For now, show current performance
                # In a real app, you'd have historical data
                performance = data.get('performance', {})
                returns = [
                    performance.get('avg_1d_return', 0),
                    performance.get('avg_1w_return', 0), 
                    performance.get('avg_1m_return', 0)
                ]
                periods = ['1 Day', '1 Week', '1 Month']
                
                fig.add_trace(
                    go.Scatter(
                        x=periods,
                        y=returns,
                        mode='lines+markers',
                        name=sector,
                        line=dict(width=2),
                        hovertemplate=f'<b>{sector}</b><br>%{{x}}: %{{y:.2f}}%<extra></extra>'
                    )
                )
        
        fig.update_layout(
            title="Sector Performance Trends",
            xaxis_title="Time Period",
            yaxis_title="Return (%)",
            hovermode="x unified",
            height=self.height,
            template="plotly_white"
        )
        
        return fig
    
    def _get_score_color(self, score: float) -> str:
        """Get color based on score"""
        if score >= 75:
            return '#28a745'  # Green
        elif score >= 50:
            return '#ffc107'  # Yellow
        else:
            return '#dc3545'  # Red
    
    def _create_empty_chart(self, message: str) -> go.Figure:
        """Create an empty chart with message"""
        fig = go.Figure()
        fig.add_annotation(
            text=message,
            xref="paper", yref="paper",
            x=0.5, y=0.5,
            showarrow=False,
            font=dict(size=16, color="gray")
        )
        fig.update_layout(
            xaxis=dict(visible=False),
            yaxis=dict(visible=False),
            height=self.height,
            template="plotly_white"
        )
        return fig

class RecommendationCharts:
    """Charts for ML recommendations and model results"""
    
    def __init__(self):
        self.colors = CHART_CONFIG['colors']
    
    def plot_recommendation_distribution(self, recommendations: List[Dict]) -> go.Figure:
        """Plot distribution of buy/sell/hold recommendations"""
        
        if not recommendations:
            return self._create_empty_chart("No recommendations available")
        
        # Count decisions
        decisions = [rec.get('decision', 'Unknown') for rec in recommendations]
        decision_counts = pd.Series(decisions).value_counts()
        
        # Create pie chart
        fig = go.Figure(data=[
            go.Pie(
                labels=decision_counts.index,
                values=decision_counts.values,
                hole=0.4,
                marker_colors=[
                    self.colors['buy_signal'] if label == 'Buy' 
                    else self.colors['sell_signal'] if label == 'Sell'
                    else self.colors['hold_signal'] if label == 'Hold'
                    else 'gray'
                    for label in decision_counts.index
                ]
            )
        ])
        
        fig.update_layout(
            title="Recommendation Distribution",
            height=400,
            template="plotly_white"
        )
        
        return fig
    
    def plot_prediction_accuracy(self, df: pd.DataFrame, predictions: np.array,
                               ticker: str) -> go.Figure:
        """Plot actual vs predicted prices"""
        
        if df is None or df.empty or predictions is None:
            return self._create_empty_chart("No prediction data available")
        
        fig = go.Figure()
        
        # Actual prices
        fig.add_trace(
            go.Scatter(
                x=df.index,
                y=df['Close'],
                mode='lines',
                name='Actual',
                line=dict(color='blue', width=2)
            )
        )
        
        # Predicted prices
        if len(predictions) == len(df):
            fig.add_trace(
                go.Scatter(
                    x=df.index,
                    y=predictions,
                    mode='lines',
                    name='Predicted',
                    line=dict(color='red', width=2, dash='dash')
                )
            )
        
        fig.update_layout(
            title=f"{ticker} - Actual vs Predicted Prices",
            xaxis_title="Date",
            yaxis_title="Price ($)",
            hovermode="x unified",
            height=400,
            template="plotly_white"
        )
        
        return fig
    
    def _create_empty_chart(self, message: str) -> go.Figure:
        """Create empty chart with message"""
        fig = go.Figure()
        fig.add_annotation(
            text=message,
            xref="paper", yref="paper",
            x=0.5, y=0.5,
            showarrow=False,
            font=dict(size=16, color="gray")
        )
        fig.update_layout(
            xaxis=dict(visible=False),
            yaxis=dict(visible=False),
            height=400,
            template="plotly_white"
        )
        return fig

# Utility functions
def create_stock_chart(df: pd.DataFrame, ticker: str, chart_type: str = "price") -> go.Figure:
    """Create stock chart based on type"""
    chart_creator = StockCharts()
    
    if chart_type == "price":
        return chart_creator.plot_price_with_ma(df, ticker)
    elif chart_type == "rsi":
        return chart_creator.plot_rsi(df, ticker)
    elif chart_type == "macd":
        return chart_creator.plot_macd(df, ticker)
    elif chart_type == "bollinger":
        return chart_creator.plot_bollinger_bands(df, ticker)
    elif chart_type == "volume":
        return chart_creator.plot_volume_analysis(df, ticker)
    elif chart_type == "candlestick":
        return chart_creator.plot_candlestick(df, ticker)
    else:
        return chart_creator.plot_price_with_ma(df, ticker)

def create_sector_chart(sector_data: Dict, chart_type: str = "performance") -> go.Figure:
    """Create sector analysis chart based on type"""
    chart_creator = SectorCharts()
    
    if chart_type == "performance":
        return chart_creator.plot_sector_performance(sector_data)
    elif chart_type == "heatmap":
        return chart_creator.plot_sector_heatmap(sector_data)
    elif chart_type == "trends":
        return chart_creator.plot_sector_trends(sector_data)
    else:
        return chart_creator.plot_sector_performance(sector_data)






