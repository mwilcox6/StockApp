"""
Trade Tracking System for Day Trading
Current: CSV-based storage
Future: Easy migration to SQLite (structure is database-ready)
"""

import pandas as pd
import json
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, List
import streamlit as st

# Data directory
DATA_DIR = Path(__file__).parent.parent / "data" / "day_trade_data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

# File paths
TRADES_FILE = DATA_DIR / "trades.csv"
ACTIVE_TRADES_FILE = DATA_DIR / "active_trades.csv"
CONFIG_FILE = DATA_DIR / "config.json"

# ============================================================================
# CONFIG MANAGEMENT
# ============================================================================

def load_config() -> Dict:
    """Load user configuration"""
    default_config = {
        'account_size': 10000.0,
        'risk_per_trade_percent': 1.0,
        'max_position_size_percent': 10.0,
        'starting_equity': 10000.0,
        'equity_tracking': True
    }
    
    if CONFIG_FILE.exists():
        try:
            with open(CONFIG_FILE, 'r') as f:
                config = json.load(f)
            # Merge with defaults (in case new keys added)
            return {**default_config, **config}
        except:
            return default_config
    else:
        save_config(default_config)
        return default_config

def save_config(config: Dict):
    """Save user configuration"""
    with open(CONFIG_FILE, 'w') as f:
        json.dump(config, f, indent=2)

def update_account_size(new_size: float):
    """Update account size"""
    config = load_config()
    config['account_size'] = new_size
    save_config(config)

# ============================================================================
# TRADE LOGGING (Minimal approach)
# ============================================================================

def log_signal_action(
    ticker: str,
    action: str,  # 'took' or 'passed'
    signal_data: Dict,
    actual_entry: Optional[float] = None,
    actual_shares: Optional[int] = None,
    notes: Optional[str] = None
) -> str:
    """
    Log when user takes or passes a signal
    
    Args:
        ticker: Stock symbol
        action: 'took' or 'passed'
        signal_data: Original signal info (rec_entry, rec_stop, rec_target, etc.)
        actual_entry: User's actual entry price (optional)
        actual_shares: Number of shares (optional)
        notes: User notes (optional)
        
    Returns:
        trade_id: Unique ID for this trade
    """
    timestamp = datetime.now()
    trade_id = f"{ticker}_{timestamp.strftime('%Y%m%d_%H%M%S')}"
    
    if action == 'took':
        # Log to active trades
        trade_row = {
            'trade_id': trade_id,
            'timestamp': timestamp.strftime('%Y-%m-%d %H:%M:%S'),
            'ticker': ticker,
            'signal_type': signal_data.get('signal_type', 'bullish'),
            
            # Recommended levels
            'rec_entry': signal_data.get('entry_price', 0),
            'rec_stop': signal_data.get('stop_loss', 0),
            'rec_target': signal_data.get('take_profit', 0),
            'rec_risk_reward': signal_data.get('risk_reward_ratio', 0),
            'signal_strength': signal_data.get('strength', 'UNKNOWN'),
            'conditions_met': signal_data.get('conditions_met', 0),
            
            # Actual trade details
            'actual_entry': actual_entry or signal_data.get('entry_price', 0),
            'actual_shares': actual_shares or 0,
            'actual_exit': None,
            'exit_time': None,
            'outcome': None,
            'pnl_dollars': None,
            'pnl_percent': None,
            
            # Context
            'notes': notes or '',
            'status': 'open'
        }
        
        # Append to active trades
        _append_to_csv(ACTIVE_TRADES_FILE, trade_row)
        
    elif action == 'passed':
        # Log to completed trades as 'passed' (for analytics)
        trade_row = {
            'trade_id': trade_id,
            'timestamp': timestamp.strftime('%Y-%m-%d %H:%M:%S'),
            'ticker': ticker,
            'signal_type': signal_data.get('signal_type', 'bullish'),
            
            # Recommended levels
            'rec_entry': signal_data.get('entry_price', 0),
            'rec_stop': signal_data.get('stop_loss', 0),
            'rec_target': signal_data.get('take_profit', 0),
            'rec_risk_reward': signal_data.get('risk_reward_ratio', 0),
            'signal_strength': signal_data.get('strength', 'UNKNOWN'),
            'conditions_met': signal_data.get('conditions_met', 0),
            
            # Mark as passed
            'user_action': 'passed',
            'actual_entry': None,
            'actual_shares': None,
            'actual_exit': None,
            'exit_time': None,
            'outcome': 'passed',
            'pnl_dollars': 0,
            'pnl_percent': 0,
            
            # Context
            'notes': notes or '',
            'status': 'closed'
        }
        
        # Append to main trades
        _append_to_csv(TRADES_FILE, trade_row)
    
    return trade_id

