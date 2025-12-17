"""
Prefect Workflow for Automated Signal Generation
Schedules and orchestrates signal generation pipeline
"""
from prefect import flow, task
from prefect.tasks import task_input_hash
from datetime import timedelta
import pandas as pd
import sys
from pathlib import Path
from typing import List, Dict

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

from app.core.data_ops import DataOpsLayer
from app.core.environment import EnvironmentLayer
from app.core.agents import AnalystAgent
from app.utils.config import config
from app.utils.logger import get_logger
from app.utils.metrics import metrics_calculator

logger = get_logger(__name__)

# ================================
# Tasks
# ================================

@task(
    name="fetch_market_data",
    cache_key_fn=task_input_hash,
    cache_expiration=timedelta(hours=1),
    retries=3,
    retry_delay_seconds=60
)
def fetch_market_data(symbol: str, market_type: str, period: str = "6mo") -> pd.DataFrame:
    """Fetch market data for a symbol"""
    logger.info(f"Fetching data for {symbol}")
    
    data_ops = DataOpsLayer()
    df = data_ops.fetch_data(symbol, market_type, period, "1d")
    
    if df is None or df.empty:
        raise ValueError(f"No data available for {symbol}")
    
    logger.info(f"Fetched {len(df)} data points for {symbol}")
    return df

@task(name="calculate_indicators", retries=2)
def calculate_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """Calculate technical indicators"""
    logger.info("Calculating technical indicators")
    
    env_layer = EnvironmentLayer()
    df_with_indicators = env_layer.calculate_technical_indicators(df)
    
    logger.info("Technical indicators calculated")
    return df_with_indicators

@task(name="detect_patterns", retries=2)
def detect_patterns(df: pd.DataFrame) -> Dict:
    """Detect candlestick patterns"""
    logger.info("Detecting candlestick patterns")
    
    env_layer = EnvironmentLayer()
    patterns = env_layer.detect_candlestick_patterns(df)
    
    total_patterns = sum(len(v) for v in patterns.values())
    logger.info(f"Detected {total_patterns} candlestick patterns")
    
    return patterns

@task(name="generate_signals", retries=2)
def generate_signals(df: pd.DataFrame, patterns: Dict) -> pd.DataFrame:
    """Generate trading signals"""
    logger.info("Generating trading signals")
    
    analyst = AnalystAgent()
    signals_df = analyst.generate_signals(df, patterns)
    
    if not signals_df.empty:
        logger.info(f"Generated {len(signals_df)} signals")
    else:
        logger.warning("No signals generated")
    
    return signals_df

@task(name="calculate_metrics", retries=2)
def calculate_performance_metrics(signals_df: pd.DataFrame, prices_df: pd.DataFrame) -> Dict:
    """Calculate performance metrics"""
    logger.info("Calculating performance metrics")
    
    if signals_df.empty:
        logger.warning("No signals to calculate metrics for")
        return {}
    
    metrics = metrics_calculator.calculate_all_metrics(signals_df, prices_df)
    
    logger.info(f"Metrics calculated - Precision: {metrics.precision:.2%}, Sharpe: {metrics.sharpe_ratio:.2f}")
    
    return {
        'precision': metrics.precision,
        'sharpe_ratio': metrics.sharpe_ratio,
        'total_return': metrics.total_return,
        'win_rate': metrics.win_rate,
        'total_trades': metrics.total_trades
    }

@task(name="log_to_mlflow")
def log_to_mlflow(symbol: str, metrics: Dict, signals_df: pd.DataFrame):
    """Log metrics and signals to MLflow"""
    try:
        import mlflow
        
        mlflow.set_tracking_uri(config.MLFLOW_TRACKING_URI)
        mlflow.set_experiment(config.MLFLOW_EXPERIMENT_NAME)
        
        with mlflow.start_run(run_name=f"{symbol}_signal_generation"):
            # Log parameters
            mlflow.log_param("symbol", symbol)
            mlflow.log_param("num_signals", len(signals_df))
            
            # Log metrics
            mlflow.log_metrics(metrics)
            
            # Log signal data as artifact
            if not signals_df.empty:
                signals_csv = signals_df.to_csv(index=False)
                mlflow.log_text(signals_csv, f"{symbol}_signals.csv")
        
        logger.info(f"Logged metrics to MLflow for {symbol}")
        
    except Exception as e:
        logger.error(f"Failed to log to MLflow: {e}")

