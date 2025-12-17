"""
Configuration Management
Handles environment variables and API keys securely
"""
import os
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

class Config:
    """Application configuration"""
    
    # API Keys
    ALPHA_VANTAGE_KEY: str = os.getenv('ALPHA_VANTAGE_KEY', '')
    FMP_KEY: str = os.getenv('FMP_KEY', '')
    BINANCE_API_KEY: str = os.getenv('BINANCE_API_KEY', '')
    BINANCE_SECRET_KEY: str = os.getenv('BINANCE_SECRET_KEY', '')
    TWELVE_DATA_KEY: str = os.getenv('TWELVE_DATA_KEY', '')
    
    # Database Configuration
    DATABASE_URL: str = os.getenv(
        'DATABASE_URL', 
        'postgresql://user:password@localhost:5432/trading_signals'
    )
    
    # Application Settings
    APP_NAME: str = "AI Trading Signal Generator"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = os.getenv('DEBUG', 'False').lower() == 'true'
    
    # API Configuration
    API_HOST: str = os.getenv('API_HOST', '0.0.0.0')
    API_PORT: int = int(os.getenv('API_PORT', '8000'))
    
    # Streamlit Configuration
    STREAMLIT_PORT: int = int(os.getenv('STREAMLIT_PORT', '8501'))
    
    # MLflow Configuration
    MLFLOW_TRACKING_URI: str = os.getenv('MLFLOW_TRACKING_URI', 'http://localhost:5000')
    MLFLOW_EXPERIMENT_NAME: str = os.getenv('MLFLOW_EXPERIMENT_NAME', 'trading_signals')
    
    # Signal Generation Settings
    MIN_CONFIDENCE_THRESHOLD: int = int(os.getenv('MIN_CONFIDENCE_THRESHOLD', '50'))
    RSI_OVERSOLD: int = int(os.getenv('RSI_OVERSOLD', '30'))
    RSI_OVERBOUGHT: int = int(os.getenv('RSI_OVERBOUGHT', '70'))
    
    # Data Fetching Settings
    DEFAULT_PERIOD: str = os.getenv('DEFAULT_PERIOD', '6mo')
    DEFAULT_INTERVAL: str = os.getenv('DEFAULT_INTERVAL', '1d')
    REQUEST_TIMEOUT: int = int(os.getenv('REQUEST_TIMEOUT', '10'))
    
    # Logging
    LOG_LEVEL: str = os.getenv('LOG_LEVEL', 'INFO')
    LOG_FILE: str = os.getenv('LOG_FILE', 'logs/app.log')
    
    # Prefect Configuration
    PREFECT_API_URL: str = os.getenv('PREFECT_API_URL', 'http://localhost:4200')
    
    @classmethod
    def validate_config(cls) -> dict:
        """Validate critical configuration and return status"""
        issues = []
        warnings = []
        
        # Check critical API keys
        if not cls.ALPHA_VANTAGE_KEY:
            warnings.append("Alpha Vantage API key not set")
        
        if not cls.FMP_KEY:
            warnings.append("Financial Modeling Prep API key not set")
        
        if not cls.BINANCE_API_KEY:
            warnings.append("Binance API key not set")
        
        # Check database
        if 'localhost' in cls.DATABASE_URL and not cls.DEBUG:
            warnings.append("Using localhost database in production mode")
        
        return {
            'valid': len(issues) == 0,
            'issues': issues,
            'warnings': warnings
        }
    
    @classmethod
    def get_data_source_config(cls) -> dict:
        """Get configuration for all data sources"""
        return {
            'alpha_vantage': {
                'api_key': cls.ALPHA_VANTAGE_KEY,
                'enabled': bool(cls.ALPHA_VANTAGE_KEY)
            },
            'fmp': {
                'api_key': cls.FMP_KEY,
                'enabled': bool(cls.FMP_KEY)
            },
            'binance': {
                'api_key': cls.BINANCE_API_KEY,
                'secret_key': cls.BINANCE_SECRET_KEY,
                'enabled': bool(cls.BINANCE_API_KEY and cls.BINANCE_SECRET_KEY)
            },
            'twelve_data': {
                'api_key': cls.TWELVE_DATA_KEY,
                'enabled': bool(cls.TWELVE_DATA_KEY)
            }
        }

# Create singleton instance
config = Config()