def close_trade(
    trade_id: str,
    exit_price: float,
    outcome: str,  # 'target_hit', 'stop_hit', 'manual_exit'
    notes: Optional[str] = None
) -> Dict:
    """
    Close an active trade
    
    Args:
        trade_id: Unique trade ID
        exit_price: Actual exit price
        outcome: How the trade ended
        notes: Additional notes
        
    Returns:
        Trade summary dict
    """
    # Load active trades
    if not ACTIVE_TRADES_FILE.exists():
        return {}
    
    active_trades = pd.read_csv(ACTIVE_TRADES_FILE)
    
    # Find the trade
    trade_row = active_trades[active_trades['trade_id'] == trade_id]
    
    if trade_row.empty:
        return {}
    
    trade = trade_row.iloc[0].to_dict()
    
    # Calculate P&L
    entry = float(trade['actual_entry'])
    shares = int(trade['actual_shares']) if trade['actual_shares'] else 0
    
    if shares > 0:
        pnl_dollars = (exit_price - entry) * shares
        pnl_percent = ((exit_price - entry) / entry) * 100
    else:
        pnl_dollars = 0
        pnl_percent = 0
    
    # Update trade
    trade['actual_exit'] = exit_price
    trade['exit_time'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    trade['outcome'] = outcome
    trade['pnl_dollars'] = round(pnl_dollars, 2)
    trade['pnl_percent'] = round(pnl_percent, 2)
    trade['status'] = 'closed'
    trade['user_action'] = 'took'
    if notes:
        trade['notes'] = f"{trade['notes']} | EXIT: {notes}"
    
    # Remove from active trades
    active_trades = active_trades[active_trades['trade_id'] != trade_id]
    active_trades.to_csv(ACTIVE_TRADES_FILE, index=False)
    
    # Add to completed trades
    _append_to_csv(TRADES_FILE, trade)
    
    # Update account size if equity tracking enabled
    config = load_config()
    if config.get('equity_tracking', True):
        new_balance = config['account_size'] + pnl_dollars
        update_account_size(new_balance)
    
    return trade

def get_active_trades() -> pd.DataFrame:
    """Get all open trades"""
    if ACTIVE_TRADES_FILE.exists():
        try:
            return pd.read_csv(ACTIVE_TRADES_FILE)
        except:
            return pd.DataFrame()
    return pd.DataFrame()

def get_trade_history(limit: Optional[int] = None) -> pd.DataFrame:
    """Get completed trades"""
    if TRADES_FILE.exists():
        try:
            df = pd.read_csv(TRADES_FILE)
            if limit:
                return df.tail(limit)
            return df
        except:
            return pd.DataFrame()
    return pd.DataFrame()

def get_performance_stats(days: int = 30) -> Dict:
    """
    Calculate performance statistics
    
    Args:
        days: Number of days to analyze
        
    Returns:
        Dict with performance metrics
    """
    df = get_trade_history()
    
    if df.empty:
        return {
            'total_signals': 0,
            'signals_took': 0,
            'signals_passed': 0,
            'closed_trades': 0,
            'win_count': 0,
            'loss_count': 0,
            'win_rate': 0,
            'total_pnl': 0,
            'avg_pnl': 0,
            'best_trade': None,
            'worst_trade': None,
            'avg_rr_achieved': 0
        }
    
    # Filter by date
    df['timestamp'] = pd.to_datetime(df['timestamp'])
    cutoff = datetime.now() - pd.Timedelta(days=days)
    df = df[df['timestamp'] >= cutoff]
    
    # Calculate stats
    total_signals = len(df)
    signals_took = len(df[df['user_action'] == 'took'])
    signals_passed = len(df[df['user_action'] == 'passed'])
    
    # Only analyze closed trades that were taken
    closed = df[(df['status'] == 'closed') & (df['user_action'] == 'took')].copy()
    
    if closed.empty:
        return {
            'total_signals': total_signals,
            'signals_took': signals_took,
            'signals_passed': signals_passed,
            'closed_trades': 0,
            'win_count': 0,
            'loss_count': 0,
            'win_rate': 0,
            'total_pnl': 0,
            'avg_pnl': 0,
            'best_trade': None,
            'worst_trade': None,
            'avg_rr_achieved': 0
        }
    
    # Convert to numeric
    closed['pnl_dollars'] = pd.to_numeric(closed['pnl_dollars'], errors='coerce').fillna(0)
    closed['pnl_percent'] = pd.to_numeric(closed['pnl_percent'], errors='coerce').fillna(0)
    
    win_count = len(closed[closed['pnl_dollars'] > 0])
    loss_count = len(closed[closed['pnl_dollars'] <= 0])
    win_rate = (win_count / len(closed) * 100) if len(closed) > 0 else 0
    
    total_pnl = closed['pnl_dollars'].sum()
    avg_pnl = closed['pnl_dollars'].mean()
    
    best_trade = closed.loc[closed['pnl_dollars'].idxmax()] if not closed.empty else None
    worst_trade = closed.loc[closed['pnl_dollars'].idxmin()] if not closed.empty else None
    
    # Calculate average R:R achieved
    closed['actual_rr'] = abs(closed['pnl_percent']) / abs(
        ((pd.to_numeric(closed['actual_entry'], errors='coerce') - 
          pd.to_numeric(closed['rec_stop'], errors='coerce')) / 
         pd.to_numeric(closed['actual_entry'], errors='coerce') * 100)
    )
    avg_rr_achieved = closed['actual_rr'].mean() if not closed.empty else 0
    
    return {
        'total_signals': total_signals,
        'signals_took': signals_took,
        'signals_passed': signals_passed,
        'closed_trades': len(closed),
        'win_count': win_count,
        'loss_count': loss_count,
        'win_rate': round(win_rate, 1),
        'total_pnl': round(total_pnl, 2),
        'avg_pnl': round(avg_pnl, 2),
        'best_trade': best_trade.to_dict() if best_trade is not None else None,
        'worst_trade': worst_trade.to_dict() if worst_trade is not None else None,
        'avg_rr_achieved': round(avg_rr_achieved, 2) if not pd.isna(avg_rr_achieved) else 0
    }

# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def _append_to_csv(filepath: Path, row_dict: Dict):
    """Append a row to CSV file (create if doesn't exist)"""
    df_new = pd.DataFrame([row_dict])
    
    if filepath.exists():
        # Append to existing
        df_existing = pd.read_csv(filepath)
        df_combined = pd.concat([df_existing, df_new], ignore_index=True)
        df_combined.to_csv(filepath, index=False)
    else:
        # Create new file
        df_new.to_csv(filepath, index=False)

# ============================================================================
# SQLite MIGRATION HELPERS (Future use)
# ============================================================================

def migrate_to_sqlite():
    """
    Future function: Migrate CSV data to SQLite
    When ready to upgrade, this will convert all CSV files to database
    """
    # TODO: Implement when scaling up
    # This is where we'll add SQLite migration code
    pass

def export_to_csv(output_path: Optional[str] = None):
    """Export all data to CSV (for backup or analysis)"""
    if output_path is None:
        output_path = DATA_DIR / f"export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    
    df = get_trade_history()
    df.to_csv(output_path, index=False)
    return output_path

