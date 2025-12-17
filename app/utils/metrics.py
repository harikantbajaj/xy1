"""
KPI Metrics Calculation
Tracks and calculates performance metrics for the trading system
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass

@dataclass
class PerformanceMetrics:
    """Container for performance metrics"""
    precision: float
    recall: float
    f1_score: float
    accuracy: float
    sharpe_ratio: float
    total_return: float
    win_rate: float
    avg_gain: float
    avg_loss: float
    max_drawdown: float
    total_trades: int
    winning_trades: int
    losing_trades: int

class MetricsCalculator:
    """Calculate various KPI metrics for trading signals"""
    
    def __init__(self):
        self.signal_history: List[Dict] = []
        self.trade_history: List[Dict] = []
    
    def calculate_precision_at_signal(
        self, 
        signals_df: pd.DataFrame, 
        actual_prices_df: pd.DataFrame,
        forward_window: int = 5
    ) -> float:
        """
        Calculate Precision@Signal
        Measures how many BUY signals resulted in price increase
        
        Args:
            signals_df: DataFrame with signals
            actual_prices_df: DataFrame with actual price data
            forward_window: Days to look forward for validation
        
        Returns:
            Precision score (target: >= 0.55)
        """
        if signals_df.empty:
            return 0.0
        
        correct_predictions = 0
        total_signals = 0
        
        for _, signal in signals_df.iterrows():
            signal_date = signal['Date']
            signal_type = signal['Signal']
            signal_price = signal['Close']
            
            # Find price after forward_window days
            future_date = signal_date + timedelta(days=forward_window)
            future_prices = actual_prices_df[
                (actual_prices_df.index > signal_date) & 
                (actual_prices_df.index <= future_date)
            ]
            
            if not future_prices.empty:
                future_price = future_prices['Close'].iloc[-1]
                
                # Check if prediction was correct
                if signal_type == 'BUY' and future_price > signal_price:
                    correct_predictions += 1
                elif signal_type == 'SELL' and future_price < signal_price:
                    correct_predictions += 1
                
                total_signals += 1
        
        precision = correct_predictions / total_signals if total_signals > 0 else 0.0
        return round(precision, 4)
    
    def calculate_sharpe_ratio(
        self, 
        returns: pd.Series,
        risk_free_rate: float = 0.02
    ) -> float:
        """
        Calculate Sharpe Ratio
        Measures risk-adjusted returns
        
        Args:
            returns: Series of returns
            risk_free_rate: Annual risk-free rate
        
        Returns:
            Sharpe ratio (target: >= 1.0)
        """
        if len(returns) < 2:
            return 0.0
        
        # Convert annual risk-free rate to daily
        daily_rf_rate = (1 + risk_free_rate) ** (1/252) - 1
        
        # Calculate excess returns
        excess_returns = returns - daily_rf_rate
        
        # Calculate Sharpe ratio
        if excess_returns.std() == 0:
            return 0.0
        
        sharpe = (excess_returns.mean() / excess_returns.std()) * np.sqrt(252)
        return round(sharpe, 4)
    
    def calculate_returns(
        self, 
        signals_df: pd.DataFrame,
        prices_df: pd.DataFrame,
        initial_capital: float = 10000
    ) -> Tuple[pd.Series, float]:
        """
        Calculate returns based on signals
        
        Args:
            signals_df: DataFrame with trading signals
            prices_df: DataFrame with price data
            initial_capital: Starting capital
        
        Returns:
            Tuple of (returns series, total return percentage)
        """
        capital = initial_capital
        position = 0
        returns = []
        dates = []
        
        for _, signal in signals_df.iterrows():
            signal_date = signal['Date']
            signal_type = signal['Signal']
            price = signal['Close']
            
            if signal_type == 'BUY' and position == 0:
                # Enter position
                shares = capital / price
                position = shares
                entry_price = price
                
            elif signal_type == 'SELL' and position > 0:
                # Exit position
                exit_value = position * price
                returns.append((exit_value - capital) / capital)
                dates.append(signal_date)
                capital = exit_value
                position = 0
        
        # Close any open position
        if position > 0 and not prices_df.empty:
            last_price = prices_df['Close'].iloc[-1]
            exit_value = position * last_price
            returns.append((exit_value - capital) / capital)
            dates.append(prices_df.index[-1])
            capital = exit_value
        
        total_return = ((capital - initial_capital) / initial_capital) * 100
        
        if returns:
            returns_series = pd.Series(returns, index=dates)
        else:
            returns_series = pd.Series([0])
        
        return returns_series, round(total_return, 2)
    
    def calculate_max_drawdown(self, prices: pd.Series) -> float:
        """
        Calculate maximum drawdown
        
        Args:
            prices: Series of prices or portfolio values
        
        Returns:
            Maximum drawdown percentage
        """
        cumulative = (1 + prices.pct_change()).cumprod()
        running_max = cumulative.expanding().max()
        drawdown = (cumulative - running_max) / running_max
        max_dd = drawdown.min()
        return round(abs(max_dd) * 100, 2)
    
    def calculate_win_rate(self, signals_df: pd.DataFrame, prices_df: pd.DataFrame) -> Dict:
        """
        Calculate win rate and related statistics
        
        Args:
            signals_df: DataFrame with signals
            prices_df: DataFrame with prices
        
        Returns:
            Dictionary with win rate statistics
        """
        wins = 0
        losses = 0
        gains = []
        losses_list = []
        
        buy_price = None
        
        for _, signal in signals_df.iterrows():
            if signal['Signal'] == 'BUY':
                buy_price = signal['Close']
            elif signal['Signal'] == 'SELL' and buy_price:
                sell_price = signal['Close']
                profit_pct = ((sell_price - buy_price) / buy_price) * 100
                
                if profit_pct > 0:
                    wins += 1
                    gains.append(profit_pct)
                else:
                    losses += 1
                    losses_list.append(abs(profit_pct))
                
                buy_price = None
        
        total_trades = wins + losses
        win_rate = (wins / total_trades * 100) if total_trades > 0 else 0
        
        return {
            'win_rate': round(win_rate, 2),
            'total_trades': total_trades,
            'winning_trades': wins,
            'losing_trades': losses,
            'avg_gain': round(np.mean(gains), 2) if gains else 0,
            'avg_loss': round(np.mean(losses_list), 2) if losses_list else 0
        }
    
    def calculate_all_metrics(
        self,
        signals_df: pd.DataFrame,
        prices_df: pd.DataFrame,
        initial_capital: float = 10000
    ) -> PerformanceMetrics:
        """
        Calculate all performance metrics
        
        Args:
            signals_df: DataFrame with signals
            prices_df: DataFrame with prices
            initial_capital: Starting capital
        
        Returns:
            PerformanceMetrics object with all metrics
        """
        # Precision
        precision = self.calculate_precision_at_signal(signals_df, prices_df)
        
        # Returns and Sharpe
        returns, total_return = self.calculate_returns(signals_df, prices_df, initial_capital)
        sharpe = self.calculate_sharpe_ratio(returns)
        
        # Max Drawdown
        max_dd = self.calculate_max_drawdown(prices_df['Close'])
        
        # Win Rate Stats
        win_stats = self.calculate_win_rate(signals_df, prices_df)
        
        # Calculate recall, f1, accuracy (simplified)
        total_signals = len(signals_df)
        buy_signals = len(signals_df[signals_df['Signal'] == 'BUY'])
        sell_signals = len(signals_df[signals_df['Signal'] == 'SELL'])
        
        recall = precision  # Simplified for MVP
        f1_score = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0
        accuracy = precision  # Simplified for MVP
        
        return PerformanceMetrics(
            precision=precision,
            recall=recall,
            f1_score=round(f1_score, 4),
            accuracy=accuracy,
            sharpe_ratio=sharpe,
            total_return=total_return,
            win_rate=win_stats['win_rate'],
            avg_gain=win_stats['avg_gain'],
            avg_loss=win_stats['avg_loss'],
            max_drawdown=max_dd,
            total_trades=win_stats['total_trades'],
            winning_trades=win_stats['winning_trades'],
            losing_trades=win_stats['losing_trades']
        )
    
    def check_kpi_targets(self, metrics: PerformanceMetrics) -> Dict[str, bool]:
        """
        Check if metrics meet target KPIs from specification
        
        Args:
            metrics: PerformanceMetrics object
        
        Returns:
            Dictionary showing which KPIs are met
        """
        return {
            'precision_target_met': metrics.precision >= 0.55,  # Target: >= 0.55
            'sharpe_target_met': metrics.sharpe_ratio >= 1.0,   # Target: >= 1.0
            'total_return_positive': metrics.total_return > 0,
            'win_rate_above_50': metrics.win_rate >= 50.0
        }
    
    def get_metrics_summary(self, metrics: PerformanceMetrics) -> str:
        """
        Generate a formatted summary of metrics
        
        Args:
            metrics: PerformanceMetrics object
        
        Returns:
            Formatted string summary
        """
        kpi_status = self.check_kpi_targets(metrics)
        
        summary = f"""
