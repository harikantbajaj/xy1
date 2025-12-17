"""
FastAPI Application - Corrected Version
REST API for trading signal generation with proper imports and error handling
"""
from fastapi import FastAPI, HTTPException, BackgroundTasks, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from typing import List, Optional, Dict
from datetime import datetime
import pandas as pd
import sys
import os
from pathlib import Path

# ================================
# FIX IMPORTS - Add project root to path
# ================================
# Get the absolute path to project root (3 levels up from this file)
current_file = Path(__file__).resolve()
project_root = current_file.parent.parent.parent

# Add project root to Python path if not already there
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

# Verify we're in the right directory
if not (project_root / 'app').exists():
    raise RuntimeError(
        f"Cannot find 'app' directory. Make sure you're running from project root.\n"
        f"Expected: {project_root / 'app'}\n"
        f"Run command: cd {project_root} && python -m uvicorn app.api.main:app --reload"
    )

# Now import modules with error handling
try:
    from app.core.data_ops import DataOpsLayer
    from app.core.environment import EnvironmentLayer
    from app.core.agents import AnalystAgent
    from app.utils.config import config
    from app.utils.logger import get_logger
    from app.utils.metrics import metrics_calculator
except ImportError as e:
    print(f"\n❌ Import Error: {e}")
    print(f"\n📍 Current working directory: {os.getcwd()}")
    print(f"📍 Project root: {project_root}")
    print(f"📍 Python path: {sys.path[:3]}")
    print(f"\n💡 Fix: Run from project root with:")
    print(f"   cd {project_root}")
    print(f"   python -m uvicorn app.api.main:app --host 0.0.0.0 --port 8000 --reload")
    sys.exit(1)

# Initialize logger
logger = get_logger(__name__)

# ================================
# Initialize FastAPI app
# ================================
app = FastAPI(
    title=getattr(config, 'APP_NAME', 'AI Trading Signal Generator'),
    version=getattr(config, 'APP_VERSION', '1.0.0'),
    description="AI-powered trading signal generation API with candlestick patterns and technical indicators",
    docs_url="/docs",
    redoc_url="/redoc"
)

# ================================
# CORS Configuration - FIXED FOR SECURITY
# ================================
# Instead of allowing all origins (*), specify exact origins
allowed_origins = [
    "http://localhost:8501",  # Streamlit
    "http://localhost:3000",  # React (if used later)
    "http://127.0.0.1:8501",
    "http://127.0.0.1:3000"
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,  # Fixed: was "*" which is insecure
    allow_credentials=True,
    allow_methods=["GET", "POST"],  # Fixed: Only allow needed methods
    allow_headers=["*"],
)

# ================================
# Initialize layers with error handling
# ================================
try:
    data_ops = DataOpsLayer()
    env_layer = EnvironmentLayer()
    analyst_agent = AnalystAgent()
    logger.info("✅ All layers initialized successfully")
except Exception as e:
    logger.error(f"❌ Failed to initialize layers: {e}")
    raise

# ================================
# Pydantic Models
# ================================

class SignalRequest(BaseModel):
    """Request model for signal generation"""
    symbol: str = Field(..., description="Stock/crypto symbol", example="AAPL")
    market_type: str = Field(
        ..., 
        description="Market type", 
        example="US Stocks",
        pattern="^(US Stocks|Indian Stocks|Cryptocurrency)$"
    )
    period: str = Field(
        default="6mo", 
        description="Historical period",
        pattern="^(1mo|3mo|6mo|1y|2y|5y|10y)$"
    )
    interval: str = Field(
        default="1d", 
        description="Data interval",
        pattern="^(1d|1wk|1mo)$"
    )
    min_confidence: int = Field(
        default=50, 
        ge=0, 
        le=100, 
        description="Minimum confidence threshold (0-100)"
    )

class SignalResponse(BaseModel):
    """Response model for generated signals"""
    symbol: str
    market_type: str
    signals: List[Dict]
    metrics: Dict
    timestamp: str
    data_points: int = 0

class HealthResponse(BaseModel):
    """Health check response"""
    status: str
    version: str
    timestamp: str
    data_sources: Dict
    layers_initialized: bool = True

