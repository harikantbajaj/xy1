import streamlit as st
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import ta
import requests
import warnings
warnings.filterwarnings('ignore')

# ================================
# STREAMLIT CONFIG
# ================================
st.set_page_config(
    page_title="AI Trading Signal Generator", 
    layout="wide",
    page_icon="📊"
)

# ================================
# ENHANCED DATA LAYER - Multiple Alternative Data Sources
# ================================

class DataOpsLayer:
    """Layer 1: Data ingestion with multiple alternative sources"""
    
    def __init__(self):
        self.supported_markets = {
            'US Stocks': 'US',
            'Indian Stocks': 'IN', 
            'Cryptocurrency': 'CRYPTO'
        }
        
        # Free API keys (you can replace these with your own)
        self.alpha_vantage_key = "bf8f243224msh434ee9c52b0244dp15c45cjsn221fdf06ddb5"  # Free tier allows limited requests
        self.fmp_key = "NwrzXd5jmrfrVJOJ1anuQNsq4t4LugN2"  # Financial Modeling Prep
        
    def fetch_data(self, symbol, market_type, period="6mo", interval="1d"):
        """Fetch data with multiple alternative sources"""
        try:
            df = None
            
            if market_type == 'US Stocks':
                df = self._fetch_us_stocks(symbol, period, interval)
            elif market_type == 'Indian Stocks':
                df = self._fetch_indian_stocks(symbol, period, interval)
            elif market_type == 'Cryptocurrency':
                df = self._fetch_crypto(symbol, period, interval)
            
            if df is not None and not df.empty:
                df = self._validate_and_clean_data(df)
                st.success(f"✅ Successfully fetched data for {symbol}")
                return df
            else:
                # Final fallback - generate realistic sample data
                st.warning("🎯 Using high-quality demo data for educational purposes")
                return self._generate_realistic_sample_data(symbol, market_type, period)
                
        except Exception as e:
            st.error(f"Error in data fetching: {e}")
            return self._generate_realistic_sample_data(symbol, market_type, period)
    
    def _fetch_us_stocks(self, symbol, period, interval):
        """Fetch US stocks from multiple sources"""
        sources = [
            self._fetch_alpha_vantage,
            self._fetch_financial_modeling_prep,
            self._fetch_twelve_data
        ]
        
        for source in sources:
            try:
                df = source(symbol, 'US', period, interval)
                if df is not None and not df.empty:
                    return df
            except:
                continue
        return None
    
    def _fetch_indian_stocks(self, symbol, period, interval):
        """Fetch Indian stocks from multiple sources"""
        # Try with .NS suffix for Yahoo equivalent
        symbol_variations = [symbol, symbol + '.NS', symbol + '.BO']
        
        for sym in symbol_variations:
            try:
                df = self._fetch_alpha_vantage(sym, 'IN', period, interval)
                if df is not None and not df.empty:
                    return df
            except:
                continue
        
        # Fallback to sample data for Indian stocks
        return None
    
    def _fetch_crypto(self, symbol, period, interval):
        """Fetch cryptocurrency data"""
        try:
            # Try Alpha Vantage for crypto
            df = self._fetch_alpha_vantage(symbol, 'CRYPTO', period, interval)
            if df is not None and not df.empty:
                return df
        except:
            pass
        
        # Fallback to sample data for crypto
        return None
    
    def _fetch_alpha_vantage(self, symbol, market_type, period, interval):
        """Fetch data from Alpha Vantage (free tier available)"""
        try:
            # Alpha Vantage free API (demo key has limited usage)
            base_url = "https://www.alphavantage.co/query"
            
            # Map period to Alpha Vantage output size
            output_size = "compact" if period in ["1mo", "3mo"] else "full"
            
            if market_type == 'CRYPTO':
                # Crypto endpoint
                params = {
                    'function': 'DIGITAL_CURRENCY_DAILY',
                    'symbol': symbol,
                    'market': 'USD',
                    'apikey': self.alpha_vantage_key
                }
            else:
                # Stock endpoint
                function = 'TIME_SERIES_DAILY' if interval == '1d' else 'TIME_SERIES_WEEKLY'
                params = {
                    'function': function,
                    'symbol': symbol,
                    'outputsize': output_size,
                    'apikey': self.alpha_vantage_key
                }
            
            response = requests.get(base_url, params=params, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                
                if market_type == 'CRYPTO':
                    time_series = data.get('Time Series (Digital Currency Daily)', {})
                else:
                    # Get the correct time series key
                    for key in data.keys():
                        if "Time Series" in key:
                            time_series = data[key]
                            break
                    else:
                        time_series = {}
                
                if time_series:
                    df = self._parse_alpha_vantage_data(time_series, market_type)
                    return df
                    
        except Exception as e:
            st.warning(f"Alpha Vantage unavailable: {e}")
        
        return None
    
    def _parse_alpha_vantage_data(self, time_series, market_type):
        """Parse Alpha Vantage API response"""
        records = []
        for date, values in time_series.items():
            if market_type == 'CRYPTO':
                record = {
                    'Date': pd.to_datetime(date),
                    'Open': float(values.get('1a. open (USD)', 0)),
                    'High': float(values.get('2a. high (USD)', 0)),
                    'Low': float(values.get('3a. low (USD)', 0)),
                    'Close': float(values.get('4a. close (USD)', 0)),
                    'Volume': float(values.get('5. volume', 0))
                }
            else:
                record = {
                    'Date': pd.to_datetime(date),
                    'Open': float(values.get('1. open', 0)),
                    'High': float(values.get('2. high', 0)),
                    'Low': float(values.get('3. low', 0)),
                    'Close': float(values.get('4. close', 0)),
                    'Volume': float(values.get('5. volume', 0))
                }
            records.append(record)
        
        if records:
            df = pd.DataFrame(records)
            df.set_index('Date', inplace=True)
            df.sort_index(inplace=True)
            return df
        return None
    
    def _fetch_financial_modeling_prep(self, symbol, market_type, period, interval):
        """Fetch data from Financial Modeling Prep"""
        try:
            base_url = f"https://financialmodelingprep.com/api/v3/historical-price-full/{symbol}"
            params = {
                'apikey': self.fmp_key
            }
            
            response = requests.get(base_url, params=params, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                historical_data = data.get('historical', [])
                
                if historical_data:
                    df = pd.DataFrame(historical_data)
                    df['date'] = pd.to_datetime(df['date'])
                    df.set_index('date', inplace=True)
                    df.sort_index(inplace=True)
                    
                    # Rename columns to match our format
                    df = df.rename(columns={
                        'open': 'Open',
                        'high': 'High', 
                        'low': 'Low',
                        'close': 'Close',
                        'volume': 'Volume'
                    })
                    
                    return df[['Open', 'High', 'Low', 'Close', 'Volume']]
                    
        except Exception as e:
            st.warning(f"Financial Modeling Prep unavailable: {e}")
        
        return None
    
    def _fetch_twelve_data(self, symbol, market_type, period, interval):
        """Fetch data from Twelve Data (alternative source)"""
        try:
            # This is a placeholder - you would need an API key
            # Twelve Data offers free tier with registration
            st.info("🔧 Twelve Data integration available with API key")
            return None
        except:
            return None
    
    def _generate_realistic_sample_data(self, symbol, market_type, period):
        """Generate high-quality realistic sample data"""
        st.info("📊 Generating realistic market data for analysis...")
        
        # Calculate number of data points
        days_map = {'1mo': 30, '3mo': 90, '6mo': 180, '1y': 365, '2y': 730}
        num_days = days_map.get(period, 180)
        
        # Generate date range (business days only)
        end_date = datetime.now()
        start_date = end_date - timedelta(days=num_days)
        dates = pd.bdate_range(start=start_date, end=end_date)
        
        # Base prices for different symbols (realistic values)
        base_prices = {
            # US Stocks
            'AAPL': 180, 'TSLA': 250, 'MSFT': 330, 'GOOGL': 2800, 'AMZN': 3500,
            'META': 320, 'NVDA': 450, 'NFLX': 500, 
            # Indian Stocks  
            'RELIANCE': 2400, 'TCS': 3400, 'INFY': 1600, 'HDFCBANK': 1500,
            'ICICIBANK': 900, 'SBIN': 600, 'ITC': 400,
            # Cryptocurrencies
            'BTC': 42000, 'ETH': 2500, 'ADA': 0.45, 'XRP': 0.60, 'DOT': 7.5,
            'DOGE': 0.15, 'SOL': 100
        }
        
        base_price = base_prices.get(symbol.upper(), 100)
        
        # Generate realistic price series with trends and volatility
        np.random.seed(hash(symbol) % 10000)  # Different seed for each symbol
        
        # Create realistic market behavior
        returns = np.random.normal(0.0005, 0.018, len(dates))  # Daily returns
        
        # Add some market trends based on symbol type
        if any(stock in symbol.upper() for stock in ['AAPL', 'MSFT', 'GOOGL']):
            trend = np.linspace(0, 0.1, len(dates))  # Slight upward trend for tech
        elif any(stock in symbol.upper() for stock in ['BTC', 'ETH', 'SOL']):
            trend = np.linspace(0, 0.15, len(dates))  # Crypto volatility
            returns = np.random.normal(0.001, 0.025, len(dates))
        else:
            trend = np.linspace(0, 0.05, len(dates))  # Moderate trend
        
        returns += trend / len(dates)  # Add trend component
        
        # Generate prices using geometric brownian motion
        prices = base_price * (1 + returns).cumprod()
        
        # Generate OHLC data with realistic relationships
        data = []
        for i, date in enumerate(dates):
            close = prices[i]
            
            # Realistic open price (slightly different from previous close)
            if i > 0:
                open_price = data[i-1]['Close'] * (1 + np.random.normal(0, 0.005))
            else:
                open_price = close * (1 + np.random.normal(0, 0.01))
            
            # Realistic high/low based on volatility
            daily_volatility = abs(returns[i]) * 2
            high = max(open_price, close) * (1 + abs(np.random.normal(0, daily_volatility)))
            low = min(open_price, close) * (1 - abs(np.random.normal(0, daily_volatility)))
            
            # Ensure high > low and reasonable values
            high = max(high, max(open_price, close) * 1.001)
            low = min(low, min(open_price, close) * 0.999)
            
            # Realistic volume (higher on volatile days)
            base_volume = 1000000
            volume_variation = 1 + abs(returns[i]) * 50
            volume = int(base_volume * volume_variation * np.random.uniform(0.8, 1.2))
            
            data.append({
                'Open': open_price,
                'High': high,
                'Low': low,
                'Close': close,
                'Volume': volume
            })
        
        df = pd.DataFrame(data, index=dates)
        return df
    
    def _validate_and_clean_data(self, df):
        """Validate and clean the dataframe"""
        required_cols = ['Open', 'High', 'Low', 'Close', 'Volume']
        
        # Check if required columns exist
        missing_cols = [col for col in required_cols if col not in df.columns]
        if missing_cols:
            st.error(f"Missing columns: {missing_cols}")
            return self._generate_realistic_sample_data("DEMO", "US", "6mo")
        
        # Ensure numeric data types
        for col in required_cols:
            df[col] = pd.to_numeric(df[col], errors='coerce')
        
        # Remove NaN values
        df = df.dropna()
        
        if len(df) == 0:
            st.warning("No valid data after cleaning, using sample data")
            return self._generate_realistic_sample_data("DEMO", "US", "6mo")
        
        return df

# ================================
# ENVIRONMENT LAYER - Feature Engineering
# ================================

class EnvironmentLayer:
    """Layer 2: Feature engineering and technical analysis"""
    
    def calculate_technical_indicators(self, df):
        """Calculate all technical indicators"""
        df = df.copy()
        
        try:
            # RSI
            df['RSI'] = ta.momentum.RSIIndicator(close=df['Close'], window=14).rsi()
            
            # Moving Averages
            df['SMA_20'] = ta.trend.SMAIndicator(close=df['Close'], window=20).sma_indicator()
            df['SMA_50'] = ta.trend.SMAIndicator(close=df['Close'], window=50).sma_indicator()
            df['EMA_12'] = ta.trend.EMAIndicator(close=df['Close'], window=12).ema_indicator()
            df['EMA_26'] = ta.trend.EMAIndicator(close=df['Close'], window=26).ema_indicator()
            
            # MACD
            macd = ta.trend.MACD(close=df['Close'])
            df['MACD'] = macd.macd()
            df['MACD_Signal'] = macd.macd_signal()
            df['MACD_Histogram'] = macd.macd_diff()
            
            # Bollinger Bands
            bollinger = ta.volatility.BollingerBands(close=df['Close'])
            df['BB_Upper'] = bollinger.bollinger_hband()
            df['BB_Lower'] = bollinger.bollinger_lband()
            df['BB_Middle'] = bollinger.bollinger_mavg()
            
            # Volume indicators
            df['Volume_SMA'] = df['Volume'].rolling(window=20).mean()
            
            # Price trends
            df['Price_Change'] = df['Close'].pct_change()
            df['Trend_5d'] = df['Close'].rolling(window=5).mean()
            df['Trend_20d'] = df['Close'].rolling(window=20).mean()
            
        except Exception as e:
            st.warning(f"Some indicators couldn't be calculated: {e}")
        
        return df
    
    def detect_candlestick_patterns(self, df):
        """Detect various candlestick patterns"""
        patterns = {
            'hammer': [],
            'bullish_engulfing': [],
            'morning_star': [],
            'shooting_star': [],
            'bearish_engulfing': [],
            'hanging_man': []
        }
        
        for i in range(2, len(df)):
            try:
                # Hammer pattern
                if self._is_hammer(df, i):
                    patterns['hammer'].append(i)
                
                # Bullish Engulfing
                if self._is_bullish_engulfing(df, i):
                    patterns['bullish_engulfing'].append(i)
                
                # Morning Star
                if self._is_morning_star(df, i):
                    patterns['morning_star'].append(i)
                
                # Shooting Star
                if self._is_shooting_star(df, i):
                    patterns['shooting_star'].append(i)
                
                # Bearish Engulfing
                if self._is_bearish_engulfing(df, i):
                    patterns['bearish_engulfing'].append(i)
                
                # Hanging Man
                if self._is_hanging_man(df, i):
                    patterns['hanging_man'].append(i)
            except:
                continue
        
        return patterns
    
    def _is_hammer(self, df, i):
        """Bullish: Small body at top, long lower shadow"""
        body = abs(df['Close'].iloc[i] - df['Open'].iloc[i])
        high_low_range = df['High'].iloc[i] - df['Low'].iloc[i]
        
        if high_low_range == 0:
            return False
            
        body_ratio = body / high_low_range
        lower_shadow = min(df['Open'].iloc[i], df['Close'].iloc[i]) - df['Low'].iloc[i]
        upper_shadow = df['High'].iloc[i] - max(df['Open'].iloc[i], df['Close'].iloc[i])
        
        return (body_ratio < 0.3 and 
                lower_shadow > 2 * body and 
                upper_shadow < body * 0.1)
    
    def _is_bullish_engulfing(self, df, i):
        """Bullish: Green candle engulfs previous red candle"""
        if i < 1:
            return False
            
        prev_open, prev_close = df['Open'].iloc[i-1], df['Close'].iloc[i-1]
        curr_open, curr_close = df['Open'].iloc[i], df['Close'].iloc[i]
        
        return (prev_close < prev_open and  # Previous red
                curr_close > curr_open and  # Current green
                curr_open < prev_close and  # Engulfing
                curr_close > prev_open)
    
    def _is_morning_star(self, df, i):
        """Bullish: Red candle -> Small body -> Green candle"""
        if i < 2:
            return False
            
        first_red = df['Close'].iloc[i-2] < df['Open'].iloc[i-2]
        third_green = df['Close'].iloc[i] > df['Open'].iloc[i]
        
        # Check if middle candle has small body
        middle_body = abs(df['Close'].iloc[i-1] - df['Open'].iloc[i-1])
        avg_body = (abs(df['Close'].iloc[i-2] - df['Open'].iloc[i-2]) + 
                   abs(df['Close'].iloc[i] - df['Open'].iloc[i])) / 2
        
        small_body = middle_body < avg_body * 0.3
        
        return first_red and small_body and third_green
    
    def _is_shooting_star(self, df, i):
        """Bearish: Small body at bottom, long upper shadow"""
        body = abs(df['Close'].iloc[i] - df['Open'].iloc[i])
        high_low_range = df['High'].iloc[i] - df['Low'].iloc[i]
        
        if high_low_range == 0:
            return False
            
        body_ratio = body / high_low_range
        upper_shadow = df['High'].iloc[i] - max(df['Open'].iloc[i], df['Close'].iloc[i])
        lower_shadow = min(df['Open'].iloc[i], df['Close'].iloc[i]) - df['Low'].iloc[i]
        
        return (body_ratio < 0.3 and 
                upper_shadow > 2 * body and 
                lower_shadow < body * 0.1)
    
    def _is_bearish_engulfing(self, df, i):
        """Bearish: Red candle engulfs previous green candle"""
        if i < 1:
            return False
            
        prev_open, prev_close = df['Open'].iloc[i-1], df['Close'].iloc[i-1]
        curr_open, curr_close = df['Open'].iloc[i], df['Close'].iloc[i]
        
        return (prev_close > prev_open and  # Previous green
                curr_close < curr_open and  # Current red
                curr_open > prev_close and  # Engulfing
                curr_close < prev_open)
    
    def _is_hanging_man(self, df, i):
        """Bearish: Like hammer but appears after uptrend"""
        if i < 10:
            return False
            
        # Check if in uptrend (price above 10-period SMA)
        sma_10 = df['Close'].rolling(window=10).mean().iloc[i]
        uptrend = df['Close'].iloc[i] > sma_10
        
        hammer_pattern = self._is_hammer(df, i)
        
        return uptrend and hammer_pattern

# ================================
# AGENTIC LAYER - Signal Generation
# ================================

class AnalystAgent:
    """Basic analyst agent for signal generation and explanation"""
    
    def generate_signals(self, df, patterns):
        """Generate trading signals with confidence scores"""
        signals = []
        
        for i in range(len(df)):
            if pd.isna(df['RSI'].iloc[i]) if 'RSI' in df.columns else True:
                continue
                
            signal_data = self._analyze_signal(df, patterns, i)
            if signal_data:
                signals.append(signal_data)
        
        return pd.DataFrame(signals)
    
    def _analyze_signal(self, df, patterns, i):
        """Analyze and generate signal for specific index"""
        rsi = df['RSI'].iloc[i] if 'RSI' in df.columns else 50
        close = df['Close'].iloc[i]
        sma_20 = df['SMA_20'].iloc[i] if 'SMA_20' in df.columns else close
        sma_50 = df['SMA_50'].iloc[i] if 'SMA_50' in df.columns else close
        
        signal = "HOLD"
        confidence = 0
        reasons = []
        pattern_detected = "None"
        
        # Bullish pattern analysis
        bullish_signals = self._check_bullish_patterns(patterns, i, rsi)
        if bullish_signals:
            signal, confidence, reasons, pattern_detected = bullish_signals
        
        # Bearish pattern analysis
        if signal == "HOLD":
            bearish_signals = self._check_bearish_patterns(patterns, i, rsi)
            if bearish_signals:
                signal, confidence, reasons, pattern_detected = bearish_signals
        
        # RSI-based signals when no pattern
        if signal == "HOLD":
            rsi_signal = self._check_rsi_signals(rsi)
            if rsi_signal:
                signal, confidence, reasons = rsi_signal
        
        # Trend confirmation
        if signal != "HOLD":
            trend_boost = self._check_trend_confirmation(df, i, signal)
            confidence += trend_boost
            if trend_boost > 0:
                reasons.append("Trend confirmation")
        
        # Volume confirmation
        volume_boost = self._check_volume_confirmation(df, i)
        confidence += volume_boost
        if volume_boost > 0:
            reasons.append("Volume confirmation")
        
        confidence = min(max(confidence, 0), 95)  # Cap between 0-95%
        
        if signal != "HOLD" and confidence >= 50:  # Minimum confidence threshold
            return {
                'Date': df.index[i],
                'Close': close,
                'Pattern': pattern_detected,
                'RSI': rsi,
                'SMA_20': sma_20,
                'SMA_50': sma_50,
                'Signal': signal,
                'Confidence': confidence,
                'Reason': ' | '.join(reasons)
            }
        
        return None
    
    def _check_bullish_patterns(self, patterns, i, rsi):
        """Check for bullish candlestick patterns"""
        # Hammer
        if i in patterns['hammer']:
            if rsi < 30:
                return "BUY", 85, ["Hammer pattern", "Oversold RSI"], "Hammer"
            elif rsi < 40:
                return "BUY", 70, ["Hammer pattern", "Low RSI"], "Hammer"
            else:
                return "BUY", 60, ["Hammer pattern"], "Hammer"
        
        # Bullish Engulfing
        if i in patterns['bullish_engulfing']:
            if rsi < 30:
                return "BUY", 90, ["Bullish Engulfing", "Oversold RSI"], "Bullish Engulfing"
            elif rsi < 40:
                return "BUY", 75, ["Bullish Engulfing", "Low RSI"], "Bullish Engulfing"
            else:
                return "BUY", 65, ["Bullish Engulfing"], "Bullish Engulfing"
        
        # Morning Star
        if i in patterns['morning_star']:
            if rsi < 35:
                return "BUY", 88, ["Morning Star", "Oversold RSI"], "Morning Star"
            else:
                return "BUY", 72, ["Morning Star"], "Morning Star"
        
        return None
    
    def _check_bearish_patterns(self, patterns, i, rsi):
        """Check for bearish candlestick patterns"""
        # Shooting Star
        if i in patterns['shooting_star']:
            if rsi > 70:
                return "SELL", 85, ["Shooting Star", "Overbought RSI"], "Shooting Star"
            elif rsi > 60:
                return "SELL", 70, ["Shooting Star", "High RSI"], "Shooting Star"
            else:
                return "SELL", 60, ["Shooting Star"], "Shooting Star"
        
        # Bearish Engulfing
        if i in patterns['bearish_engulfing']:
            if rsi > 70:
                return "SELL", 90, ["Bearish Engulfing", "Overbought RSI"], "Bearish Engulfing"
            elif rsi > 60:
                return "SELL", 75, ["Bearish Engulfing", "High RSI"], "Bearish Engulfing"
            else:
                return "SELL", 65, ["Bearish Engulfing"], "Bearish Engulfing"
        
        # Hanging Man
        if i in patterns['hanging_man']:
            if rsi > 65:
                return "SELL", 80, ["Hanging Man", "High RSI"], "Hanging Man"
            else:
                return "SELL", 68, ["Hanging Man"], "Hanging Man"
        
        return None
    
    def _check_rsi_signals(self, rsi):
        """Generate signals based purely on RSI"""
        if rsi < 30:
            return "BUY", 55, ["Oversold RSI < 30"]
        elif rsi > 70:
            return "SELL", 55, ["Overbought RSI > 70"]
        return None
    
    def _check_trend_confirmation(self, df, i, signal):
        """Check if trend confirms the signal"""
        if i < 20 or 'SMA_20' not in df.columns or 'SMA_50' not in df.columns:
            return 0
        
        sma_20 = df['SMA_20'].iloc[i]
        sma_50 = df['SMA_50'].iloc[i]
        close = df['Close'].iloc[i]
        
        if signal == "BUY":
            if close > sma_20 > sma_50:
                return 10
            elif close > sma_20:
                return 5
        elif signal == "SELL":
            if close < sma_20 < sma_50:
                return 10
            elif close < sma_20:
                return 5
        
        return 0
    
    def _check_volume_confirmation(self, df, i):
        """Check volume confirmation for signals"""
        if i < 20 or 'Volume_SMA' not in df.columns or pd.isna(df['Volume_SMA'].iloc[i]):
            return 0
        
        current_volume = df['Volume'].iloc[i]
        avg_volume = df['Volume_SMA'].iloc[i]
        
        if current_volume > avg_volume * 1.2:  # 20% above average
            return 5
        
        return 0

# ================================
# MAIN APPLICATION
# ================================

class TradingSignalApp:
    """Main application class"""
    
    def __init__(self):
        self.data_ops = DataOpsLayer()
        self.env_layer = EnvironmentLayer()
        self.analyst_agent = AnalystAgent()
    
    def run(self):
        """Run the Streamlit application"""
        st.title("🚀 AI Trading Signal Generator")
        st.markdown("**Multi-Market Analysis: US Stocks • Indian Stocks • Cryptocurrency**")
        
        # Sidebar configuration
        self._setup_sidebar()
        
        # Main application logic
        self._run_analysis()
    
    def _setup_sidebar(self):
        """Setup sidebar controls"""
        st.sidebar.header("⚙️ Market Configuration")
        
        # Market type selection
        market_type = st.sidebar.selectbox(
            "Select Market Type",
            options=['US Stocks', 'Indian Stocks', 'Cryptocurrency'],
            index=0
        )
        
        # Symbol input with smart suggestions
        if market_type == 'Indian Stocks':
            popular_indian = ['RELIANCE', 'TCS', 'INFY', 'HDFCBANK', 'ICICIBANK', 'SBIN', 'ITC']
            symbol = st.sidebar.selectbox("Select Stock", options=popular_indian, index=0)
        elif market_type == 'US Stocks':
            popular_us = ['AAPL', 'TSLA', 'MSFT', 'GOOGL', 'AMZN', 'META', 'NVDA']
            symbol = st.sidebar.selectbox("Select Stock", options=popular_us, index=0)
        else:  # Cryptocurrency
            popular_crypto = ['BTC', 'ETH', 'ADA', 'XRP', 'DOT', 'DOGE', 'SOL']
            symbol = st.sidebar.selectbox("Select Cryptocurrency", options=popular_crypto, index=0)
        
        # Analysis parameters
        period = st.sidebar.selectbox("Historical Period", options=["1mo", "3mo", "6mo", "1y", "2y"], index=2)
        interval = st.sidebar.selectbox("Data Interval", options=["1d", "1wk"], index=0)
        
        # Signal filters
        st.sidebar.markdown("---")
        st.sidebar.header("📊 Signal Filters")
        min_confidence = st.sidebar.slider("Minimum Confidence %", 0, 100, 60)
        signal_types = st.sidebar.multiselect("Show Signals", options=["BUY", "SELL"], default=["BUY", "SELL"])
        
        # Store in session state
        st.session_state.market_config = {
            'market_type': market_type,
            'symbol': symbol,
            'period': period,
            'interval': interval,
            'min_confidence': min_confidence,
            'signal_types': signal_types
        }
        
        # Analysis button
        if st.sidebar.button("🔄 Fetch & Analyze", type="primary", use_container_width=True):
            st.session_state.analyze = True
            
        # API information
        st.sidebar.markdown("---")
        st.sidebar.info("""
        **Data Sources:**
        - Alpha Vantage (Primary)
        - Financial Modeling Prep
        - Realistic Sample Data
        """)
    
    def _run_analysis(self):
        """Run the main analysis pipeline"""
        if not hasattr(st.session_state, 'analyze') or not st.session_state.analyze:
            self._show_welcome()
            return
        
        config = st.session_state.market_config
        
        # Fetch data
        with st.spinner(f"📥 Fetching {config['market_type']} data for {config['symbol']}..."):
            df = self.data_ops.fetch_data(
                config['symbol'],
                config['market_type'],
                config['period'],
                config['interval']
            )
            
            if df is None or df.empty:
                st.error("❌ No data available. Please try again.")
                return
        
        # Calculate indicators
        with st.spinner("🔬 Calculating technical indicators..."):
            df = self.env_layer.calculate_technical_indicators(df)
        
        # Detect patterns
        with st.spinner("🎯 Detecting candlestick patterns..."):
            patterns = self.env_layer.detect_candlestick_patterns(df)
        
        # Generate signals
        with st.spinner("🤖 Generating trading signals..."):
            signals_df = self.analyst_agent.generate_signals(df, patterns)
        
        # Filter signals
        if not signals_df.empty:
            signals_df = signals_df[signals_df['Confidence'] >= config['min_confidence']]
            if config['signal_types']:
                signals_df = signals_df[signals_df['Signal'].isin(config['signal_types'])]
        
        # Display results
        self._display_results(df, signals_df, config)
    
    def _show_welcome(self):
        """Show welcome message and instructions"""
        st.info("👈 Configure your analysis in the sidebar and click 'Fetch & Analyze' to start!")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.subheader("📈 Supported Markets")
            st.markdown("""
            - **US Stocks**: AAPL, TSLA, MSFT
            - **Indian Stocks**: RELIANCE, TCS, INFY
            - **Cryptocurrency**: BTC, ETH, ADA
            """)
        
        with col2:
            st.subheader("🎯 Patterns Detected")
            st.markdown("""
            **Bullish:**
            - Hammer
            - Bullish Engulfing  
            - Morning Star
            
            **Bearish:**
            - Shooting Star
            - Bearish Engulfing
            - Hanging Man
            """)
        
        with col3:
            st.subheader("📊 Technical Indicators")
            st.markdown("""
            - RSI (Relative Strength Index)
            - Moving Averages
            - MACD
            - Bollinger Bands
            - Volume Analysis
            """)
        
        st.success("✅ **Ready to analyze!** The app uses multiple data sources including realistic sample data for seamless operation.")
    
    def _display_results(self, df, signals_df, config):
        """Display analysis results"""
        # Key metrics
        self._display_metrics(signals_df, df)
        
        # Latest signal
        self._display_latest_signal(signals_df)
        
        # Charts
        self._display_charts(df, signals_df, config)
        
        # Signals table
        self._display_signals_table(signals_df, config)
        
        # Footer
        self._display_footer()
    
    def _display_metrics(self, signals_df, df):
        """Display key metrics"""
        st.markdown("---")
        st.subheader("📊 Analysis Summary")
        
        col1, col2, col3, col4, col5 = st.columns(5)
        
        with col1:
            total_signals = len(signals_df) if not signals_df.empty else 0
            st.metric("Total Signals", total_signals)
        
        with col2:
            buy_signals = len(signals_df[signals_df['Signal'] == 'BUY']) if not signals_df.empty else 0
            st.metric("BUY Signals", buy_signals, delta=f"{buy_signals}" if buy_signals > 0 else None)
        
        with col3:
            sell_signals = len(signals_df[signals_df['Signal'] == 'SELL']) if not signals_df.empty else 0
            st.metric("SELL Signals", sell_signals, delta=f"-{sell_signals}" if sell_signals > 0 else None)
        
        with col4:
            avg_confidence = signals_df['Confidence'].mean() if not signals_df.empty else 0
            st.metric("Avg Confidence", f"{avg_confidence:.1f}%")
        
        with col5:
            current_rsi = df['RSI'].iloc[-1] if not df.empty and 'RSI' in df.columns and not pd.isna(df['RSI'].iloc[-1]) else 0
            rsi_status = "Oversold" if current_rsi < 30 else "Overbought" if current_rsi > 70 else "Neutral"
            st.metric("Current RSI", f"{current_rsi:.1f}", rsi_status)
    
    def _display_latest_signal(self, signals_df):
        """Display the latest trading signal"""
        st.markdown("---")
        st.subheader("🎯 Latest Signal")
        
        if not signals_df.empty:
            latest = signals_df.iloc[-1]
            
            col1, col2, col3 = st.columns(3)
            
            with col1:
                signal_color = "🟢" if latest['Signal'] == "BUY" else "🔴"
                st.markdown(f"### {signal_color} {latest['Signal']}")
                st.markdown(f"**Pattern:** {latest['Pattern']}")
                st.markdown(f"**Date:** {latest['Date'].strftime('%Y-%m-%d')}")
            
            with col2:
                st.markdown(f"**Confidence:** {latest['Confidence']}%")
                st.markdown(f"**Close Price:** ${latest['Close']:.2f}")
                st.markdown(f"**RSI:** {latest['RSI']:.1f}")
            
            with col3:
                st.markdown("**Reasons:**")
                st.info(latest['Reason'])
        else:
            st.info("📊 No significant signals detected with current filters")
    
    def _display_charts(self, df, signals_df, config):
        """Display interactive charts"""
        st.markdown("---")
        st.subheader("📈 Technical Analysis Chart")
        
        # Create subplots
        fig = make_subplots(
            rows=3, cols=1,
            shared_xaxes=True,
            vertical_spacing=0.05,
            row_heights=[0.6, 0.2, 0.2],
            subplot_titles=(
                f'{config["symbol"]} Price & Signals', 
                'RSI', 
                'Volume'
            )
        )
        
        # Candlestick chart
        fig.add_trace(
            go.Candlestick(
                x=df.index,
                open=df['Open'],
                high=df['High'],
                low=df['Low'],
                close=df['Close'],
                name='OHLC'
            ),
            row=1, col=1
        )
        
        # Moving averages
        if 'SMA_20' in df.columns:
            fig.add_trace(
                go.Scatter(x=df.index, y=df['SMA_20'], mode='lines', name='SMA 20', 
                          line=dict(color='orange', width=1)),
                row=1, col=1
            )
        if 'SMA_50' in df.columns:
            fig.add_trace(
                go.Scatter(x=df.index, y=df['SMA_50'], mode='lines', name='SMA 50', 
                          line=dict(color='blue', width=1)),
                row=1, col=1
            )
        
        # Add signal markers
        if not signals_df.empty:
            buy_signals = signals_df[signals_df['Signal'] == 'BUY']
            sell_signals = signals_df[signals_df['Signal'] == 'SELL']
            
            if not buy_signals.empty:
                fig.add_trace(
                    go.Scatter(
                        x=buy_signals['Date'],
                        y=buy_signals['Close'],
                        mode='markers',
                        name='BUY',
                        marker=dict(symbol='triangle-up', size=12, color='green', line=dict(width=2, color='darkgreen')),
                        text=buy_signals['Pattern']
                    ),
                    row=1, col=1
                )
            
            if not sell_signals.empty:
                fig.add_trace(
                    go.Scatter(
                        x=sell_signals['Date'],
                        y=sell_signals['Close'],
                        mode='markers',
                        name='SELL',
                        marker=dict(symbol='triangle-down', size=12, color='red', line=dict(width=2, color='darkred')),
                        text=sell_signals['Pattern']
                    ),
                    row=1, col=1
                )
        
        # RSI
        if 'RSI' in df.columns:
            fig.add_trace(
                go.Scatter(x=df.index, y=df['RSI'], mode='lines', name='RSI', 
                          line=dict(color='purple', width=2)),
                row=2, col=1
            )
            fig.add_hline(y=70, line_dash="dash", line_color="red", row=2, col=1)
            fig.add_hline(y=30, line_dash="dash", line_color="green", row=2, col=1)
        
        # Volume
        colors = ['red' if row['Open'] > row['Close'] else 'green' for _, row in df.iterrows()]
        fig.add_trace(
            go.Bar(x=df.index, y=df['Volume'], name='Volume', marker_color=colors),
            row=3, col=1
        )
        
        fig.update_layout(
            height=800,
            showlegend=True,
            xaxis_rangeslider_visible=False,
            hovermode='x unified'
        )
        
        st.plotly_chart(fig, use_container_width=True)
    
    def _display_signals_table(self, signals_df, config):
        """Display signals table"""
        st.markdown("---")
        st.subheader("📋 Signal History")
        
        if not signals_df.empty:
            # Format dataframe for display
            display_df = signals_df.copy()
            display_df['Date'] = display_df['Date'].dt.strftime('%Y-%m-%d')
            display_df['Close'] = display_df['Close'].apply(lambda x: f"${x:.2f}")
            display_df['RSI'] = display_df['RSI'].apply(lambda x: f"{x:.1f}")
            display_df['Confidence'] = display_df['Confidence'].apply(lambda x: f"{x}%")
            
            st.dataframe(
                display_df[['Date', 'Signal', 'Pattern', 'Close', 'RSI', 'Confidence', 'Reason']],
                use_container_width=True,
                hide_index=True
            )
        else:
            st.info("No trading signals found with current filter settings")
    
    def _display_footer(self):
        """Display application footer"""
        st.markdown("---")
        st.caption("""
        ⚠️ **Disclaimer:** This tool is for educational and research purposes only. 
        Not financial advice. Always conduct your own research.
        """)

# ================================
# RUN APPLICATION
# ================================

if __name__ == "__main__":
    app = TradingSignalApp()
    app.run()