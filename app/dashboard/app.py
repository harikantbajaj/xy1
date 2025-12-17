"""
AI Trading Signal Generator - Standalone Streamlit Dashboard
Single file version - no external dependencies on app modules
"""

# ================================
# IMPORTS
# ================================
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import requests
from datetime import datetime, timedelta
import os
import logging
from typing import Dict, Optional
from dataclasses import dataclass
import numpy as np

# ================================
# CONFIGURATION
# ================================

class Config:
    """Inline configuration"""
    # API Configuration - FIXED: Changed 0.0.0.0 to localhost
    API_HOST = os.getenv('API_HOST', 'localhost')  # ✅ CHANGED FROM '0.0.0.0'
    API_PORT = int(os.getenv('API_PORT', '8000'))
    
    # App Settings
    DEBUG = os.getenv('DEBUG', 'True').lower() == 'true'
    
    # Signal Parameters
    MIN_CONFIDENCE_THRESHOLD = int(os.getenv('MIN_CONFIDENCE_THRESHOLD', '50'))
    
    # Logging
    LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')

# Create config instance
config = Config()

# ================================
# LOGGING SETUP
# ================================

logging.basicConfig(
    level=getattr(logging, config.LOG_LEVEL),
    format='%(asctime)s | %(levelname)-8s | %(name)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)

# ================================
# PAGE CONFIGURATION
# ================================

st.set_page_config(
    page_title="AI Trading Signal Generator",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

def test_api_connection():
    """Test if API is reachable with better diagnostics"""
    try:
        # Try localhost first
        url = f"http://localhost:{config.API_PORT}/health"
        response = requests.get(url, timeout=2)
        if response.status_code == 200:
            return True, "localhost", None
    except requests.exceptions.ConnectionError:
        pass
    except Exception as e:
        return False, None, f"Error connecting to localhost: {str(e)}"
    
    # Try 127.0.0.1
    try:
        url = f"http://127.0.0.1:{config.API_PORT}/health"
        response = requests.get(url, timeout=2)
        if response.status_code == 200:
            return True, "127.0.0.1", None
    except Exception as e:
        return False, None, f"Cannot connect to API: {str(e)}"
    
    return False, None, "API server not responding on any address"

# ================================
# CUSTOM CSS
# ================================

st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 1rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 0.5rem 0;
    }
    .buy-signal {
        color: #00cc00;
        font-weight: bold;
    }
    .sell-signal {
        color: #ff3333;
        font-weight: bold;
    }
    .hold-signal {
        color: #ffa500;
        font-weight: bold;
    }
    .stTabs [data-baseweb="tab-list"] {
        gap: 2px;
    }
    .stTabs [data-baseweb="tab"] {
        padding: 10px 20px;
    }
    .success-box {
        padding: 1rem;
        background-color: #d4edda;
        border-left: 4px solid #28a745;
        border-radius: 4px;
        margin: 1rem 0;
    }
    .error-box {
        padding: 1rem;
        background-color: #f8d7da;
        border-left: 4px solid #dc3545;
        border-radius: 4px;
        margin: 1rem 0;
    }
</style>
""", unsafe_allow_html=True)

# ================================
# HELPER FUNCTIONS
# ================================

@st.cache_data(ttl=300)
def fetch_api_data(endpoint: str, params: dict = None) -> dict:
    """Fetch data from FastAPI backend"""
    try:
        url = f"http://{config.API_HOST}:{config.API_PORT}{endpoint}"
        logger.info(f"Fetching from: {url}")
        response = requests.get(url, params=params, timeout=30)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.ConnectionError:
        st.error("❌ Cannot connect to API server. Make sure FastAPI is running on port 8000.")
        st.code(f"python -m uvicorn app.api.main:app --host 0.0.0.0 --port 8000 --reload")
        return None
    except requests.exceptions.RequestException as e:
        logger.error(f"API request failed: {e}")
        st.error(f"Failed to fetch data: {str(e)}")
        return None

@st.cache_data(ttl=300)
def generate_signals_from_api(symbol: str, market_type: str, period: str, 
                               interval: str, min_confidence: int) -> dict:
    """Generate signals using the API"""
    try:
        url = f"http://{config.API_HOST}:{config.API_PORT}/generate-signals/{symbol}"
        payload = {
            "symbol": symbol,
            "market_type": market_type,
            "period": period,
            "interval": interval,
            "min_confidence": min_confidence
        }
        logger.info(f"Generating signals for {symbol}")
        response = requests.post(url, json=payload, timeout=60)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.ConnectionError:
        st.error("❌ Cannot connect to API server. Make sure FastAPI is running.")
        return None
    except requests.exceptions.RequestException as e:
        logger.error(f"Signal generation failed: {e}")
        st.error(f"Failed to generate signals: {str(e)}")
        return None

def format_signal_table(signals_df: pd.DataFrame) -> pd.DataFrame:
    """Format signals dataframe for display"""
    if signals_df.empty:
        return signals_df
    
    df = signals_df.copy()
    
    try:
        # Format date
        if 'Date' in df.columns:
            df['Date'] = pd.to_datetime(df['Date']).dt.strftime('%Y-%m-%d')
        
        # Format numeric columns with safety checks
        if 'Close' in df.columns:
            df['Close'] = pd.to_numeric(df['Close'], errors='coerce').round(2)
        if 'RSI' in df.columns:
            df['RSI'] = pd.to_numeric(df['RSI'], errors='coerce').round(2)
        if 'Confidence' in df.columns:
            df['Confidence'] = pd.to_numeric(df['Confidence'], errors='coerce').fillna(0).astype(int)
        
        # Select and reorder columns (only those that exist)
        display_cols = ['Date', 'Signal', 'Pattern', 'Close', 'RSI', 'Confidence', 'Reason']
        available_cols = [col for col in display_cols if col in df.columns]
        df = df[available_cols]
        
    except Exception as e:
        logger.error(f"Error formatting signal table: {e}")
        # Return original if formatting fails
        return signals_df
    
    return df

# ================================
# CHART FUNCTIONS
# ================================

def create_candlestick_chart(df: pd.DataFrame, signals_df: pd.DataFrame = None) -> go.Figure:
    """Create interactive candlestick chart with indicators and signals"""
    
    # Create subplots
    fig = make_subplots(
        rows=3, cols=1,
        shared_xaxes=True,
        vertical_spacing=0.05,
        row_heights=[0.6, 0.2, 0.2],
        subplot_titles=('Price & Indicators', 'RSI', 'Volume')
    )
    
    # Candlestick chart
    fig.add_trace(
        go.Candlestick(
            x=df.index,
            open=df['Open'],
            high=df['High'],
            low=df['Low'],
            close=df['Close'],
            name='OHLC',
            increasing_line_color='#26a69a',
            decreasing_line_color='#ef5350'
        ),
        row=1, col=1
    )
    
    # Moving Averages
    if 'SMA_20' in df.columns:
        fig.add_trace(
            go.Scatter(
                x=df.index, y=df['SMA_20'],
                name='SMA 20',
                line=dict(color='orange', width=1.5),
                opacity=0.7
            ),
            row=1, col=1
        )
    
    if 'SMA_50' in df.columns:
        fig.add_trace(
            go.Scatter(
                x=df.index, y=df['SMA_50'],
                name='SMA 50',
                line=dict(color='blue', width=1.5),
                opacity=0.7
            ),
            row=1, col=1
        )
    
    # Bollinger Bands
    if all(col in df.columns for col in ['BB_Upper', 'BB_Lower', 'BB_Middle']):
        fig.add_trace(
            go.Scatter(
                x=df.index, y=df['BB_Upper'],
                name='BB Upper',
                line=dict(color='gray', width=1, dash='dash'),
                opacity=0.5
            ),
            row=1, col=1
        )
        fig.add_trace(
            go.Scatter(
                x=df.index, y=df['BB_Lower'],
                name='BB Lower',
                line=dict(color='gray', width=1, dash='dash'),
                fill='tonexty',
                fillcolor='rgba(128, 128, 128, 0.1)',
                opacity=0.5
            ),
            row=1, col=1
        )
    
    # Add buy/sell signals
    if signals_df is not None and not signals_df.empty:
        # Ensure we have the required columns
        if 'Date' in signals_df.columns and 'Close' in signals_df.columns and 'Signal' in signals_df.columns:
            buy_signals = signals_df[signals_df['Signal'] == 'BUY']
            sell_signals = signals_df[signals_df['Signal'] == 'SELL']
            
            if not buy_signals.empty:
                fig.add_trace(
                    go.Scatter(
                        x=buy_signals['Date'],
                        y=buy_signals['Close'],
                        mode='markers',
                        name='Buy Signal',
                        marker=dict(
                            symbol='triangle-up',
                            size=12,
                            color='#00cc00',
                            line=dict(width=1, color='white')
                        )
                    ),
                    row=1, col=1
                )
            
            if not sell_signals.empty:
                fig.add_trace(
                    go.Scatter(
                        x=sell_signals['Date'],
                        y=sell_signals['Close'],
                        mode='markers',
                        name='Sell Signal',
                        marker=dict(
                            symbol='triangle-down',
                            size=12,
                            color='#ff3333',
                            line=dict(width=1, color='white')
                        )
                    ),
                    row=1, col=1
                )
    
    # RSI
    if 'RSI' in df.columns:
        fig.add_trace(
            go.Scatter(
                x=df.index, y=df['RSI'],
                name='RSI',
                line=dict(color='purple', width=2)
            ),
            row=2, col=1
        )
        
        # RSI levels
        fig.add_hline(y=70, line_dash="dash", line_color="red", opacity=0.5, row=2, col=1)
        fig.add_hline(y=30, line_dash="dash", line_color="green", opacity=0.5, row=2, col=1)
        fig.add_hline(y=50, line_dash="dot", line_color="gray", opacity=0.3, row=2, col=1)
    
    # Volume
    if 'Volume' in df.columns:
        colors = ['red' if row['Close'] < row['Open'] else 'green' 
                  for _, row in df.iterrows()]
        
        fig.add_trace(
            go.Bar(
                x=df.index,
                y=df['Volume'],
                name='Volume',
                marker_color=colors,
                opacity=0.5
            ),
            row=3, col=1
        )
    
    # Update layout
    fig.update_layout(
        height=900,
        showlegend=True,
        xaxis_rangeslider_visible=False,
        hovermode='x unified',
        template='plotly_white'
    )
    
    # Update y-axes
    fig.update_yaxes(title_text="Price", row=1, col=1)
    fig.update_yaxes(title_text="RSI", range=[0, 100], row=2, col=1)
    if 'Volume' in df.columns:
        fig.update_yaxes(title_text="Volume", row=3, col=1)
    
    return fig

def create_metrics_chart(metrics: dict) -> go.Figure:
    """Create metrics visualization"""
    if not metrics:
        return None
    
    fig = go.Figure()
    
    categories = ['Precision', 'Win Rate', 'Sharpe Ratio']
    values = [
        metrics.get('precision', 0) * 100,
        metrics.get('win_rate', 0) * 100,
        min(metrics.get('sharpe_ratio', 0) * 20, 100)  # Scale Sharpe for visualization
    ]
    
    fig.add_trace(go.Bar(
        x=categories,
        y=values,
        marker_color=['#1f77b4', '#ff7f0e', '#2ca02c'],
        text=[f'{v:.1f}%' for v in values],
        textposition='auto'
    ))
    
    fig.update_layout(
        title='Performance Metrics',
        yaxis_title='Score (%)',
        height=300,
        template='plotly_white'
    )
    
    return fig

# ================================
# MAIN DASHBOARD
# ================================

def main():
    # Header
    st.markdown('<p class="main-header">📈 AI Trading Signal Generator</p>', unsafe_allow_html=True)
    st.markdown("---")
    
    # Check API connection
    api_status = fetch_api_data("/health")
    
    if api_status:
        st.sidebar.success("✅ API Connected")
    else:
        st.sidebar.error("❌ API Disconnected")
        st.error("""
        ### ⚠️ API Server Not Running
        
        Please start the FastAPI backend first:
        
        ```
        python -m uvicorn app.api.main:app --host 0.0.0.0 --port 8000 --reload
        ```
        
        Or if you're in the project directory:
        ```
        cd C:\\xy1
        python -m uvicorn app.api.main:app --reload
        ```
        """)
        return
    
    # Sidebar - Input Parameters
    st.sidebar.header("📊 Configuration")
    
    # Symbol input
    symbol = st.sidebar.text_input(
        "Symbol",
        value="AAPL",
        help="Enter stock or crypto symbol (e.g., AAPL, TSLA, BTC, RELIANCE.NS)"
    ).upper()
    
    # Market type
    market_type = st.sidebar.selectbox(
        "Market Type",
        options=["US Stocks", "Indian Stocks", "Cryptocurrency"],
        help="Select the market type"
    )
    
    # Period
    period = st.sidebar.selectbox(
        "Historical Period",
        options=["1mo", "3mo", "6mo", "1y", "2y"],
        index=2,
        help="Historical data period"
    )
    
    # Interval
    interval = st.sidebar.selectbox(
        "Interval",
        options=["1d", "1wk"],
        index=0,
        help="Data interval"
    )
    
    # Minimum confidence
    min_confidence = st.sidebar.slider(
        "Minimum Confidence (%)",
        min_value=0,
        max_value=100,
        value=50,
        step=5,
        help="Filter signals by minimum confidence threshold"
    )
    
    # Generate button
    generate_btn = st.sidebar.button("🚀 Generate Signals", type="primary", use_container_width=True)
    
    st.sidebar.markdown("---")
    st.sidebar.markdown("### About")
    st.sidebar.info(
        "This dashboard analyzes market data and generates AI-powered "
        "buy/sell signals using technical indicators and candlestick patterns."
    )
    
    # Main content area
    if generate_btn:
        with st.spinner(f'🔍 Analyzing {symbol}... This may take a few seconds.'):
            # Generate signals
            result = generate_signals_from_api(
                symbol, market_type, period, interval, min_confidence
            )
            
            if result:
                st.success(f"✅ Analysis complete for {symbol}")
                
                # Store in session state
                st.session_state['result'] = result
                st.session_state['symbol'] = symbol
                st.session_state['market_type'] = market_type
                st.session_state['period'] = period
                st.session_state['interval'] = interval
    
    # Display results if available
    if 'result' in st.session_state and st.session_state['result']:
        result = st.session_state['result']
        signals = result.get('signals', [])
        metrics = result.get('metrics', {})
        
        # Tabs for different views
        tab1, tab2, tab3, tab4 = st.tabs([
            "📊 Overview", 
            "📈 Chart Analysis", 
            "📋 Signal Details", 
            "📉 Performance Metrics"
        ])
        
        # ==================== TAB 1: Overview ====================
        with tab1:
            st.subheader(f"{st.session_state['symbol']} - Market Overview")
            
            # Key metrics
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                st.metric(
                    "Total Signals",
                    len(signals),
                    help="Total number of trading signals generated"
                )
            
            with col2:
                buy_count = sum(1 for s in signals if s.get('Signal') == 'BUY')
                st.metric(
                    "Buy Signals",
                    buy_count,
                    help="Number of buy signals"
                )
            
            with col3:
                sell_count = sum(1 for s in signals if s.get('Signal') == 'SELL')
                st.metric(
                    "Sell Signals",
                    sell_count,
                    help="Number of sell signals"
                )
            
            with col4:
                if signals:
                    avg_confidence = sum(s.get('Confidence', 0) for s in signals) / len(signals)
                    st.metric(
                        "Avg Confidence",
                        f"{avg_confidence:.0f}%",
                        help="Average confidence of all signals"
                    )
                else:
                    st.metric("Avg Confidence", "N/A")
            
            st.markdown("---")
            
            # Latest signals preview
            if signals:
                st.subheader("📌 Latest Signals")
                signals_df = pd.DataFrame(signals)
                signals_df = format_signal_table(signals_df)
                
                # Display last 10 signals
                display_df = signals_df.head(10)
                
                # Style the dataframe
                def highlight_signal(row):
                    if row['Signal'] == 'BUY':
                        return ['background-color: #d4edda'] * len(row)
                    elif row['Signal'] == 'SELL':
                        return ['background-color: #f8d7da'] * len(row)
                    else:
                        return [''] * len(row)
                
                st.dataframe(
                    display_df.style.apply(highlight_signal, axis=1),
                    use_container_width=True,
                    hide_index=True
                )
            else:
                st.info("No signals generated with the current confidence threshold. "
                       "Try lowering the minimum confidence in the sidebar.")
            
            # Performance summary
            if metrics:
                st.markdown("---")
                st.subheader("🎯 Performance Summary")
                
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    st.metric(
                        "Precision",
                        f"{metrics.get('precision', 0):.2%}",
                        help="Precision of trading signals"
                    )
                
                with col2:
                    st.metric(
                        "Win Rate",
                        f"{metrics.get('win_rate', 0):.2%}",
                        help="Percentage of profitable trades"
                    )
                
                with col3:
                    sharpe = metrics.get('sharpe_ratio', 0)
                    st.metric(
                        "Sharpe Ratio",
                        f"{sharpe:.2f}",
                        delta=f"{'Good' if sharpe > 1 else 'Poor'}",
                        help="Risk-adjusted return metric"
                    )
        
        # ==================== TAB 2: Chart Analysis ====================
        with tab2:
            st.subheader("📈 Technical Chart Analysis")
            
            # Fetch raw data for chart
            with st.spinner("Loading chart data..."):
                data_result = fetch_api_data(
                    f"/fetch-data/{st.session_state['symbol']}",
                    params={
                        'market_type': st.session_state['market_type'],
                        'period': st.session_state.get('period', '6mo'),
                        'interval': st.session_state.get('interval', '1d')
                    }
                )
            
            if data_result and 'data' in data_result:
                # Convert to DataFrame
                df = pd.DataFrame(data_result['data'])
                if 'Date' in df.columns:
                    df['Date'] = pd.to_datetime(df['Date'])
                    df.set_index('Date', inplace=True)
                
                # Convert signals to DataFrame
                signals_df = pd.DataFrame(signals) if signals else pd.DataFrame()
                if not signals_df.empty and 'Date' in signals_df.columns:
                    signals_df['Date'] = pd.to_datetime(signals_df['Date'])
                
                # Create and display chart
                fig = create_candlestick_chart(df, signals_df)
                st.plotly_chart(fig, use_container_width=True)
                
                # Chart insights
                with st.expander("📊 Chart Insights"):
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        st.markdown("**Current Indicators:**")
                        if not df.empty:
                            latest = df.iloc[-1]
                            st.write(f"- **Close:** ${latest['Close']:.2f}")
                            if 'RSI' in df.columns:
                                rsi = latest['RSI']
                                rsi_status = "Overbought" if rsi > 70 else "Oversold" if rsi < 30 else "Neutral"
                                st.write(f"- **RSI:** {rsi:.2f} ({rsi_status})")
                            if 'SMA_20' in df.columns:
                                st.write(f"- **SMA 20:** ${latest['SMA_20']:.2f}")
                            if 'SMA_50' in df.columns:
                                st.write(f"- **SMA 50:** ${latest['SMA_50']:.2f}")
                    
                    with col2:
                        st.markdown("**Trend Analysis:**")
                        if not df.empty and 'SMA_20' in df.columns and 'SMA_50' in df.columns:
                            close = latest['Close']
                            sma20 = latest['SMA_20']
                            sma50 = latest['SMA_50']
                            
                            if close > sma20 > sma50:
                                st.success("✅ Strong Uptrend")
                            elif close < sma20 < sma50:
                                st.error("❌ Strong Downtrend")
                            elif close > sma20:
                                st.info("📈 Bullish")
                            elif close < sma20:
                                st.warning("📉 Bearish")
                            else:
                                st.info("➡️ Sideways")
            else:
                st.error("Failed to load chart data")
        
        # ==================== TAB 3: Signal Details ====================
        with tab3:
            st.subheader("📋 Detailed Signal Analysis")
            
            if signals:
                signals_df = pd.DataFrame(signals)
                signals_df = format_signal_table(signals_df)
                
                # Filter options
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    signal_filter = st.multiselect(
                        "Filter by Signal",
                        options=['BUY', 'SELL'],
                        default=['BUY', 'SELL']
                    )
                
                with col2:
                    if 'Pattern' in signals_df.columns:
                        pattern_filter = st.multiselect(
                            "Filter by Pattern",
                            options=signals_df['Pattern'].unique(),
                            default=signals_df['Pattern'].unique()
                        )
                    else:
                        pattern_filter = []
                
                with col3:
                    confidence_filter = st.slider(
                        "Confidence Range",
                        0, 100, (0, 100)
                    )
                
                # Apply filters
                filtered_df = signals_df.copy()
                
                if signal_filter:
                    filtered_df = filtered_df[filtered_df['Signal'].isin(signal_filter)]
                
                if pattern_filter and 'Pattern' in filtered_df.columns:
                    filtered_df = filtered_df[filtered_df['Pattern'].isin(pattern_filter)]
                
                if 'Confidence' in filtered_df.columns:
                    filtered_df = filtered_df[
                        (filtered_df['Confidence'] >= confidence_filter[0]) &
                        (filtered_df['Confidence'] <= confidence_filter[1])
                    ]
                
                st.markdown(f"**Showing {len(filtered_df)} of {len(signals_df)} signals**")
                
                # Display filtered signals
                st.dataframe(
                    filtered_df,
                    use_container_width=True,
                    hide_index=True
                )
                
                # Download button
                csv = filtered_df.to_csv(index=False)
                st.download_button(
                    label="📥 Download Signals (CSV)",
                    data=csv,
                    file_name=f"{st.session_state['symbol']}_signals_{datetime.now().strftime('%Y%m%d')}.csv",
                    mime="text/csv"
                )
            else:
                st.info("No signals to display")
        
        # ==================== TAB 4: Performance Metrics ====================
        with tab4:
            st.subheader("📉 Performance Metrics")
            
            if metrics:
                # Metrics chart
                metrics_fig = create_metrics_chart(metrics)
                if metrics_fig:
                    st.plotly_chart(metrics_fig, use_container_width=True)
                
                # Detailed metrics
                col1, col2 = st.columns(2)
                
                with col1:
                    st.markdown("### 📊 Trading Metrics")
                    st.metric("Total Trades", metrics.get('total_trades', 0))
                    st.metric("Precision", f"{metrics.get('precision', 0):.2%}")
                    st.metric("Win Rate", f"{metrics.get('win_rate', 0):.2%}")
                
                with col2:
                    st.markdown("### 💰 Return Metrics")
                    total_return = metrics.get('total_return', 0)
                    st.metric(
                        "Total Return",
                        f"{total_return:+.2%}",
                        delta=f"{'Profit' if total_return > 0 else 'Loss'}"
                    )
                    st.metric("Sharpe Ratio", f"{metrics.get('sharpe_ratio', 0):.2f}")
                
                # Metric explanations
                with st.expander("ℹ️ Understanding Metrics"):
                    st.markdown("""
                    - **Precision**: Accuracy of positive predictions (signals that turned profitable)
                    - **Win Rate**: Percentage of profitable trades
                    - **Sharpe Ratio**: Risk-adjusted return (>1 is good, >2 is excellent)
                    - **Total Return**: Cumulative return from all signals
                    """)
            else:
                st.info("No performance metrics available. Generate signals with at least one signal to see metrics.")
    
    else:
        # Welcome screen
        st.markdown("""
        ### Welcome to the AI Trading Signal Generator! 👋
        
        This dashboard helps you make informed trading decisions using:
        
        - 📊 **Technical Indicators**: RSI, MACD, Moving Averages, Bollinger Bands
        - 🕯️ **Candlestick Patterns**: Hammer, Engulfing, Morning Star, and more
        - 🤖 **AI-Powered Analysis**: Confidence scores and explainable signals
        - 📈 **Interactive Charts**: Visualize trends and patterns
        
        #### Getting Started:
        1. Make sure FastAPI backend is running (see sidebar for status)
        2. Enter a symbol in the sidebar (e.g., AAPL, BTC, TSLA)
        3. Select your market type and time period
        4. Click "Generate Signals" to analyze
        
        #### Supported Markets:
        - 🇺🇸 **US Stocks**: AAPL, TSLA, MSFT, GOOGL, etc.
        - 🇮🇳 **Indian Stocks**: RELIANCE.NS, TCS.NS, INFY.NS, etc.
        - 💰 **Cryptocurrency**: BTC, ETH, ADA, SOL, etc.
        """)
        
        # Sample signals display
        st.markdown("---")
        st.markdown("### 📌 Try These Popular Symbols:")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.markdown("**US Stocks**")
            st.code("AAPL\nTSLA\nMSFT\nGOOGL\nAMZN")
        
        with col2:
            st.markdown("**Indian Stocks**")
            st.code("RELIANCE.NS\nTCS.NS\nINFY.NS\nHDFCBANK.NS")
        
        with col3:
            st.markdown("**Cryptocurrency**")
            st.code("BTC\nETH\nADA\nSOL\nDOT")
        
        # API Setup Instructions
        with st.expander("🔧 Backend Setup Instructions"):
            st.markdown("""
            ### Starting the FastAPI Backend
            
            **Option 1: From project root**
            ```
            cd C:\\xy1
            python -m uvicorn app.api.main:app --host 0.0.0.0 --port 8000 --reload
            ```
            
            **Option 2: If you're already in the right directory**
            ```
            uvicorn app.api.main:app --reload
            ```
            
            **Option 3: Direct Python execution**
            ```
            cd C:\\xy1
            python app/api/main.py
            ```
            
            Once the API is running, you'll see:
            ```
            INFO:     Uvicorn running on http://0.0.0.0:8000
            INFO:     Application startup complete.
            ```
            
            Then refresh this dashboard and the API connection will be established! ✅
            """)

if __name__ == "__main__":
    main()