class MetricsResponse(BaseModel):
    """Performance metrics response"""
    precision: float
    sharpe_ratio: float
    total_return: float
    win_rate: float
    total_trades: int

class ErrorResponse(BaseModel):
    """Error response model"""
    error: str
    detail: str
    timestamp: str

# ================================
# API Endpoints
# ================================

@app.get("/", response_model=Dict)
async def root():
    """
    Root endpoint - API information
    """
    logger.info("Root endpoint accessed")
    return {
        "message": "AI Trading Signal Generator API",
        "version": getattr(config, 'APP_VERSION', '1.0.0'),
        "status": "running",
        "endpoints": {
            "health": "/health",
            "docs": "/docs",
            "fetch_data": "/fetch-data/{symbol}",
            "generate_signals": "/generate-signals/{symbol}",
            "calculate_metrics": "/metrics"
        },
        "dashboard_url": f"http://localhost:{getattr(config, 'STREAMLIT_PORT', 8501)}"
    }

@app.get("/health", response_model=HealthResponse)
async def health_check():
    """
    Health check endpoint - Verify API and data sources are working
    """
    logger.info("Health check requested")
    
    try:
        # Check data sources configuration
        data_sources = config.get_data_source_config()
        
        return HealthResponse(
            status="healthy",
            version=getattr(config, 'APP_VERSION', '1.0.0'),
            timestamp=datetime.utcnow().isoformat(),
            data_sources={k: v['enabled'] for k, v in data_sources.items()},
            layers_initialized=True
        )
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return HealthResponse(
            status="degraded",
            version=getattr(config, 'APP_VERSION', '1.0.0'),
            timestamp=datetime.utcnow().isoformat(),
            data_sources={},
            layers_initialized=False
        )

@app.get("/fetch-data/{symbol}")
async def fetch_data(
    symbol: str,
    market_type: str = Query("US Stocks", description="Market type"),
    period: str = Query("6mo", description="Historical period"),
    interval: str = Query("1d", description="Data interval")
):
    """
    Fetch market data for a symbol
    
    **Parameters:**
    - **symbol**: Stock/crypto symbol (e.g., AAPL, BTC, RELIANCE.NS)
    - **market_type**: US Stocks, Indian Stocks, or Cryptocurrency
    - **period**: Historical period (1mo, 3mo, 6mo, 1y, 2y)
    - **interval**: Data interval (1d, 1wk)
    
    **Returns:** OHLCV data with technical indicators
    """
    try:
        logger.info(f"Fetching data for {symbol} ({market_type})")
        
        # Input validation
        if not symbol or len(symbol) < 1:
            raise HTTPException(status_code=400, detail="Invalid symbol")
        
        # Fetch data
        df = data_ops.fetch_data(symbol, market_type, period, interval)
        
        if df is None or df.empty:
            raise HTTPException(
                status_code=404, 
                detail=f"No data found for {symbol}. Check symbol format or try a different period."
            )
        
        # Convert to JSON-serializable format
        data = df.reset_index().to_dict(orient='records')
        
        # Format dates
        for record in data:
            if 'Date' in record:
                # Handle both Timestamp and datetime objects
                if hasattr(record['Date'], 'isoformat'):
                    record['Date'] = record['Date'].isoformat()
                else:
                    record['Date'] = str(record['Date'])
        
        logger.info(f"Successfully fetched {len(data)} data points for {symbol}")
        
        return {
            "symbol": symbol,
            "market_type": market_type,
            "period": period,
            "interval": interval,
            "data_points": len(data),
            "data": data,  # Return all data, frontend can limit if needed
            "timestamp": datetime.utcnow().isoformat()
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching data for {symbol}: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500, 
            detail=f"Internal error while fetching data: {str(e)}"
        )