# ================================
# Flows
# ================================

@flow(
    name="signal_generation_pipeline",
    description="End-to-end pipeline for generating trading signals",
    retries=1,
    retry_delay_seconds=300
)
def signal_generation_pipeline(
    symbol: str,
    market_type: str,
    period: str = "6mo"
) -> Dict:
    """
    Main signal generation pipeline
    
    Args:
        symbol: Stock/crypto symbol
        market_type: Market type (US Stocks, Indian Stocks, Cryptocurrency)
        period: Historical period
    
    Returns:
        Dictionary with results
    """
    logger.info(f"Starting signal generation pipeline for {symbol}")
    
    try:
        # Fetch data
        df = fetch_market_data(symbol, market_type, period)
        
        # Calculate indicators
        df_with_indicators = calculate_indicators(df)
        
        # Detect patterns
        patterns = detect_patterns(df_with_indicators)
        
        # Generate signals
        signals_df = generate_signals(df_with_indicators, patterns)
        
        # Calculate metrics
        metrics = calculate_performance_metrics(signals_df, df_with_indicators)
        
        # Log to MLflow
        if config.MLFLOW_TRACKING_URI:
            log_to_mlflow(symbol, metrics, signals_df)
        
        logger.info(f"Pipeline completed successfully for {symbol}")
        
        return {
            'symbol': symbol,
            'success': True,
            'num_signals': len(signals_df),
            'metrics': metrics
        }
        
    except Exception as e:
        logger.error(f"Pipeline failed for {symbol}: {e}")
        return {
            'symbol': symbol,
            'success': False,
            'error': str(e)
        }

@flow(
    name="batch_signal_generation",
    description="Generate signals for multiple symbols"
)
def batch_signal_generation(
    symbols: List[str],
    market_types: List[str],
    period: str = "6mo"
):
    """
    Batch signal generation for multiple symbols
    
    Args:
        symbols: List of symbols
        market_types: List of market types (same length as symbols)
        period: Historical period
    """
    logger.info(f"Starting batch signal generation for {len(symbols)} symbols")
    
    results = []
    
    for symbol, market_type in zip(symbols, market_types):
        result = signal_generation_pipeline(symbol, market_type, period)
        results.append(result)
    
    # Summary
    successful = sum(1 for r in results if r['success'])
    logger.info(f"Batch generation completed: {successful}/{len(symbols)} successful")
    
    return results

# ================================
# Scheduled Flows (Examples)
# ================================

@flow(name="daily_us_stocks_analysis")
def daily_us_stocks_analysis():
    """Daily analysis of popular US stocks"""
    symbols = ['AAPL', 'TSLA', 'MSFT', 'GOOGL', 'AMZN']
    market_types = ['US Stocks'] * len(symbols)
    
    return batch_signal_generation(symbols, market_types, period="3mo")

@flow(name="daily_crypto_analysis")
def daily_crypto_analysis():
    """Daily analysis of popular cryptocurrencies"""
    symbols = ['BTC', 'ETH', 'ADA', 'XRP', 'SOL']
    market_types = ['Cryptocurrency'] * len(symbols)
    
    return batch_signal_generation(symbols, market_types, period="1mo")

@flow(name="daily_indian_stocks_analysis")
def daily_indian_stocks_analysis():
    """Daily analysis of popular Indian stocks"""
    symbols = ['RELIANCE', 'TCS', 'INFY', 'HDFCBANK']
    market_types = ['Indian Stocks'] * len(symbols)
    
    return batch_signal_generation(symbols, market_types, period="3mo")

# ================================
# Deployment Configuration
# ================================

if __name__ == "__main__":
    # Example: Run single symbol
    result = signal_generation_pipeline("AAPL", "US Stocks", "6mo")
    print(result)
    
    # Example: Run batch
    # batch_result = daily_us_stocks_analysis()
    # print(batch_result)