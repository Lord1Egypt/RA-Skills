#!/usr/bin/env python3
"""
Vexora AI - Multi-Timeframe Stock, Crypto & Forex Technical Scanner (EMP-16)
Pure Python 3 implementation using strictly standard libraries (math, statistics, json, sys).
Calculates EMA, RSI-14, MACD, Bollinger Bands, and Support/Resistance breakouts.
Includes a built-in synthetic self-test generating a clean JSON scan report.
Zero-cost, zero-dependency policy compliant.
"""

import sys
import json
import math
import statistics
from typing import List, Dict, Any, Tuple, Optional


def calculate_ema(prices: List[float], period: int) -> List[float]:
    """Calculate Exponential Moving Average (EMA) for a given period."""
    if not prices:
        return []
    
    ema = []
    multiplier = 2.0 / (period + 1)
    
    # Simple Moving Average for the first period seed
    if len(prices) >= period:
        initial_sma = sum(prices[:period]) / period
        ema.extend([None] * (period - 1))
        ema.append(initial_sma)
        prev_ema = initial_sma
        
        for price in prices[period:]:
            current_ema = (price - prev_ema) * multiplier + prev_ema
            ema.append(current_ema)
            prev_ema = current_ema
    else:
        # If not enough data, fall back to progressive SMA filling
        for i in range(len(prices)):
            sub = prices[:i+1]
            ema.append(sum(sub) / len(sub))
            
    return ema


def calculate_rsi(prices: List[float], period: int = 14) -> List[float]:
    """Calculate Relative Strength Index (RSI-14) using Wilder's smoothing technique."""
    if len(prices) < period + 1:
        return [None] * len(prices)
        
    rsi = [None] * period
    gains = []
    losses = []
    
    # Calculate initial average gain/loss
    for i in range(1, period + 1):
        change = prices[i] - prices[i-1]
        gains.append(max(0.0, change))
        losses.append(max(0.0, -change))
        
    avg_gain = sum(gains) / period
    avg_loss = sum(losses) / period
    
    if avg_loss == 0:
        rsi.append(100.0)
    else:
        rs = avg_gain / avg_loss
        rsi.append(100.0 - (100.0 / (1.0 + rs)))
        
    # Subsequent values using Wilder's smoothing
    for i in range(period + 1, len(prices)):
        change = prices[i] - prices[i-1]
        gain = max(0.0, change)
        loss = max(0.0, -change)
        
        avg_gain = (avg_gain * (period - 1) + gain) / period
        avg_loss = (avg_loss * (period - 1) + loss) / period
        
        if avg_loss == 0:
            rsi.append(100.0)
        else:
            rs = avg_gain / avg_loss
            rsi.append(100.0 - (100.0 / (1.0 + rs)))
            
    return rsi


def calculate_macd(prices: List[float], fast_period: int = 12, slow_period: int = 26, signal_period: int = 9) -> Dict[str, List[Optional[float]]]:
    """Calculate MACD Line, Signal Line, and MACD Histogram."""
    fast_ema = calculate_ema(prices, fast_period)
    slow_ema = calculate_ema(prices, slow_period)
    
    macd_line = []
    for f, s in zip(fast_ema, slow_ema):
        if f is not None and s is not None:
            macd_line.append(f - s)
        else:
            macd_line.append(None)
            
    # Filter out initial None values for signal calculation
    valid_macd = [m for m in macd_line if m is not None]
    valid_signal = calculate_ema(valid_macd, signal_period)
    
    # Re-align signal line with original length
    none_count = len(macd_line) - len(valid_macd)
    signal_line = [None] * none_count + valid_signal
    
    histogram = []
    for m, sig in zip(macd_line, signal_line):
        if m is not None and sig is not None:
            histogram.append(m - sig)
        else:
            histogram.append(None)
            
    return {
        "macd_line": macd_line,
        "signal_line": signal_line,
        "histogram": histogram
    }


def calculate_bollinger_bands(prices: List[float], period: int = 20, num_std_dev: float = 2.0) -> Dict[str, List[Optional[float]]]:
    """Calculate Bollinger Bands (Middle, Upper, Lower)."""
    middle_band = []
    upper_band = []
    lower_band = []
    
    for i in range(len(prices)):
        if i < period - 1:
            middle_band.append(None)
            upper_band.append(None)
            lower_band.append(None)
        else:
            window = prices[i - period + 1:i + 1]
            sma = sum(window) / period
            stdev = statistics.stdev(window) if len(window) > 1 else 0.0
            
            middle_band.append(sma)
            upper_band.append(sma + (num_std_dev * stdev))
            lower_band.append(sma - (num_std_dev * stdev))
            
    return {
        "middle": middle_band,
        "upper": upper_band,
        "lower": lower_band
    }


def detect_sr_breakouts(highs: List[float], lows: List[float], closes: List[float], lookback: int = 20) -> Dict[str, Any]:
    """Identify Support and Resistance levels and detect active breakouts."""
    if len(closes) < lookback:
        return {"resistance": None, "support": None, "breakout_status": "Insufficient Data"}
        
    recent_highs = highs[-lookback:-1]
    recent_lows = lows[-lookback:-1]
    
    resistance = max(recent_highs) if recent_highs else closes[-1]
    support = min(recent_lows) if recent_lows else closes[-1]
    
    current_close = closes[-1]
    status = "Rangebound"
    
    if current_close > resistance:
        status = "Bullish Resistance Breakout"
    elif current_close < support:
        status = "Bearish Support Breakdown"
        
    return {
        "resistance_level": round(resistance, 4),
        "support_level": round(support, 4),
        "breakout_status": status,
        "current_price": round(current_close, 4)
    }


