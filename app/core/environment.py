"""
Environment Layer - Feature Engineering & Technical Analysis
Layer 2: Calculates indicators and detects patterns
"""
import pandas as pd
import ta
from typing import Dict, List
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent.parent))

from app.utils.logger import get_logger

logger = get_logger(__name__)

class EnvironmentLayer:
    """Layer 2: Feature engineering and technical analysis"""
    
    def calculate_technical_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate all technical indicators"""
        df = df.copy()
        
        try:
            logger.debug("Calculating technical indicators")
            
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
            
            logger.info("Technical indicators calculated successfully")
            
        except Exception as e:
            logger.error(f"Error calculating indicators: {e}")
            raise
        
        return df
    
    def detect_candlestick_patterns(self, df: pd.DataFrame) -> Dict[str, List[int]]:
        """Detect various candlestick patterns"""
        patterns = {
            'hammer': [],
            'bullish_engulfing': [],
            'morning_star': [],
            'shooting_star': [],
            'bearish_engulfing': [],
            'hanging_man': []
        }
        
        logger.debug("Detecting candlestick patterns")
        
        for i in range(2, len(df)):
            try:
                if self._is_hammer(df, i):
                    patterns['hammer'].append(i)
                
                if self._is_bullish_engulfing(df, i):
                    patterns['bullish_engulfing'].append(i)
                
                if self._is_morning_star(df, i):
                    patterns['morning_star'].append(i)
                
                if self._is_shooting_star(df, i):
                    patterns['shooting_star'].append(i)
                
                if self._is_bearish_engulfing(df, i):
                    patterns['bearish_engulfing'].append(i)
                
                if self._is_hanging_man(df, i):
                    patterns['hanging_man'].append(i)
                    
            except Exception as e:
                logger.debug(f"Error detecting pattern at index {i}: {e}")
                continue
        
        total_patterns = sum(len(v) for v in patterns.values())
        logger.info(f"Detected {total_patterns} candlestick patterns")
        
        return patterns
    
    def _is_hammer(self, df: pd.DataFrame, i: int) -> bool:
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
    
    def _is_bullish_engulfing(self, df: pd.DataFrame, i: int) -> bool:
        """Bullish: Green candle engulfs previous red candle"""
        if i < 1:
            return False
            
        prev_open, prev_close = df['Open'].iloc[i-1], df['Close'].iloc[i-1]
        curr_open, curr_close = df['Open'].iloc[i], df['Close'].iloc[i]
        
        return (prev_close < prev_open and
                curr_close > curr_open and
                curr_open < prev_close and
                curr_close > prev_open)
    
    def _is_morning_star(self, df: pd.DataFrame, i: int) -> bool:
        """Bullish: Red candle -> Small body -> Green candle"""
        if i < 2:
            return False
            
        first_red = df['Close'].iloc[i-2] < df['Open'].iloc[i-2]
        third_green = df['Close'].iloc[i] > df['Open'].iloc[i]
        
        middle_body = abs(df['Close'].iloc[i-1] - df['Open'].iloc[i-1])
        avg_body = (abs(df['Close'].iloc[i-2] - df['Open'].iloc[i-2]) + 
                   abs(df['Close'].iloc[i] - df['Open'].iloc[i])) / 2
        
        small_body = middle_body < avg_body * 0.3
        
        return first_red and small_body and third_green
    
    def _is_shooting_star(self, df: pd.DataFrame, i: int) -> bool:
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
    
    def _is_bearish_engulfing(self, df: pd.DataFrame, i: int) -> bool:
        """Bearish: Red candle engulfs previous green candle"""
        if i < 1:
            return False
            
        prev_open, prev_close = df['Open'].iloc[i-1], df['Close'].iloc[i-1]
        curr_open, curr_close = df['Open'].iloc[i], df['Close'].iloc[i]
        
        return (prev_close > prev_open and
                curr_close < curr_open and
                curr_open > prev_close and
                curr_close < prev_open)
    
    def _is_hanging_man(self, df: pd.DataFrame, i: int) -> bool:
        """Bearish: Like hammer but appears after uptrend"""
        if i < 10:
            return False
            
        sma_10 = df['Close'].rolling(window=10).mean().iloc[i]
        uptrend = df['Close'].iloc[i] > sma_10
        
        hammer_pattern = self._is_hammer(df, i)
        
        return uptrend and hammer_pattern