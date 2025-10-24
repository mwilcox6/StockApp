"""
Recommender Module
Handles XGBoost model training, predictions, and recommendation generation
"""

import streamlit as st
import pandas as pd
import numpy as np
import xgboost as xgb
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, r2_score, mean_squared_error
from sklearn.multioutput import MultiOutputRegressor
from ta import momentum, trend, volume, volatility
import yfinance as yf
from typing import List, Dict, Tuple, Optional
from datetime import datetime, timedelta

from .constants import (
    XGBOOST_PARAMS, MODEL_FEATURES, ENHANCED_MODEL_FEATURES, TRAINING_CONFIG,
    CACHE_CONFIG, get_all_tickers, DEFAULT_TICKERS,
    ENHANCED_MODEL_CONFIG
)
from .data_fetcher import DataFetcher, MarketDataFetcher
from .news_api import NewsAPI, NewsAnalyzer

class ModelTrainer:
    """Handles XGBoost model training and caching"""
    
    def __init__(self):
        self.data_fetcher = DataFetcher()
        self.market_fetcher = MarketDataFetcher()
    
    @st.cache_resource(ttl=CACHE_CONFIG['model_ttl'])
    def train_xgboost_model(_self, ticker: str, X: pd.DataFrame, y: pd.Series) -> Optional[xgb.XGBRegressor]:
        """Train XGBoost model for a single ticker"""
        if len(X) < TRAINING_CONFIG['min_data_points']:
            return None
            
        try:
            model = xgb.XGBRegressor(**XGBOOST_PARAMS)
            model.fit(X, y)
            return model
        except Exception as e:
            st.error(f"Model training failed for {ticker}: {e}")
            return None
    
    @st.cache_resource(ttl=CACHE_CONFIG['model_ttl'])
    def train_multioutput_model(_self, X: pd.DataFrame, y: pd.DataFrame) -> Optional[MultiOutputRegressor]:
        """Train multi-output XGBoost model for multiple targets"""
        try:
            # Validate input shapes
            if len(X) != len(y) or len(X) < TRAINING_CONFIG['min_data_points']:
                return None
            
            # Ensure y is properly formatted for MultiOutputRegressor
            y_values = y.values
            
            # Check if any column is 2D when it should be 1D
            if len(y_values.shape) > 2:
                return None
                
            # Ensure no NaN or infinite values
            if np.any(np.isnan(y_values)) or np.any(np.isinf(y_values)):
                # Create mask for valid rows
                valid_mask = ~(np.isnan(y_values).any(axis=1) | np.isinf(y_values).any(axis=1))
                y_values = y_values[valid_mask]
                X_values = X.values[valid_mask]
                
                if len(y_values) < TRAINING_CONFIG['min_data_points']:
                    return None
            else:
                X_values = X.values
            
            # Train the model
            base_model = xgb.XGBRegressor(**XGBOOST_PARAMS)
            multioutput_model = MultiOutputRegressor(base_model)
            multioutput_model.fit(X_values, y_values)
            
            return multioutput_model
            
        except Exception as e:
            st.error(f"Multi-output model training failed: {e}")
            return None