📊 Performance Metrics Summary
{'='*50}

🎯 Signal Quality:
   Precision@Signal: {metrics.precision:.2%} {'✅' if kpi_status['precision_target_met'] else '❌'} (Target: ≥55%)
   Accuracy: {metrics.accuracy:.2%}
   Recall: {metrics.recall:.2%}
   F1 Score: {metrics.f1_score:.4f}

💰 Returns:
   Total Return: {metrics.total_return:+.2f}% {'✅' if kpi_status['total_return_positive'] else '❌'}
   Sharpe Ratio: {metrics.sharpe_ratio:.4f} {'✅' if kpi_status['sharpe_target_met'] else '❌'} (Target: ≥1.0)
   Max Drawdown: {metrics.max_drawdown:.2f}%

📈 Trading Statistics:
   Total Trades: {metrics.total_trades}
   Win Rate: {metrics.win_rate:.2f}% {'✅' if kpi_status['win_rate_above_50'] else '❌'}
   Winning Trades: {metrics.winning_trades}
   Losing Trades: {metrics.losing_trades}
   Avg Gain: {metrics.avg_gain:+.2f}%
   Avg Loss: {metrics.avg_loss:.2f}%
{'='*50}
"""
        return summary

# Create singleton instance
metrics_calculator = MetricsCalculator()