@app.post("/generate-signals/{symbol}", response_model=SignalResponse)
async def generate_signals(
    symbol: str,
    request: SignalRequest,
    background_tasks: BackgroundTasks = None  # Fixed: Added default None
):
    """
    Generate trading signals for a symbol
    
    **Parameters:**
    - **symbol**: Stock/crypto symbol
    - **request**: SignalRequest with analysis parameters
    
    **Returns:** Trading signals with confidence scores and performance metrics
    """
    try:
        logger.info(f"Generating signals for {symbol} (confidence >= {request.min_confidence}%)")
        
        # Fetch data
        df = data_ops.fetch_data(
            symbol,
            request.market_type,
            request.period,
            request.interval
        )
        
        if df is None or df.empty:
            raise HTTPException(
                status_code=404, 
                detail=f"No data available for {symbol}. Check symbol or try different market type."
            )
        
        data_points = len(df)
        logger.info(f"Fetched {data_points} data points for {symbol}")
        
        # Calculate indicators
        df = env_layer.calculate_technical_indicators(df)
        logger.info(f"Calculated technical indicators for {symbol}")
        
        # Detect patterns
        patterns = env_layer.detect_candlestick_patterns(df)
        total_patterns = sum(len(v) for v in patterns.values())
        logger.info(f"Detected {total_patterns} candlestick patterns for {symbol}")
        
        # Generate signals
        signals_df = analyst_agent.generate_signals(df, patterns)
        
        # Filter by confidence
        if not signals_df.empty:
            original_count = len(signals_df)
            signals_df = signals_df[signals_df['Confidence'] >= request.min_confidence]
            logger.info(f"Filtered signals: {len(signals_df)}/{original_count} meet confidence >= {request.min_confidence}%")
        
        # Calculate metrics
        metrics = {}
        if not signals_df.empty:
            try:
                perf_metrics = metrics_calculator.calculate_all_metrics(signals_df, df)
                metrics = {
                    'precision': float(perf_metrics.precision),
                    'sharpe_ratio': float(perf_metrics.sharpe_ratio),
                    'total_return': float(perf_metrics.total_return),
                    'win_rate': float(perf_metrics.win_rate),
                    'total_trades': int(perf_metrics.total_trades)
                }
            except Exception as e:
                logger.warning(f"Could not calculate metrics: {e}")
                metrics = {
                    'precision': 0.0,
                    'sharpe_ratio': 0.0,
                    'total_return': 0.0,
                    'win_rate': 0.0,
                    'total_trades': len(signals_df)
                }
        
        # Convert signals to JSON
        signals = []
        if not signals_df.empty:
            signals_dict = signals_df.to_dict(orient='records')
            for signal in signals_dict:
                # Handle datetime conversion
                if 'Date' in signal:
                    if hasattr(signal['Date'], 'isoformat'):
                        signal['Date'] = signal['Date'].isoformat()
                    else:
                        signal['Date'] = str(signal['Date'])
                
                # Ensure numeric types are JSON serializable
                for key in ['Close', 'RSI', 'SMA_20', 'SMA_50', 'Confidence']:
                    if key in signal and pd.notna(signal[key]):
                        signal[key] = float(signal[key])
                
                signals.append(signal)
        
        logger.info(f"✅ Generated {len(signals)} signals for {symbol}")
        
        return SignalResponse(
            symbol=symbol,
            market_type=request.market_type,
            signals=signals,
            metrics=metrics,
            timestamp=datetime.utcnow().isoformat(),
            data_points=data_points
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating signals for {symbol}: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500, 
            detail=f"Internal error while generating signals: {str(e)}"
        )

@app.get("/metrics", response_model=MetricsResponse)
async def get_metrics(
    symbol: str = Query(..., description="Symbol to calculate metrics for"),
    market_type: str = Query("US Stocks", description="Market type"),
    period: str = Query("6mo", description="Historical period")
):
    """
    Calculate performance metrics for a symbol's signals
    
    **Parameters:**
    - **symbol**: Stock/crypto symbol
    - **market_type**: Market type
    - **period**: Historical period for analysis
    
    **Returns:** Performance metrics including precision, Sharpe ratio, win rate
    """
    try:
        logger.info(f"Calculating metrics for {symbol}")
        
        # Fetch data and generate signals
        df = data_ops.fetch_data(symbol, market_type, period, "1d")
        
        if df is None or df.empty:
            raise HTTPException(status_code=404, detail=f"No data found for {symbol}")
        
        df = env_layer.calculate_technical_indicators(df)
        patterns = env_layer.detect_candlestick_patterns(df)
        signals_df = analyst_agent.generate_signals(df, patterns)
        
        if signals_df.empty:
            logger.warning(f"No signals generated for {symbol}")
            return MetricsResponse(
                precision=0.0,
                sharpe_ratio=0.0,
                total_return=0.0,
                win_rate=0.0,
                total_trades=0
            )
        
        # Calculate metrics
        metrics = metrics_calculator.calculate_all_metrics(signals_df, df)
        
        logger.info(f"Metrics calculated for {symbol}: precision={metrics.precision:.2%}")
        
        return MetricsResponse(
            precision=float(metrics.precision),
            sharpe_ratio=float(metrics.sharpe_ratio),
            total_return=float(metrics.total_return),
            win_rate=float(metrics.win_rate),
            total_trades=int(metrics.total_trades)
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error calculating metrics for {symbol}: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500, 
            detail=f"Internal error while calculating metrics: {str(e)}"
        )