class StockRecommender:
    """Generate stock recommendations using XGBoost"""
    
    def __init__(self):
        self.trainer = ModelTrainer()
        self.data_fetcher = DataFetcher()
    
    def generate_recommendations(self, tickers: List[str], show_metrics: bool = False) -> List[Dict]:
        """
        Generate stock recommendations for given tickers
        """
        recommendations = []
        
        for ticker in tickers:
            try:
                rec = self._analyze_single_ticker(ticker, show_metrics)
                recommendations.append(rec)
            except Exception as e:
                recommendations.append({
                    "ticker": ticker,
                    "decision": "Error",
                    "predicted": "-",
                    "current": "-",
                    "reason": f"Analysis failed: {str(e)}"
                })
        
        return recommendations
    
    def _analyze_single_ticker(self, ticker: str, show_metrics: bool = False) -> Dict:
        """Analyze a single ticker and generate recommendation"""
        
        # Download and prepare data
        df = yf.download(ticker, period="2y", interval="1d", auto_adjust=True)
        
        # Handle MultiIndex columns from yfinance
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        
        if df is None or df.empty or len(df) < TRAINING_CONFIG['min_data_points']:
            return {
                "ticker": ticker,
                "decision": "Insufficient Data",
                "predicted": "-",
                "current": "-",
                "reason": "Not enough historical data available"
            }
        
        # Add technical indicators
        df = self._add_technical_indicators(df)
        df.dropna(inplace=True)
        
        if len(df) < TRAINING_CONFIG['min_data_points']:
            return {
                "ticker": ticker,
                "decision": "Insufficient Data",
                "predicted": "-", 
                "current": "-",
                "reason": "Not enough data after adding indicators"
            }
        
        # Prepare features and target
        X = df[MODEL_FEATURES]
        y = df['Close'].shift(-1)[:-1]  # Next day's close price
        X = X[:-1]  # Align with y
        
        # Get latest data for prediction
        latest_X = X.tail(1)
        
        # Train model
        model = self.trainer.train_xgboost_model(ticker, X, y)
        if model is None:
            return {
                "ticker": ticker,
                "decision": "Training Failed",
                "predicted": "-",
                "current": "-", 
                "reason": "Model training failed"
            }
        
        # Show metrics if requested
        if show_metrics:
            y_pred = model.predict(X)
            mae = mean_absolute_error(y, y_pred)
            r2 = r2_score(y, y_pred)
            st.write(f"📈 **{ticker}** — MAE: `{mae:.2f}`, R²: `{r2:.2f}`")
        
        # Make prediction
        pred_price = model.predict(latest_X)[0]
        current_price = df['Close'].iloc[-1]
        
        # Generate decision
        decision, reason = self._make_decision(pred_price, current_price)
        
        # Calculate confidence based on prediction difference
        price_diff_pct = abs((pred_price - current_price) / current_price) * 100
        confidence = min(95, max(60, 100 - price_diff_pct * 2))  # Higher confidence for smaller price changes
        
        return {
            "ticker": ticker,
            "decision": decision,
            "predicted": f"${pred_price:.2f}",
            "current": f"${current_price:.2f}",
            "reason": reason,
            # Additional fields for sector analysis display compatibility
            "price": current_price,
            "target_price": pred_price, 
            "price_target": pred_price,  # Alternative field name
            "confidence": confidence  # Return as number, not formatted string
        }
    
    def _add_technical_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add technical indicators required for the model"""
        # Moving Averages
        df['50_MA'] = df['Close'].rolling(window=50).mean()
        df['200_MA'] = df['Close'].rolling(window=200).mean()
        
        # RSI
        df['RSI'] = momentum.RSIIndicator(df['Close']).rsi()
        
        # MACD
        macd = trend.MACD(df['Close'])
        df['MACD'] = macd.macd()
        df['MACD_Signal'] = macd.macd_signal()
        
        # ATR
        df['ATR'] = volatility.AverageTrueRange(df['High'], df['Low'], df['Close']).average_true_range()
        
        # Stochastic
        stoch = momentum.StochasticOscillator(df['High'], df['Low'], df['Close'])
        df['Stoch_%K'] = stoch.stoch()
        
        # Bollinger Bands
        bb = volatility.BollingerBands(df['Close'])
        df['Bollinger_High'] = bb.bollinger_hband()
        df['Bollinger_Low'] = bb.bollinger_lband()
        
        # OBV
        df['OBV'] = volume.OnBalanceVolumeIndicator(df['Close'], df['Volume']).on_balance_volume()
        
        return df
    
    def _make_decision(self, pred_price: float, current_price: float) -> Tuple[str, str]:
        """Make buy/hold/sell decision based on prediction"""
        margin = current_price * 0.01  # 1% margin
        
        if pred_price > current_price + margin:
            decision = "Buy"
            pct_change = ((pred_price - current_price) / current_price) * 100
            reason = f"Predicted price (${pred_price:.2f}) is {pct_change:.1f}% higher than current (${current_price:.2f})"
        elif pred_price < current_price - margin:
            decision = "Sell"
            pct_change = ((current_price - pred_price) / current_price) * 100
            reason = f"Predicted price (${pred_price:.2f}) is {pct_change:.1f}% lower than current (${current_price:.2f})"
        else:
            decision = "Hold"
            reason = f"Predicted price (${pred_price:.2f}) is close to current price (${current_price:.2f})"
        
        return decision, reason

class EntryExitRecommender:
    """Generate entry/exit recommendations with price targets"""
    
    def __init__(self):
        self.trainer = ModelTrainer()
    
    def generate_entry_exit_recommendations(self, tickers: List[str], investment_amount: float = 5000, analysis_config: Dict = None, share_preferences: Dict = None) -> List[Dict]:
        """Generate entry/exit recommendations for given tickers with configurable analysis periods"""
        
        # Set default analysis configuration
        if analysis_config is None:
            analysis_config = {
                'data_period': '2y',
                'prediction_horizon': 10,
                'exit_strategy': 'Max Price (Optimistic)'
            }
        
        recommendations = []
        
        for ticker in tickers:
            try:
                rec = self._analyze_entry_exit(ticker, investment_amount, analysis_config, share_preferences)
                recommendations.append(rec)
            except Exception as e:
                recommendations.append({
                    "ticker": ticker,
                    "entry_price": "-",
                    "exit_price": "-", 
                    "suggested_volume": "-",
                    "reason": f"Analysis failed: {str(e)}"
                })
        
        return recommendations
    
    def _analyze_entry_exit(self, ticker: str, investment_amount: float = 5000, analysis_config: Dict = None, share_preferences: Dict = None) -> Dict:
        """Analyze entry/exit points for a single ticker with configurable periods"""
        
        # Set default configuration if not provided
        if analysis_config is None:
            analysis_config = {
                'data_period': '2y',
                'prediction_horizon': 10,
                'exit_strategy': 'Max Price (Optimistic)'
            }
        
        # Extract configuration parameters
        data_period = analysis_config.get('data_period', '2y')
        prediction_horizon = analysis_config.get('prediction_horizon', 10)
        exit_strategy = analysis_config.get('exit_strategy', 'Max Price (Optimistic)')
        
        # Download data with configurable period
        df = yf.download(ticker, period=data_period, interval="1d", auto_adjust=True)
        
        # Handle MultiIndex columns from yfinance
        if isinstance(df.columns, pd.MultiIndex):
            # Flatten MultiIndex columns - keep only the first level (OHLCV names)
            df.columns = df.columns.get_level_values(0)
        
        if df is None or df.empty or len(df) < TRAINING_CONFIG['min_data_points']:
            return {
                "ticker": ticker,
                "entry_price": "-",
                "exit_price": "-",
                "suggested_volume": "-",
                "reason": "Insufficient data"
            }
        # Ensure all price/volume columns are 1D (cleanup after MultiIndex flattening)
        for col in ['Open', 'High', 'Low', 'Close', 'Volume']:
            if col in df.columns and df[col].values.ndim > 1:
                df[col] = df[col].squeeze()
        
        # Add technical indicators
        df = self._add_technical_indicators(df)
        df.dropna(inplace=True)
        
        # Prepare features
        features = ['50_MA', '200_MA', 'RSI', 'MACD', 'MACD_Signal', 'ATR', 
                   'Stoch_%K', 'Bollinger_High', 'Bollinger_Low', 'OBV']
        
        # Ensure all features exist in the dataframe
        missing_features = [f for f in features if f not in df.columns]
        if missing_features:
            return {
                "ticker": ticker,
                "entry_price": "-",
                "exit_price": "-",
                "suggested_volume": "-",
                "reason": f"Missing technical indicators: {', '.join(missing_features)}"
            }
        
        X = df[features].copy()
        
        # Ensure all features are 1D
        for feature in features:
            if hasattr(X[feature], 'values') and X[feature].values.ndim > 1:
                X[feature] = X[feature].values.flatten()
        
        # Create labels for entry/exit model
        try:
            # Create target variables
            close_prices = df['Close']
            volumes = df['Volume']
            
            # Entry price: current close
            entry_prices = close_prices.values
            
            # Exit price calculation based on selected strategy
            if exit_strategy == "Max Price (Optimistic)":
                # Maximum price in the prediction horizon
                exit_prices = close_prices.shift(-1).rolling(window=prediction_horizon, min_periods=1).max()
            elif exit_strategy == "Average Price (Realistic)":
                # Average price in the prediction horizon
                exit_prices = close_prices.shift(-1).rolling(window=prediction_horizon, min_periods=1).mean()
            else:  # Conservative Exit
                # Conservative: 75th percentile of prices in prediction horizon
                exit_prices = close_prices.shift(-1).rolling(window=prediction_horizon, min_periods=1).quantile(0.75)
            
            exit_prices = exit_prices.bfill().fillna(close_prices).values
            
            # Suggested volume: based on prediction horizon
            suggested_volumes = volumes.rolling(window=prediction_horizon, min_periods=1).mean() * 0.1
            suggested_volumes = suggested_volumes.fillna(volumes.mean() * 0.1).astype(int).values
            
            # Create target DataFrame with proper alignment - shift for future prediction
            shift_amount = prediction_horizon
            max_len = len(df)
            
            if max_len <= shift_amount:
                return {
                    "ticker": ticker,
                    "entry_price": "-",
                    "exit_price": "-",
                    "suggested_volume": "-",
                    "reason": "Insufficient data after alignment"
                }
            
            # Align all arrays to the same length before shifting
            min_array_len = min(len(entry_prices), len(exit_prices), len(suggested_volumes))
            
            # Create target dataframe with proper future alignment
            # Use current data to predict future values
            target_data = {
                'Entry_Price': entry_prices[:min_array_len-shift_amount],  # Current prices (features predict these)
                'Exit_Price': exit_prices[shift_amount:min_array_len],      # Future exit prices  
                'Suggested_Volume': suggested_volumes[:min_array_len-shift_amount]  # Current volume patterns
            }
            
            # Create DataFrame and ensure all columns are 1D
            y = pd.DataFrame(target_data)
            
            # Remove any remaining NaN values
            y = y.dropna()
            
            # Align features with labels
            X = X.iloc[:len(y)].copy()
            
            if len(X) < 50:  # Need minimum data for training
                return {
                    "ticker": ticker,
                    "entry_price": "-",
                    "exit_price": "-",
                    "suggested_volume": "-",
                    "reason": "Insufficient data for entry/exit analysis"
                }
            
            # Final alignment check
            if len(X) != len(y):
                min_len = min(len(X), len(y))
                X = X.iloc[:min_len].copy()
                y = y.iloc[:min_len].copy()
            
        except Exception as e:
            return {
                "ticker": ticker,
                "entry_price": "-",
                "exit_price": "-",
                "suggested_volume": "-",
                "reason": f"Data preparation error: {str(e)}"
            }
        
        # Train model
        try:
            model = self.trainer.train_multioutput_model(X, y)
            if model is None:
                return {
                    "ticker": ticker,
                    "entry_price": "-",
                    "exit_price": "-", 
                    "suggested_volume": "-",
                    "reason": "Model training failed"
                }
        except Exception as e:
            return {
                "ticker": ticker,
                "entry_price": "-",
                "exit_price": "-", 
                "suggested_volume": "-",
                "reason": f"Model training error: {str(e)}"
            }
        
        # Make prediction
        try:
            X_latest = X.tail(1)
            predictions = model.predict(X_latest)
            
            # Convert predictions to dense array if it's a sparse matrix or ensure it's a numpy array
            predictions = np.asarray(predictions)
            pred_entry, pred_exit, _ = predictions[0]  # We ignore volume prediction now
            
            # Ensure predictions are valid numbers
            if np.isnan(pred_entry) or np.isnan(pred_exit):
                return {
                    "ticker": ticker,
                    "entry_price": "-",
                    "exit_price": "-",
                    "suggested_volume": "-",
                    "reason": "Invalid predictions generated"
                }
            
            # Generate reason - using safer string formatting with configurable horizon
            if pred_exit > pred_entry * 1.05:
                gain_pct = round(((pred_exit/pred_entry - 1) * 100), 1)
                reason = "Potential for " + str(gain_pct) + "% gain over " + str(prediction_horizon) + " days (" + exit_strategy.split('(')[0].strip() + ")"
            else:
                reason = "Limited upside predicted over " + str(prediction_horizon) + " days based on technical analysis"
            
            # Calculate realistic volume based on investment amount (supporting partial shares)
            entry_price_float = float(pred_entry)
            exit_price_float = float(pred_exit)
            
            # Handle share preferences (fractional vs whole shares)
            use_fractional = True
            if share_preferences:
                use_fractional = share_preferences.get('use_fractional_shares', True)
            
            # Calculate shares based on user preference
            if entry_price_float > 0:
                # Calculate exact fractional shares first
                fractional_shares = investment_amount / entry_price_float
                
                if use_fractional:
                    # Use fractional shares - exact capital allocation
                    final_shares = fractional_shares
                    actual_investment = fractional_shares * entry_price_float
                    
                    # Format for display with appropriate precision
                    if fractional_shares >= 1:
                        shares_display = f"{fractional_shares:.4f}".rstrip('0').rstrip('.')
                    elif fractional_shares >= 0.1:
                        shares_display = f"{fractional_shares:.5f}".rstrip('0').rstrip('.')
                    else:
                        shares_display = f"{fractional_shares:.6f}".rstrip('0').rstrip('.')
                
                else:
                    # Use whole shares only
                    whole_shares = int(fractional_shares)  # Floor to whole number
                    final_shares = whole_shares
                    actual_investment = whole_shares * entry_price_float
                    
                    # Calculate remaining cash
                    remaining_cash = investment_amount - actual_investment
                    
                    shares_display = str(whole_shares)
                    
                    # Add info about remaining cash if significant
                    if remaining_cash >= 1.0:
                        shares_display += f" (${remaining_cash:.2f} remaining)"
                
            else:
                final_shares = 0
                shares_display = "0"
                actual_investment = 0
            
            # Format the values
            entry_price_str = "$" + str(round(entry_price_float, 2))
            exit_price_str = "$" + str(round(exit_price_float, 2))
            
            return {
                "ticker": str(ticker),
                "entry_price": entry_price_str,
                "exit_price": exit_price_str,
                "suggested_volume": shares_display,  # Now supports fractional or whole shares
                "fractional_shares": final_shares,  # Raw number for calculations
                "actual_investment": round(actual_investment, 2),  # Actual dollar amount invested
                "investment_amount": investment_amount,  # Original target amount
                "use_fractional_shares": use_fractional,  # Whether fractional shares are being used
                "reason": str(reason)
            }
            
        except Exception as e:
            return {
                "ticker": ticker,
                "entry_price": "-",
                "exit_price": "-",
                "suggested_volume": "-",
                "reason": f"Prediction error: {str(e)}"
        }
    
    def _add_technical_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add technical indicators for entry/exit analysis"""
        # Same as stock recommender but ensuring all required indicators
        df['50_MA'] = df['Close'].rolling(window=50).mean()
        df['200_MA'] = df['Close'].rolling(window=200).mean()
        rsi_indicator = momentum.RSIIndicator(df['Close'])
        rsi_values = rsi_indicator.rsi()
        df['RSI'] = np.asarray(rsi_values).flatten() if hasattr(rsi_values, '__array__') or hasattr(rsi_values, 'values') else rsi_values
        
        macd = trend.MACD(df['Close'])
        df['MACD'] = macd.macd()
        df['MACD_Signal'] = macd.macd_signal()
        # Flatten MACD and MACD_Signal if needed
        macd_values = macd.macd()
        df['MACD'] = np.asarray(macd_values).flatten() if hasattr(macd_values, '__array__') or hasattr(macd_values, 'values') else macd_values
        macd_signal = macd.macd_signal()
        df['MACD_Signal'] = macd_signal.to_numpy().flatten() if hasattr(macd_signal, 'to_numpy') else macd_signal
        
        atr_indicator = volatility.AverageTrueRange(df['High'], df['Low'], df['Close'])
        atr_values = atr_indicator.average_true_range()
        df['ATR'] = np.asarray(atr_values).flatten() if hasattr(atr_values, '__array__') or hasattr(atr_values, 'values') else atr_values
        
        stoch = momentum.StochasticOscillator(df['High'], df['Low'], df['Close'])
        stoch_values = stoch.stoch()
        df['Stoch_%K'] = stoch_values.to_numpy().flatten() if hasattr(stoch_values, 'to_numpy') else stoch_values
        
        bb = volatility.BollingerBands(df['Close'])
        bb_high = bb.bollinger_hband()
        bb_low = bb.bollinger_lband()
        df['Bollinger_High'] = np.asarray(bb_high).flatten() if hasattr(bb_high, '__array__') or hasattr(bb_high, 'values') else bb_high
        df['Bollinger_Low'] = np.asarray(bb_low).flatten() if hasattr(bb_low, '__array__') or hasattr(bb_low, 'values') else bb_low

        obv_indicator = volume.OnBalanceVolumeIndicator(df['Close'], df['Volume'])
        obv_values = obv_indicator.on_balance_volume()   
        df['OBV'] = obv_values.to_numpy().flatten() if hasattr(obv_values, 'to_numpy') else obv_values
        
        # FINAL SAFETY CHECK: Ensure ALL columns are 1D
        indicator_columns = ['50_MA', '200_MA', 'RSI', 'MACD', 'MACD_Signal', 'ATR', 
                           'Stoch_%K', 'Bollinger_High', 'Bollinger_Low', 'OBV']
        
        for col in indicator_columns:
            if col in df.columns:
                values = df[col].values
                if len(values.shape) > 1:
                    df[col] = values.flatten()
        
        return df

