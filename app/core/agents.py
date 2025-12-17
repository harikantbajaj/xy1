"""
Agentic Layer - Signal Generation with Analyst Agent
Layer 3: Generates buy/sell signals with explainability
"""
import pandas as pd
from typing import Dict, List, Optional, Tuple
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent.parent))

from app.utils.config import config
from app.utils.logger import get_logger

logger = get_logger(__name__)

class AnalystAgent:
    """Basic analyst agent for signal generation and explanation"""
    
    def __init__(self):
        self.min_confidence = config.MIN_CONFIDENCE_THRESHOLD
        self.rsi_oversold = config.RSI_OVERSOLD
        self.rsi_overbought = config.RSI_OVERBOUGHT
        logger.info("AnalystAgent initialized")
    
    def generate_signals(self, df: pd.DataFrame, patterns: Dict) -> pd.DataFrame:
        """Generate trading signals with confidence scores"""
        logger.info("Generating trading signals")
        signals = []
        
        for i in range(len(df)):
            if pd.isna(df['RSI'].iloc[i]) if 'RSI' in df.columns else True:
                continue
                
            signal_data = self._analyze_signal(df, patterns, i)
            if signal_data:
                signals.append(signal_data)
        
        logger.info(f"Generated {len(signals)} signals")
        return pd.DataFrame(signals)
    
    def _analyze_signal(self, df: pd.DataFrame, patterns: Dict, i: int) -> Optional[Dict]:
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
        
        if signal != "HOLD" and confidence >= self.min_confidence:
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
    
    def _check_bullish_patterns(self, patterns: Dict, i: int, rsi: float) -> Optional[Tuple]:
        """Check for bullish candlestick patterns"""
        # Hammer
        if i in patterns['hammer']:
            if rsi < self.rsi_oversold:
                return "BUY", 85, ["Hammer pattern", "Oversold RSI"], "Hammer"
            elif rsi < 40:
                return "BUY", 70, ["Hammer pattern", "Low RSI"], "Hammer"
            else:
                return "BUY", 60, ["Hammer pattern"], "Hammer"
        
        # Bullish Engulfing
        if i in patterns['bullish_engulfing']:
            if rsi < self.rsi_oversold:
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
    
    def _check_bearish_patterns(self, patterns: Dict, i: int, rsi: float) -> Optional[Tuple]:
        """Check for bearish candlestick patterns"""
        # Shooting Star
        if i in patterns['shooting_star']:
            if rsi > self.rsi_overbought:
                return "SELL", 85, ["Shooting Star", "Overbought RSI"], "Shooting Star"
            elif rsi > 60:
                return "SELL", 70, ["Shooting Star", "High RSI"], "Shooting Star"
            else:
                return "SELL", 60, ["Shooting Star"], "Shooting Star"
        
        # Bearish Engulfing
        if i in patterns['bearish_engulfing']:
            if rsi > self.rsi_overbought:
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
    
    def _check_rsi_signals(self, rsi: float) -> Optional[Tuple]:
        """Generate signals based purely on RSI"""
        if rsi < self.rsi_oversold:
            return "BUY", 55, [f"Oversold RSI < {self.rsi_oversold}"]
        elif rsi > self.rsi_overbought:
            return "SELL", 55, [f"Overbought RSI > {self.rsi_overbought}"]
        return None
    
    def _check_trend_confirmation(self, df: pd.DataFrame, i: int, signal: str) -> float:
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
    
    def _check_volume_confirmation(self, df: pd.DataFrame, i: int) -> float:
        """Check volume confirmation for signals"""
        if i < 20 or 'Volume_SMA' not in df.columns or pd.isna(df['Volume_SMA'].iloc[i]):
            return 0
        
        current_volume = df['Volume'].iloc[i]
        avg_volume = df['Volume_SMA'].iloc[i]
        
        if current_volume > avg_volume * 1.2:  # 20% above average
            return 5
        
        return 0