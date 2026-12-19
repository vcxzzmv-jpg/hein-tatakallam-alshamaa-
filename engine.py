
# -*- coding: utf-8 -*-
import numpy as np
import pandas as pd


def calculate_rsi(series, period=14):
    delta = series.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)

    avg_gain = gain.ewm(
        alpha=1 / period, min_periods=period, adjust=False
    ).mean()

    avg_loss = loss.ewm(
        alpha=1 / period, min_periods=period, adjust=False
    ).mean()

    rs = avg_gain / avg_loss.replace(0, np.nan)
    rsi = 100 - (100 / (1 + rs))

    return rsi.fillna(50)


def analyze_market(df):
    required = {"Open", "High", "Low", "Close", "Volume"}

    if df is None or not required.issubset(df.columns):
        return {"error": "بيانات السوق غير مكتملة"}

    data = df.copy()

    if len(data) < 60:
        return {"error": "نحتاج 60 شمعة على الأقل للتحليل"}

    close = data["Close"]
    volume = data["Volume"]

    data["EMA20"] = close.ewm(span=20, adjust=False).mean()
    data["EMA50"] = close.ewm(span=50, adjust=False).mean()
    data["RSI"] = calculate_rsi(close)

    ema12 = close.ewm(span=12, adjust=False).mean()
    ema26 = close.ewm(span=26, adjust=False).mean()

    data["MACD"] = ema12 - ema26
    data["MACD_SIGNAL"] = data["MACD"].ewm(
        span=9, adjust=False
    ).mean()

    data["AVG_VOLUME"] = volume.rolling(20).mean()

    last = data.iloc[-1]

    score = 0
    reasons = []

    if last["Close"] > last["EMA20"]:
        score += 15
        reasons.append("السعر أعلى متوسط 20")

    if last["EMA20"] > last["EMA50"]:
        score += 15
        reasons.append("متوسط 20 أعلى متوسط 50")

    if last["RSI"] >= 60:
        score += 15
        reasons.append("الزخم إيجابي وفق RSI")

    elif last["RSI"] < 50:
        score -= 10
        reasons.append("RSI يشير إلى ضعف نسبي")

    if last["MACD"] > last["MACD_SIGNAL"]:
        score += 15
        reasons.append("خط MACD أعلى خط الإشارة")

    if (
        pd.notna(last["AVG_VOLUME"])
        and last["AVG_VOLUME"] > 0
        and last["Volume"] >= 2 * last["AVG_VOLUME"]
    ):
        score += 15
        reasons.append("حجم التداول ضعف المتوسط")

    score = max(0, min(100, score))

    if score >= 70:
        state = "قوة توافق صاعدة"
    elif score >= 40:
        state = "حياد أو تعارض"
    else:
        state = "ضعف توافق"

    return {
        "score": score,
        "state": state,
        "rsi": round(float(last["RSI"]), 2),
        "macd": round(float(last["MACD"]), 4),
        "close": round(float(last["Close"]), 4),
        "reasons": reasons,
        "data": data
    }