class EnhancedMultiFactorRecommender:
    """
    Enhanced AI Recommender addressing key limitations:
    1. Multi-factor analysis (technical + fundamental + sentiment + market context)  
    2. Multiple prediction horizons (1-30 days)
    3. Market regime detection and adaptive modeling
    4. Ensemble methods with auto-selection
    """
    
    def __init__(self):
        self.trainer = ModelTrainer() 
        self.news_api = NewsAPI()
        try:
            self.news_analyzer = NewsAnalyzer()
        except Exception:
            self.news_analyzer = None
        self.data_fetcher = DataFetcher()
        
        # Initialize ensemble models
        self.models = {
            'xgboost': xgb.XGBRegressor(**XGBOOST_PARAMS),
            'lightgbm': None,  # Will import if available
            'catboost': None   # Will import if available  
        }
        
        # Try to import optional ML libraries
        self._initialize_optional_models()
    
    def _initialize_optional_models(self):
        """Initialize optional ML models if libraries are available"""
        try:
            import lightgbm as lgb
            self.models['lightgbm'] = lgb.LGBMRegressor(
                n_estimators=100, max_depth=4, learning_rate=0.1, random_state=42
            )
        except ImportError:
            pass
            
        try:
            import catboost as cb
            self.models['catboost'] = cb.CatBoostRegressor(
                iterations=100, depth=4, learning_rate=0.1, random_state=42, verbose=False
            )
        except ImportError:
            pass
    
    def generate_enhanced_recommendations(
        self, 
        tickers: List[str], 
        investment_amount: float = 5000,
        analysis_config: Dict = None,
        use_enhanced_features: bool = True,
        use_sentiment: bool = True
    ) -> List[Dict]:
        """Generate enhanced multi-factor recommendations"""
        recommendations = []
        for ticker in tickers:
            try:
                # Pass use_sentiment to control sentiment factor inclusion
                enhanced_data = self._prepare_enhanced_data(ticker, analysis_config, use_sentiment)
                
                if enhanced_data is None:
                    recommendations.append(self._create_error_recommendation(ticker, "Data preparation failed - no base data available"))
                    continue
                
                if enhanced_data.empty:
                    recommendations.append(self._create_error_recommendation(ticker, "Data preparation failed - empty dataset"))
                    continue
                
                # Detect market regime for this ticker
                market_regime = self._detect_market_regime(enhanced_data)
                
                # Generate multi-horizon predictions
                predictions = self._generate_multi_horizon_predictions(enhanced_data, market_regime)
                
                # Create enhanced recommendation
                recommendation = self._create_enhanced_recommendation(
                    ticker, enhanced_data, predictions, investment_amount, market_regime
                )
                
                recommendations.append(recommendation)
                
            except Exception as e:
                recommendations.append(self._create_error_recommendation(ticker, str(e)))
        
        return recommendations
    
    def _prepare_enhanced_data(self, ticker: str, analysis_config: Dict, use_sentiment: bool = True) -> Optional[pd.DataFrame]:
        """Prepare comprehensive dataset with technical + fundamental + sentiment + market context"""
        
        # Get base technical data
        data_period = analysis_config.get('data_period', '2y') if analysis_config else '2y'
        end_date = datetime.now().date()
        start_date = end_date - timedelta(days=self._period_to_days(data_period))
        
        df = self.data_fetcher.load_and_process_data(ticker, start_date, end_date)
        if df is None or df.empty:
            return None
        
        # Add technical indicators (already done by data_fetcher)
        
        # Add advanced technical indicators for enhanced model
        df = self._add_advanced_technical_indicators(df)
        
        # Add fundamental factors
        df = self._add_fundamental_factors(df, ticker)
        
        # Conditionally add sentiment factors based on user preference
        if use_sentiment:
            df = self._add_sentiment_factors(df, ticker)
        else:
            # Add default sentiment factors (neutral) to maintain model compatibility
            sentiment_cols = [
                'News_Sentiment_Score', 'News_Volume', 'Sentiment_Momentum',
                'Social_Sentiment', 'Analyst_Sentiment', 'Options_Put_Call_Ratio',
                'Insider_Trading_Signal', 'Institutional_Flow'
            ]
            for col in sentiment_cols:
                df[col] = 0.0
        
        # Add market context factors
        df = self._add_market_context_factors(df)
        
        # Add risk assessment factors
        df = self._add_risk_factors(df)
        
        return df
    
    def _add_fundamental_factors(self, df: pd.DataFrame, ticker: str) -> pd.DataFrame:
        """Add comprehensive fundamental analysis factors to the dataset"""
        
        try:
            # Get fundamental data from yfinance
            stock = yf.Ticker(ticker)
            info = stock.info
            
            # Core fundamental metrics
            pe_ratio = info.get('trailingPE', np.nan)
            pb_ratio = info.get('priceToBook', np.nan)  
            ps_ratio = info.get('priceToSalesTrailing12Months', np.nan)
            div_yield = info.get('dividendYield', 0.0) or 0.0
            
            # Ensure dividend yield is a decimal (e.g., 0.007 for 0.7%), not percentage
            if div_yield and div_yield > 1.0:
                div_yield = div_yield / 100.0
            
            market_cap = info.get('marketCap', np.nan)
            market_cap_log = np.log10(market_cap) if market_cap and market_cap > 0 else np.nan
            
            # Enhanced fundamental metrics
            roe = info.get('returnOnEquity', np.nan)
            roa = info.get('returnOnAssets', np.nan) 
            debt_to_equity = info.get('debtToEquity', np.nan)
            current_ratio = info.get('currentRatio', np.nan)
            profit_margin = info.get('profitMargins', np.nan)
            
            # Calculate advanced metrics
            eps_growth = info.get('earningsGrowth', np.nan)
            free_cash_flow = info.get('freeCashflow', np.nan)
            free_cash_flow_yield = (free_cash_flow / market_cap) if (free_cash_flow and market_cap) else np.nan
            
            # Price to sales growth (derived metric)
            sales_growth = info.get('revenueGrowth', np.nan)
            revenue_growth = sales_growth  # Store revenue growth
            price_to_sales_growth = ps_ratio / sales_growth if (ps_ratio and sales_growth and sales_growth != 0) else np.nan
            
            # Market cap tier classification
            if market_cap:
                if market_cap >= 200e9:  # $200B+
                    market_cap_tier = 4  # Mega cap
                elif market_cap >= 10e9:  # $10B-$200B  
                    market_cap_tier = 3  # Large cap
                elif market_cap >= 2e9:   # $2B-$10B
                    market_cap_tier = 2  # Mid cap
                else:  # Under $2B
                    market_cap_tier = 1  # Small cap
            else:
                market_cap_tier = np.nan
            
            # Add all fundamental factors to dataframe
            fundamental_factors = {
                # Core fundamentals
                'PE_Ratio': pe_ratio,
                'PB_Ratio': pb_ratio, 
                'PS_Ratio': ps_ratio,
                'Dividend_Yield': div_yield,
                'Market_Cap_Log': market_cap_log,
                'Revenue_Growth': revenue_growth,
                'Profit_Margin': profit_margin,
                
                # Enhanced fundamentals
                'EPS_Growth': eps_growth,
                'ROE': roe,
                'ROA': roa, 
                'Debt_to_Equity': debt_to_equity,
                'Current_Ratio': current_ratio,
                'Free_Cash_Flow_Yield': free_cash_flow_yield,
                'Price_to_Sales_Growth': price_to_sales_growth,
                'Market_Cap_Tier': market_cap_tier
            }
            
            for col, value in fundamental_factors.items():
                df[col] = value
                
        except Exception as e:
            # Fill with NaN if fundamental data unavailable
            fundamental_cols = [
                'PE_Ratio', 'PB_Ratio', 'PS_Ratio', 'Dividend_Yield', 'Market_Cap_Log', 
                'Revenue_Growth', 'Profit_Margin', 'EPS_Growth', 'ROE', 'ROA',
                'Debt_to_Equity', 'Current_Ratio', 'Free_Cash_Flow_Yield', 
                'Price_to_Sales_Growth', 'Market_Cap_Tier'
            ]
            for col in fundamental_cols:
                df[col] = np.nan
        
        return df
    
    def _add_sentiment_factors(self, df: pd.DataFrame, ticker: str) -> pd.DataFrame:
        """Add comprehensive sentiment analysis factors to the dataset"""
        
        try:
            # Core news sentiment
            if self.news_analyzer:
                news_impact_score = self.news_analyzer.get_news_impact_score(ticker)
                sentiment_analysis = self.news_analyzer.analyze_sentiment_trend(ticker)
                
                sentiment_score = sentiment_analysis.get('overall_score', 0.0)
                news_volume = sentiment_analysis.get('total_articles', 0)
            else:
                news_impact_score = 0.0
                sentiment_score = 0.0
                news_volume = 0
            
            # Calculate sentiment momentum (simplified version)
            sentiment_momentum = sentiment_score * 0.1  # Placeholder calculation
            
            # Enhanced sentiment factors (placeholders for now - would integrate real APIs)
            social_sentiment = self._calculate_social_sentiment(ticker)
            analyst_sentiment = self._calculate_analyst_sentiment(ticker) 
            options_sentiment = self._calculate_options_sentiment(ticker)
            insider_sentiment = self._calculate_insider_sentiment(ticker)
            institutional_flow = self._calculate_institutional_flow(ticker)
            
            # Add all sentiment factors
            sentiment_factors = {
                # Core sentiment
                'News_Sentiment_Score': sentiment_score,
                'News_Volume': news_volume, 
                'Sentiment_Momentum': sentiment_momentum,
                
                # Enhanced sentiment
                'Social_Sentiment': social_sentiment,
                'Analyst_Sentiment': analyst_sentiment,
                'Options_Put_Call_Ratio': options_sentiment,
                'Insider_Trading_Signal': insider_sentiment,
                'Institutional_Flow': institutional_flow
            }
            
            for col, value in sentiment_factors.items():
                df[col] = value
                
        except Exception as e:
            # Fill with neutral values if sentiment data unavailable
            sentiment_cols = [
                'News_Sentiment_Score', 'News_Volume', 'Sentiment_Momentum',
                'Social_Sentiment', 'Analyst_Sentiment', 'Options_Put_Call_Ratio',
                'Insider_Trading_Signal', 'Institutional_Flow'
            ]
            for col in sentiment_cols:
                df[col] = 0.0
        
        return df
    
    def _calculate_social_sentiment(self, ticker: str) -> float:
        """Calculate social media sentiment (placeholder)"""
        # Would integrate with Twitter/Reddit APIs
        return np.random.normal(0, 0.2)  # Placeholder: random sentiment around neutral
    
    def _calculate_analyst_sentiment(self, ticker: str) -> float:
        """Calculate analyst sentiment (placeholder)"""
        # Would integrate with analyst rating APIs
        return np.random.normal(0.1, 0.3)  # Placeholder: slightly positive bias
    
    def _calculate_options_sentiment(self, ticker: str) -> float:
        """Calculate options put/call ratio sentiment (placeholder)"""
        # Would fetch real options data
        return np.random.uniform(0.5, 1.5)  # Placeholder: put/call ratio
    
    def _calculate_insider_sentiment(self, ticker: str) -> float:
        """Calculate insider trading sentiment (placeholder)"""
        # Would track insider buying/selling
        return np.random.normal(0, 0.1)  # Placeholder: mostly neutral
    
    def _calculate_institutional_flow(self, ticker: str) -> float:
        """Calculate institutional money flow (placeholder)"""
        # Would track institutional buying/selling
        return np.random.normal(0, 0.15)  # Placeholder: institutional flow
    
    def _add_market_context_factors(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add market context and macro factors"""
        
        try:
            # Get VIX level (fear index)
            vix_data = yf.download('^VIX', period='5d', progress=False)
            current_vix = vix_data['Close'].iloc[-1] if not vix_data.empty else 20.0
            
            # Get market trend (SPY direction)
            spy_data = yf.download('SPY', period='30d', progress=False) 
            if not spy_data.empty:
                spy_returns = spy_data['Close'].pct_change(periods=20).iloc[-1]
                market_trend = 1.0 if spy_returns > 0 else -1.0
            else:
                market_trend = 0.0
            
            # Calculate relative volume
            if 'Volume' in df.columns:
                avg_volume = df['Volume'].rolling(window=20).mean()
                relative_volume = df['Volume'] / avg_volume
            else:
                relative_volume = 1.0
            
            # Sector momentum (placeholder - would need sector ETF data)
            sector_momentum = 0.0
            
            # Add to dataframe
            df['VIX_Level'] = current_vix
            df['Market_Trend'] = market_trend
            df['Sector_Momentum'] = sector_momentum
            df['Relative_Volume'] = relative_volume
            
        except Exception as e:
            # Fill with neutral values if market data unavailable
            df['VIX_Level'] = 20.0
            df['Market_Trend'] = 0.0
            df['Sector_Momentum'] = 0.0
            df['Relative_Volume'] = 1.0
        
        # Add advanced market context factors
        df = self._add_advanced_market_context(df)
        
        return df
    
    def _add_advanced_market_context(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add advanced market context factors for enhanced model"""
        try:
            # Market regime classification
            vix_level = df['VIX_Level'].iloc[-1] if 'VIX_Level' in df.columns else 20.0
            market_trend = df['Market_Trend'].iloc[-1] if 'Market_Trend' in df.columns else 0.0
            
            # Market regime (numeric encoding)
            if vix_level < 15 and market_trend > 0:
                market_regime = 4.0  # Low vol bull market
            elif vix_level < 15 and market_trend < 0:
                market_regime = 1.0  # Low vol bear market
            elif vix_level > 25:
                market_regime = 0.0  # High volatility
            elif market_trend > 0.1:
                market_regime = 3.0  # Bull market
            elif market_trend < -0.1:
                market_regime = 2.0  # Bear market  
            else:
                market_regime = 2.5  # Sideways market
            
            # Volatility regime
            if vix_level < 15:
                volatility_regime = 1.0  # Low
            elif vix_level < 25:
                volatility_regime = 2.0  # Normal
            else:
                volatility_regime = 3.0  # High
            
            # SPY correlation (simplified)
            correlation_spy = np.random.uniform(0.4, 0.8)  # Placeholder
            
            # Beta stability
            beta_stability = np.random.uniform(0.8, 1.2)  # Placeholder
            
            # Liquidity score
            if 'Volume' in df.columns and len(df) > 20:
                volume_std = df['Volume'].rolling(20).std().iloc[-1]
                volume_mean = df['Volume'].rolling(20).mean().iloc[-1]
                liquidity_score = 1.0 / (1.0 + volume_std / volume_mean) if volume_mean > 0 else 0.8
            else:
                liquidity_score = 0.8
            
            # Add advanced factors
            df['Market_Regime'] = market_regime
            df['Volatility_Regime'] = volatility_regime  
            df['Correlation_SPY'] = correlation_spy
            df['Beta_Stability'] = beta_stability
            df['Liquidity_Score'] = liquidity_score
            
        except Exception as e:
            # Default values for advanced market context
            df['Market_Regime'] = 2.5
            df['Volatility_Regime'] = 2.0
            df['Correlation_SPY'] = 0.6
            df['Beta_Stability'] = 1.0
            df['Liquidity_Score'] = 0.8
            
        return df
    
    def _add_advanced_technical_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add advanced technical indicators for enhanced model"""
        try:
            from ta import trend, momentum, volume as ta_volume, volatility
            
            # Advanced momentum indicators
            df['Williams_R'] = momentum.WilliamsRIndicator(df['High'], df['Low'], df['Close']).williams_r()
            df['CCI'] = trend.CCIIndicator(df['High'], df['Low'], df['Close']).cci()
            df['ROC'] = momentum.ROCIndicator(df['Close']).roc()
            df['MFI'] = ta_volume.MFIIndicator(df['High'], df['Low'], df['Close'], df['Volume']).money_flow_index()
            df['ADX'] = trend.ADXIndicator(df['High'], df['Low'], df['Close']).adx()
            
            # Parabolic SAR
            df['PSAR'] = trend.PSARIndicator(df['High'], df['Low'], df['Close']).psar()
            
            # EMAs
            df['EMA_12'] = trend.EMAIndicator(df['Close'], window=12).ema_indicator()
            df['EMA_26'] = trend.EMAIndicator(df['Close'], window=26).ema_indicator()
            
            # Volume indicators
            df['Volume_SMA'] = df['Volume'].rolling(window=20).mean()
            df['Price_Volume_Trend'] = ta_volume.VolumePriceTrendIndicator(df['Close'], df['Volume']).volume_price_trend()
            
            # Multi-timeframe analysis (simplified)
            df['RSI_Weekly'] = momentum.RSIIndicator(df['Close'], window=70).rsi()  # Approximate weekly RSI
            df['MACD_Weekly'] = trend.MACD(df['Close'], window_slow=130, window_fast=60).macd()  # Approximate weekly MACD
            
            # Trend strength
            df['Trend_Strength'] = abs(df['Close'] - df['Close'].shift(20)) / df['ATR']
            
            # Support/Resistance levels (simplified)
            df['Support_Level'] = df['Low'].rolling(window=20).min()
            df['Resistance_Level'] = df['High'].rolling(window=20).max()
            
            # Breakout signal
            df['Breakout_Signal'] = ((df['Close'] > df['Resistance_Level'].shift(1)) | 
                                    (df['Close'] < df['Support_Level'].shift(1))).astype(float)
            
        except Exception as e:
            # Fill with neutral values if indicators can't be calculated
            advanced_indicators = [
                'Williams_R', 'CCI', 'ROC', 'MFI', 'ADX', 'PSAR',
                'EMA_12', 'EMA_26', 'Volume_SMA', 'Price_Volume_Trend',
                'RSI_Weekly', 'MACD_Weekly', 'Trend_Strength',
                'Support_Level', 'Resistance_Level', 'Breakout_Signal'
            ]
            for indicator in advanced_indicators:
                if indicator not in df.columns:
                    df[indicator] = 0.0
        
        return df
    
    def _add_risk_factors(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add risk assessment factors for enhanced model"""
        try:
            # Downside risk (based on negative returns)
            returns = df['Close'].pct_change()
            negative_returns = returns[returns < 0]
            downside_risk = negative_returns.std() if len(negative_returns) > 0 else 0.0
            
            # Max drawdown risk
            rolling_max = df['Close'].expanding().max()
            drawdown = (df['Close'] - rolling_max) / rolling_max
            max_drawdown_risk = abs(drawdown.min())
            
            # Volatility risk (ATR-based)
            volatility_risk = df['ATR'].iloc[-1] / df['Close'].iloc[-1] if 'ATR' in df.columns else 0.02
            
            # Momentum risk (rapid price changes)
            momentum_risk = abs(returns.rolling(5).mean().iloc[-1]) if len(returns) > 5 else 0.0
            
            # Mean reversion risk (deviation from moving average)
            if '50_MA' in df.columns:
                mean_reversion_risk = abs(df['Close'].iloc[-1] - df['50_MA'].iloc[-1]) / df['50_MA'].iloc[-1]
            else:
                mean_reversion_risk = 0.0
            
            # Add risk factors
            df['Downside_Risk'] = downside_risk
            df['Max_Drawdown_Risk'] = max_drawdown_risk
            df['Volatility_Risk'] = volatility_risk
            df['Momentum_Risk'] = momentum_risk
            df['Mean_Reversion_Risk'] = mean_reversion_risk
            
        except Exception as e:
            # Default risk values
            risk_factors = ['Downside_Risk', 'Max_Drawdown_Risk', 'Volatility_Risk', 'Momentum_Risk', 'Mean_Reversion_Risk']
            for factor in risk_factors:
                df[factor] = 0.02  # 2% default risk
        
        return df
    
    def _get_enhanced_feature_defaults(self) -> Dict[str, float]:
        """Get comprehensive default values for all enhanced features"""
        return {
            # Core technical indicators
            '50_MA': 100.0, '200_MA': 100.0, 'RSI': 50.0, 'MACD': 0.0, 'MACD_Signal': 0.0,
            'ATR': 2.0, 'Stoch_%K': 50.0, 'Bollinger_High': 110.0, 'Bollinger_Low': 90.0, 'OBV': 1000000.0,
            
            # Advanced technical indicators
            'Williams_R': -50.0, 'CCI': 0.0, 'ROC': 0.0, 'MFI': 50.0, 'ADX': 25.0, 'PSAR': 100.0,
            'EMA_12': 100.0, 'EMA_26': 100.0, 'Volume_SMA': 1000000.0, 'Price_Volume_Trend': 0.0,
            
            # Multi-timeframe analysis
            'RSI_Weekly': 50.0, 'MACD_Weekly': 0.0, 'Trend_Strength': 1.0,
            'Support_Level': 95.0, 'Resistance_Level': 105.0, 'Breakout_Signal': 0.0,
            
            # Core fundamental metrics
            'PE_Ratio': 20.0, 'PB_Ratio': 3.0, 'PS_Ratio': 5.0, 'Dividend_Yield': 0.02,
            'Market_Cap_Log': 10.0, 'Revenue_Growth': 0.05, 'Profit_Margin': 0.15,
            
            # Enhanced fundamental metrics
            'EPS_Growth': 0.08, 'ROE': 0.15, 'ROA': 0.08, 'Debt_to_Equity': 0.5,
            'Current_Ratio': 2.0, 'Free_Cash_Flow_Yield': 0.05, 'Price_to_Sales_Growth': 1.0,
            'Market_Cap_Tier': 3.0,
            
            # Core sentiment factors
            'News_Sentiment_Score': 0.0, 'News_Volume': 5.0, 'Sentiment_Momentum': 0.0,
            
            # Enhanced sentiment factors
            'Social_Sentiment': 0.0, 'Analyst_Sentiment': 0.0, 'Options_Put_Call_Ratio': 1.0,
            'Insider_Trading_Signal': 0.0, 'Institutional_Flow': 0.0,
            
            # Core market context
            'VIX_Level': 20.0, 'Market_Trend': 0.0, 'Sector_Momentum': 0.0, 'Relative_Volume': 1.0,
            
            # Advanced market context
            'Market_Regime': 2.5, 'Volatility_Regime': 2.0, 'Correlation_SPY': 0.6,
            'Beta_Stability': 1.0, 'Liquidity_Score': 0.8,
            
            # Risk factors
            'Downside_Risk': 0.02, 'Max_Drawdown_Risk': 0.15, 'Volatility_Risk': 0.02,
            'Momentum_Risk': 0.01, 'Mean_Reversion_Risk': 0.05
        }
    
    def _detect_market_regime(self, df: pd.DataFrame) -> str:
        """Detect current market regime for adaptive modeling"""
        
        try:
            vix_level = df['VIX_Level'].iloc[-1]
            market_trend = df['Market_Trend'].iloc[-1] 
            relative_volume = df['Relative_Volume'].iloc[-1]
            
            # Define regime rules
            if vix_level > 30:
                regime = 'high_volatility'
            elif vix_level < 15 and abs(market_trend) > 0.5:
                regime = 'trending'
            elif relative_volume > 1.5:
                regime = 'high_volume'
            else:
                regime = 'normal'
            
            return regime
            
        except Exception:
            return 'normal'
    
    def _generate_multi_horizon_predictions(
        self, 
        df: pd.DataFrame, 
        market_regime: str
    ) -> Dict[int, Dict]:
        """Generate predictions for multiple time horizons"""
        
        predictions = {}
        
        # Use new multi-horizon configuration
        horizons_config = ENHANCED_MODEL_CONFIG['prediction_horizons']
        all_horizons = []
        for category, horizon_list in horizons_config.items():
            all_horizons.extend(horizon_list)
        
        # Sort horizons for consistent processing
        horizons = sorted(list(set(all_horizons)))
        
        for horizon in horizons:
            try:
                # Check if all required features are available
                missing_features = [col for col in ENHANCED_MODEL_FEATURES if col not in df.columns]
                if missing_features:
                    # Skip this horizon if missing critical features
                    continue
                
                # Prepare features and target for this horizon
                X = df[ENHANCED_MODEL_FEATURES].copy()
                
                # Enhanced handling of missing values with sophisticated defaults
                feature_defaults = self._get_enhanced_feature_defaults()
                
                for col in ENHANCED_MODEL_FEATURES:
                    if col in X.columns:
                        default_value = feature_defaults.get(col, 0.0)
                        X[col] = X[col].fillna(default_value)
                    else:
                        # Add missing column with default value
                        X[col] = feature_defaults.get(col, 0.0)
                
                # Ensure all values are finite (no inf or nan)
                X = X.replace([np.inf, -np.inf], 0.0)
                
                # Prepare target
                y = df['Close'].shift(-horizon).dropna()
                X = X[:-horizon] if horizon > 0 else X  # Align with y
                
                if len(X) < 50:  # Need minimum data
                    continue
                
                if len(X) != len(y):
                    continue
                
                # Validate that X contains finite values only
                if not np.isfinite(X.values).all():
                    X = X.fillna(0.0).replace([np.inf, -np.inf], 0.0)
                
                # Select best model for this regime and horizon using enhanced configuration
                model = self._select_enhanced_model_for_regime(market_regime, horizon)
                
                # Train and predict with error handling
                model.fit(X, y)
                latest_X = X.tail(1)
                
                # Ensure prediction is valid
                prediction = model.predict(latest_X)[0]
                if not np.isfinite(prediction):
                    prediction = df['Close'].iloc[-1]  # Fallback to current price
                
                # Calculate confidence based on model performance
                confidence = self._calculate_prediction_confidence(model, X, y)
                
                predictions[horizon] = {
                    'predicted_price': prediction,
                    'confidence': confidence,
                    'model_used': type(model).__name__
                }
                
            except Exception as e:
                predictions[horizon] = {
                    'predicted_price': np.nan,
                    'confidence': 0.0,
                    'error': str(e)
                }
        
        return predictions
    
    def _select_model_for_regime(self, regime: str, horizon: int):
        """Select optimal model based on market regime and prediction horizon"""
        
        # Model selection rules based on regime
        if regime == 'high_volatility':
            # Use more robust models for volatile periods
            preferred_models = ['catboost', 'xgboost', 'lightgbm'] 
        elif regime == 'trending':
            # Use models good at capturing momentum  
            preferred_models = ['lightgbm', 'xgboost', 'catboost']
        else:
            # Default order for normal conditions
            preferred_models = ['xgboost', 'lightgbm', 'catboost']
        
        # Select first available model
        for model_name in preferred_models:
            if self.models[model_name] is not None:
                # Create fresh instance for this prediction
                if model_name == 'xgboost':
                    return xgb.XGBRegressor(**XGBOOST_PARAMS)
                elif model_name == 'lightgbm' and self.models['lightgbm']:
                    import lightgbm as lgb
                    return lgb.LGBMRegressor(
                        n_estimators=100, max_depth=4, learning_rate=0.1, random_state=42
                    )
                elif model_name == 'catboost' and self.models['catboost']:
                    import catboost as cb
                    return cb.CatBoostRegressor(
                        iterations=100, depth=4, learning_rate=0.1, random_state=42, verbose=False
                    )
        
        # Fallback to XGBoost
        return xgb.XGBRegressor(**XGBOOST_PARAMS)
    
    def _calculate_prediction_confidence(self, model, X: pd.DataFrame, y: pd.Series) -> float:
        """Calculate prediction confidence based on model performance"""
        
        try:
            # Simple cross-validation score
            from sklearn.model_selection import cross_val_score
            scores = cross_val_score(model, X, y, cv=3, scoring='r2')
            confidence = max(0.0, np.mean(scores))  # Ensure non-negative
            return min(confidence, 1.0)  # Cap at 1.0
        except Exception:
            return 0.5  # Default moderate confidence
    
    def _create_enhanced_recommendation(
        self,
        ticker: str,
        df: pd.DataFrame, 
        predictions: Dict[int, Dict],
        investment_amount: float,
        market_regime: str
    ) -> Dict:
        """Create comprehensive recommendation with multi-factor analysis"""
        
        current_price = df['Close'].iloc[-1]
        primary_horizon = ENHANCED_MODEL_CONFIG['primary_horizon']
        
        # Get primary prediction
        primary_pred = predictions.get(primary_horizon, {})
        predicted_price = primary_pred.get('predicted_price', current_price)
        confidence = primary_pred.get('confidence', 0.5)
        
        # Calculate return and decision
        expected_return = (predicted_price / current_price - 1) * 100 if current_price > 0 else 0
        
        # Enhanced decision logic considering multiple factors
        decision = self._make_enhanced_decision(
            expected_return, confidence, market_regime, df.iloc[-1]
        )
        
        # Multi-horizon analysis summary
        horizon_analysis = self._create_horizon_analysis(predictions, current_price)
        
        # Factor contribution analysis
        factor_analysis = self._analyze_factor_contributions(df.iloc[-1])
        
        return {
            'ticker': ticker,
            'current_price': f"${current_price:.2f}",
            'predicted_price': f"${predicted_price:.2f}",
            'expected_return': f"{expected_return:.2f}%",
            'confidence': f"{confidence:.1%}",
            'decision': decision,
            'market_regime': market_regime.replace('_', ' ').title(),
            'primary_horizon_days': primary_horizon,
            'horizon_analysis': horizon_analysis,
            'factor_analysis': factor_analysis,
            'model_type': 'Enhanced Multi-Factor AI',
            'recommendation_quality': self._assess_recommendation_quality(confidence, expected_return),
            'risk_assessment': self._assess_risk_level(df, market_regime),
            'investment_amount': investment_amount,
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
    
    def _make_enhanced_decision(
        self, 
        expected_return: float, 
        confidence: float, 
        market_regime: str,
        latest_data: pd.Series
    ) -> str:
        """Enhanced decision making considering multiple factors"""
        
        # Base decision on expected return and confidence
        if expected_return > 5 and confidence > 0.7:
            base_decision = "Strong Buy"
        elif expected_return > 2 and confidence > 0.6:
            base_decision = "Buy"
        elif expected_return < -5 and confidence > 0.7:
            base_decision = "Strong Sell"
        elif expected_return < -2 and confidence > 0.6:
            base_decision = "Sell"
        else:
            base_decision = "Hold"
        
        # Adjust for market regime
        if market_regime == 'high_volatility':
            # Be more conservative in volatile markets
            if base_decision in ["Strong Buy", "Strong Sell"]:
                base_decision = base_decision.replace("Strong ", "")
        
        # Adjust for sentiment
        sentiment_score = latest_data.get('News_Sentiment_Score', 0.0)
        if abs(sentiment_score) > 0.5:  # Strong sentiment
            if sentiment_score > 0 and base_decision == "Sell":
                base_decision = "Hold"  # Positive sentiment prevents sell
            elif sentiment_score < 0 and base_decision == "Buy":
                base_decision = "Hold"  # Negative sentiment prevents buy
        
        return base_decision
    
    def _create_horizon_analysis(self, predictions: Dict, current_price: float) -> Dict:
        """Create multi-horizon prediction summary"""
        
        horizon_summary = {}
        
        for horizon, pred_data in predictions.items():
            if 'predicted_price' in pred_data and not np.isnan(pred_data['predicted_price']):
                predicted_price = pred_data['predicted_price']
                return_pct = (predicted_price / current_price - 1) * 100
                
                horizon_summary[f"{horizon}d"] = {
                    'return': f"{return_pct:.1f}%",
                    'confidence': f"{pred_data.get('confidence', 0):.1%}",
                    'direction': "📈" if return_pct > 0 else "📉" if return_pct < 0 else "➡️"
                }
        
        return horizon_summary
    
    def _analyze_factor_contributions(self, latest_data: pd.Series) -> Dict:
        """Analyze contribution of different factors to the decision"""
        
        factors = {
            'Technical': {
                'RSI': latest_data.get('RSI', 50),
                'MACD_Signal': 'Bullish' if latest_data.get('MACD', 0) > latest_data.get('MACD_Signal', 0) else 'Bearish',
                'Trend': 'Up' if latest_data.get('50_MA', 0) > latest_data.get('200_MA', 0) else 'Down'
            },
            'Fundamental': {
                'PE_Ratio': latest_data.get('PE_Ratio', 'N/A'),
                'Valuation': 'Fair' if 15 <= latest_data.get('PE_Ratio', 20) <= 25 else 'Check',
                'Dividend_Yield': f"{latest_data.get('Dividend_Yield', 0)*100:.2f}%" if latest_data.get('Dividend_Yield', 0) < 1.0 else f"{latest_data.get('Dividend_Yield', 0):.2f}%"
            },
            'Sentiment': {
                'News_Score': latest_data.get('News_Sentiment_Score', 0),
                'News_Volume': latest_data.get('News_Volume', 0),
                'Overall': 'Positive' if latest_data.get('News_Sentiment_Score', 0) > 0.1 else 'Negative' if latest_data.get('News_Sentiment_Score', 0) < -0.1 else 'Neutral'
            },
            'Market': {
                'VIX_Level': latest_data.get('VIX_Level', 20),
                'Market_Trend': 'Bullish' if latest_data.get('Market_Trend', 0) > 0 else 'Bearish' if latest_data.get('Market_Trend', 0) < 0 else 'Neutral',
                'Volume': 'High' if latest_data.get('Relative_Volume', 1) > 1.2 else 'Normal'
            }
        }
        
        return factors
    
    def _assess_recommendation_quality(self, confidence: float, expected_return: float) -> str:
        """Assess overall quality of the recommendation"""
        
        if confidence > 0.8 and abs(expected_return) > 3:
            return "High Quality"
        elif confidence > 0.6 and abs(expected_return) > 2:
            return "Good Quality" 
        elif confidence > 0.4:
            return "Moderate Quality"
        else:
            return "Low Quality - Use Caution"
    
    def _assess_risk_level(self, df: pd.DataFrame, market_regime: str) -> str:
        """Assess risk level based on volatility and market conditions"""
        
        try:
            # Calculate recent volatility
            returns = df['Close'].pct_change()
            volatility = returns.tail(20).std() * np.sqrt(252)  # Annualized
            
            if market_regime == 'high_volatility' or volatility > 0.4:
                return "High Risk"
            elif volatility > 0.25:
                return "Medium Risk"
            else:
                return "Low Risk"
        except Exception:
            return "Medium Risk"
    
    def _period_to_days(self, period: str) -> int:
        """Convert period string to number of days"""
        period_map = {
            '6mo': 180, '1y': 365, '2y': 730, '3y': 1095, '5y': 1825
        }
        return period_map.get(period, 730)
    
    def _select_enhanced_model_for_regime(self, market_regime: str, horizon: int):
        """Select optimal model based on market regime and prediction horizon using enhanced configuration"""
        
        config = ENHANCED_MODEL_CONFIG['ensemble_config']
        
        # Map market regime to model conditions
        regime_conditions = {
            'trending_up': ['trending_market', 'normal_volatility'],
            'trending_down': ['trending_market', 'high_volume'],
            'sideways': ['sideways_market', 'low_volatility'],
            'volatile': ['volatile_market', 'high_volume'],
            'low_volatility': ['sideways_market', 'low_volatility']
        }
        
        current_conditions = regime_conditions.get(market_regime, ['normal_volatility'])
        
        # Select model based on conditions and weights
        best_model = None
        best_score = 0
        
        for model_name, model_config in config['models'].items():
            # Calculate compatibility score
            condition_matches = len(set(current_conditions) & set(model_config['conditions']))
            score = model_config['weight'] * (1 + condition_matches * 0.3)
            
            # Adjust score based on horizon (some models better for different timeframes)
            if model_name == 'xgboost' and horizon <= 5:
                score *= 1.2  # XGBoost better for short-term
            elif model_name == 'lightgbm' and 5 < horizon <= 15:
                score *= 1.1  # LightGBM good for medium-term
            elif model_name == 'catboost' and horizon > 15:
                score *= 1.2  # CatBoost better for long-term
            
            if score > best_score:
                best_score = score
                best_model = model_name
        
        # Return the selected model
        if best_model == 'xgboost':
            return self.models['xgboost']
        elif best_model == 'lightgbm' and self.models['lightgbm']:
            return self.models['lightgbm']
        elif best_model == 'catboost' and self.models['catboost']:
            return self.models['catboost']
        else:
            # Fallback to XGBoost
            return self.models['xgboost']
    
    def _create_error_recommendation(self, ticker: str, error_message: str) -> Dict:
        """Create error recommendation when analysis fails"""
        return {
            'ticker': ticker,
            'decision': 'Analysis Failed',
            'error': error_message,
            'current_price': 'N/A',
            'predicted_price': 'N/A', 
            'expected_return': 'N/A',
            'confidence': 'N/A',
            'model_type': 'Enhanced Multi-Factor AI',
            'reason': f"Enhanced AI Error: {error_message}",
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }

class SectorAnalyzer:
    """Analyze sectors and generate sector-based recommendations"""
    
    def __init__(self):
        self.stock_recommender = StockRecommender()
        self.market_fetcher = MarketDataFetcher()
    
    def analyze_sector(self, sector: str, max_stocks: int = 5) -> List[Dict]:
        """Analyze stocks within a specific sector"""
        
        # Get S&P 500 data
        sp500_df = self.market_fetcher.get_sp500_tickers()
        
        if sp500_df.empty:
            return []
        
        # Filter by sector
        sector_stocks = sp500_df[sp500_df['GICS Sector'] == sector]
        
        if sector_stocks.empty:
            return []
        
        # Get top stocks from the sector
        tickers = sector_stocks['Symbol'].tolist()[:max_stocks]
        
        # Generate recommendations
        return self.stock_recommender.generate_recommendations(tickers)
    
    def get_sector_performance_summary(self) -> Dict[str, Dict]:
        """Get performance summary for all sectors"""
        
        sp500_df = self.market_fetcher.get_sp500_tickers()
        
        if sp500_df.empty:
            return {}
        
        sector_summary = {}
        
        for sector in sp500_df['GICS Sector'].unique():
            try:
                sector_stocks = sp500_df[sp500_df['GICS Sector'] == sector]
                tickers = sector_stocks['Symbol'].tolist()[:3]  # Limit for performance
                
                recommendations = self.stock_recommender.generate_recommendations(tickers)
                
                # Calculate sector metrics
                buy_count = sum(1 for r in recommendations if r['decision'] == 'Buy')
                sell_count = sum(1 for r in recommendations if r['decision'] == 'Sell')
                hold_count = sum(1 for r in recommendations if r['decision'] == 'Hold')
                
                sector_summary[sector] = {
                    'total_analyzed': len(recommendations),
                    'buy_signals': buy_count,
                    'sell_signals': sell_count, 
                    'hold_signals': hold_count,
                    'buy_percentage': (buy_count / len(recommendations)) * 100 if recommendations else 0
                }
                
            except Exception as e:
                st.warning(f"Failed to analyze sector {sector}: {e}")
                continue
        
        return sector_summary

class CryptoRecommender:
    """Generate cryptocurrency recommendations"""
    
    def __init__(self):
        self.trainer = ModelTrainer()
        self.market_fetcher = MarketDataFetcher()
    
    def generate_crypto_recommendations(self, crypto_symbols: List[str]) -> List[Dict]:
        """Generate recommendations for crypto symbols"""
        recommendations = []
        
        for symbol in crypto_symbols:
            try:
                rec = self._analyze_crypto_symbol(symbol)
                recommendations.append(rec)
            except Exception as e:
                recommendations.append({
                    "symbol": symbol,
                    "decision": "Error",
                    "predicted": "-",
                    "current": "-",
                    "reason": f"Analysis failed: {str(e)}"
                })
        
        return recommendations
    
    def _analyze_crypto_symbol(self, symbol: str) -> Dict:
        """Analyze a single crypto symbol"""
        
        # For crypto, we'll use a simplified approach
        # In a production system, you'd want to integrate with crypto data sources
        
        try:
            # Try to get data (assuming symbol format like 'BTC-USD')
            df = yf.download(symbol, period="1y", interval="1d", auto_adjust=True)
            
            # Handle MultiIndex columns from yfinance
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)
            
            if df is None or df.empty or len(df) < 100:
                return {
                    "symbol": symbol,
                    "decision": "Insufficient Data",
                    "predicted": "-",
                    "current": "-",
                    "reason": "Not enough historical data for crypto analysis"
                }
            
            # Simple analysis based on recent price movement and volume
            recent_return = (df['Close'].iloc[-1] / df['Close'].iloc[-7] - 1) * 100  # 7-day return
            volume_trend = df['Volume'].iloc[-7:].mean() / df['Volume'].iloc[-30:-7].mean()  # Volume trend
            
            current_price = df['Close'].iloc[-1]
            
            # Simple decision logic
            if recent_return > 10 and volume_trend > 1.2:
                decision = "Buy"
                reason = f"Strong uptrend ({recent_return:.1f}%) with increasing volume"
            elif recent_return < -10 and volume_trend > 1.2:
                decision = "Sell"
                reason = f"Strong downtrend ({recent_return:.1f}%) with high volume"
            else:
                decision = "Hold"
                reason = f"Neutral trend ({recent_return:.1f}%)"
            
            return {
                "symbol": symbol,
                "decision": decision,
                "predicted": "-",  # Crypto predictions are more speculative
                "current": f"${current_price:.2f}",
                "reason": reason
            }
            
        except Exception as e:
            return {
                "symbol": symbol,
                "decision": "Error", 
                "predicted": "-",
                "current": "-",
                "reason": f"Analysis error: {str(e)}"
            }

# Utility functions for backward compatibility
def generate_stock_recommendations(tickers: List[str], show_metrics: bool = False) -> List[Dict]:
    """Generate stock recommendations - backward compatible"""
    recommender = StockRecommender()
    return recommender.generate_recommendations(tickers, show_metrics)

def generate_entry_exit_recommendations(tickers: List[str], investment_amount: float = 5000, analysis_config: Dict = None) -> List[Dict]:
    """Generate entry/exit recommendations - backward compatible with new configurable parameters"""
    recommender = EntryExitRecommender()
    return recommender.generate_entry_exit_recommendations(tickers, investment_amount, analysis_config)

def analyze_sector_performance(sector: str) -> List[Dict]:
    """Analyze sector performance - backward compatible"""
    analyzer = SectorAnalyzer()
    return analyzer.analyze_sector(sector)

def get_market_overview() -> Dict:
    """Get overall market analysis summary"""
    analyzer = SectorAnalyzer()
    sector_summary = analyzer.get_sector_performance_summary()
    
    if not sector_summary:
        return {}
    
    # Calculate overall market metrics
    total_buy = sum(s['buy_signals'] for s in sector_summary.values())
    total_sell = sum(s['sell_signals'] for s in sector_summary.values())
    total_hold = sum(s['hold_signals'] for s in sector_summary.values())
    total_analyzed = total_buy + total_sell + total_hold
    
    return {
        'sectors_analyzed': len(sector_summary),
        'total_stocks_analyzed': total_analyzed,
        'overall_buy_signals': total_buy,
        'overall_sell_signals': total_sell,
        'overall_hold_signals': total_hold,
        'market_sentiment': 'Bullish' if total_buy > total_sell else 'Bearish' if total_sell > total_buy else 'Neutral',
        'sector_details': sector_summary
    }