def analyze_asset(asset_name: str, ohlcv_data: Dict[str, List[float]]) -> Dict[str, Any]:
    """Execute complete technical screening on multi-timeframe OHLCV data."""
    closes = ohlcv_data.get("close", [])
    highs = ohlcv_data.get("high", [])
    lows = ohlcv_data.get("low", [])
    volumes = ohlcv_data.get("volume", [])
    
    if not closes:
        return {"error": f"No closing price data available for {asset_name}"}
        
    emas = {
        "ema_20": calculate_ema(closes, 20)[-1],
        "ema_50": calculate_ema(closes, 50)[-1],
        "ema_200": calculate_ema(closes, 200)[-1] if len(closes) >= 200 else None
    }
    
    rsi_vals = calculate_rsi(closes, 14)
    current_rsi = rsi_vals[-1] if rsi_vals else None
    
    macd_res = calculate_macd(closes)
    current_macd_hist = macd_res["histogram"][-1] if macd_res["histogram"] else None
    
    bb_res = calculate_bollinger_bands(closes, 20)
    bb_upper = bb_res["upper"][-1] if bb_res["upper"] else None
    bb_lower = bb_res["lower"][-1] if bb_res["lower"] else None
    
    sr_res = detect_sr_breakouts(highs, lows, closes, lookback=20)
    
    # Trend alignment & confluence evaluation
    current_price = closes[-1]
    trend = "Neutral"
    if emas["ema_20"] and emas["ema_50"]:
        if current_price > emas["ema_20"] > emas["ema_50"]:
            trend = "Bullish Alignment"
        elif current_price < emas["ema_20"] < emas["ema_50"]:
            trend = "Bearish Alignment"
            
    # Risk-managed trade setup generation
    setup = {}
    if sr_res["breakout_status"] == "Bullish Resistance Breakout" and trend == "Bullish Alignment":
        setup = {
            "action": "LONG",
            "entry_zone": [round(current_price * 0.995, 4), round(current_price, 4)],
            "stop_loss": round(sr_res["support_level"], 4),
            "take_profit": round(current_price + (current_price - sr_res["support_level"]) * 2.0, 4),
            "risk_reward_ratio": "1:2.0"
        }
    elif sr_res["breakout_status"] == "Bearish Support Breakdown" and trend == "Bearish Alignment":
        setup = {
            "action": "SHORT",
            "entry_zone": [round(current_price, 4), round(current_price * 1.005, 4)],
            "stop_loss": round(sr_res["resistance_level"], 4),
            "take_profit": round(current_price - (sr_res["resistance_level"] - current_price) * 2.0, 4),
            "risk_reward_ratio": "1:2.0"
        }
    else:
        setup = {
            "action": "STAND_ASIDE",
            "reason": "No high-probability breakout or trend alignment detected."
        }

    return {
        "asset": asset_name,
        "indicators": {
            "current_price": round(current_price, 4),
            "ema_20": round(emas["ema_20"], 4) if emas["ema_20"] else None,
            "ema_50": round(emas["ema_50"], 4) if emas["ema_50"] else None,
            "ema_200": round(emas["ema_200"], 4) if emas["ema_200"] else None,
            "rsi_14": round(current_rsi, 2) if current_rsi else None,
            "macd_histogram": round(current_macd_hist, 4) if current_macd_hist else None,
            "bollinger_upper": round(bb_upper, 4) if bb_upper else None,
            "bollinger_lower": round(bb_lower, 4) if bb_lower else None
        },
        "support_resistance": sr_res,
        "trend_bias": trend,
        "trade_setup": setup,
        "disclaimer": "EDUCATIONAL ONLY - NOT FINANCIAL ADVICE. Trading carries substantial risk of loss."
    }


def run_self_test() -> None:
    """Run synthetic multi-asset self-test and output a clean JSON scan report."""
    # Generate synthetic price series for testing
    synthetic_bullish_closes = [100.0 + i * 0.7 + (i % 3) * 0.2 for i in range(50)]
    synthetic_bullish_highs = [c + 1.2 for c in synthetic_bullish_closes]
    synthetic_bullish_lows = [c - 1.0 for c in synthetic_bullish_closes]
    synthetic_bullish_vols = [15000 + i * 120 for i in range(50)]
    
    sample_data = {
        "close": synthetic_bullish_closes,
        "high": synthetic_bullish_highs,
        "low": synthetic_bullish_lows,
        "volume": synthetic_bullish_vols
    }
    
    report = {
        "scanner_version": "1.0.0",
        "engine": "Vexora AI Python Stdlib Technical Engine",
        "scanned_assets": [
            analyze_asset("BTC-USD (Synthetic 1H)", sample_data),
            analyze_asset("AAPL (Synthetic 1D)", sample_data)
        ]
    }
    
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    run_self_test()