@app.get("/dashboard")
async def dashboard_info():
    """Get Streamlit dashboard information"""
    port = getattr(config, 'STREAMLIT_PORT', 8501)
    return {
        "message": "Streamlit dashboard",
        "url": f"http://localhost:{port}",
        "instructions": "Run: streamlit run app/dashboard/app.py"
    }

# ================================
# Error Handlers
# ================================

@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    """Handle HTTP exceptions"""
    logger.warning(f"HTTP {exc.status_code}: {exc.detail}")
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": exc.detail,
            "status_code": exc.status_code,
            "timestamp": datetime.utcnow().isoformat()
        }
    )

@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Global exception handler for unexpected errors"""
    logger.error(f"Unhandled exception: {str(exc)}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "detail": str(exc) if getattr(config, 'DEBUG', False) else "An unexpected error occurred",
            "timestamp": datetime.utcnow().isoformat()
        }
    )

# ================================
# Startup/Shutdown Events
# ================================

@app.on_event("startup")
async def startup_event():
    """Run on application startup"""
    app_name = getattr(config, 'APP_NAME', 'AI Trading Signal Generator')
    app_version = getattr(config, 'APP_VERSION', '1.0.0')
    
    logger.info("=" * 60)
    logger.info(f"🚀 Starting {app_name} v{app_version}")
    logger.info("=" * 60)
    
    # Validate configuration
    try:
        validation = config.validate_config()
        if validation['warnings']:
            logger.warning("⚠️  Configuration warnings:")
            for warning in validation['warnings']:
                logger.warning(f"   - {warning}")
        else:
            logger.info("✅ Configuration validated successfully")
    except Exception as e:
        logger.error(f"❌ Configuration validation failed: {e}")
    
    # Log active data sources
    try:
        data_sources = config.get_data_source_config()
        active_sources = [k for k, v in data_sources.items() if v['enabled']]
        if active_sources:
            logger.info(f"📡 Active data sources: {', '.join(active_sources)}")
        else:
            logger.warning("⚠️  No API keys configured - using sample data")
    except Exception as e:
        logger.warning(f"Could not check data sources: {e}")
    
    logger.info("=" * 60)
    logger.info("✅ API ready to accept requests")
    logger.info(f"📖 API Documentation: http://localhost:{getattr(config, 'API_PORT', 8000)}/docs")
    logger.info("=" * 60)

@app.on_event("shutdown")
async def shutdown_event():
    """Run on application shutdown"""
    logger.info("👋 Shutting down application")

# ================================
# Run directly (for development only)
# ================================

if __name__ == "__main__":
    import uvicorn
    
    host = getattr(config, 'API_HOST', '0.0.0.0')
    port = getattr(config, 'API_PORT', 8000)
    debug = getattr(config, 'DEBUG', True)
    
    print(f"\n🚀 Starting FastAPI server...")
    print(f"📍 Host: {host}")
    print(f"📍 Port: {port}")
    print(f"📍 Debug: {debug}")
    print(f"📖 Docs: http://localhost:{port}/docs\n")
    
    uvicorn.run(
        "app.api.main:app",  # Fixed: Use module path, not "main:app"
        host=host,
        port=port,
        reload=debug,
        log_level="info"
    )
