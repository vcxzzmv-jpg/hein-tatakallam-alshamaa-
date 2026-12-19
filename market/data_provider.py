
# -*- coding: utf-8 -*-

import yfinance as yf
import pandas as pd


TIMEFRAMES = {
    "يومي": ("1d", "2y"),
    "أسبوعي": ("1wk", "5y"),
    "شهري": ("1mo", "10y"),
    "ساعة": ("1h", "730d"),
    "30 دقيقة": ("30m", "60d"),
    "15 دقيقة": ("15m", "60d"),
    "5 دقائق": ("5m", "60d"),
}


def normalize_symbol(symbol):
    symbol = str(symbol).strip().upper()

    if not symbol:
        raise ValueError("أدخل رمز السهم")

    if not symbol.endswith(".CA"):
        symbol += ".CA"

    return symbol


def get_market_data(symbol, timeframe="يومي"):
    if timeframe not in TIMEFRAMES:
        return None, "الإطار الزمني غير مدعوم حاليًا"

    interval, period = TIMEFRAMES[timeframe]
    ticker = normalize_symbol(symbol)

    try:
        data = yf.download(
            ticker,
            period=period,
            interval=interval,
            auto_adjust=False,
            progress=False,
            threads=False
        )

        if data is None or data.empty:
            return None, (
                "لم تصل بيانات لهذا السهم من المزود الحالي. "
                "قد لا يكون الرمز مدعومًا أو قد تكون البيانات غير متاحة."
            )

        # معالجة الأعمدة متعددة المستويات
        if isinstance(data.columns, pd.MultiIndex):
            data.columns = data.columns.get_level_values(0)

        required = [
            "Open", "High", "Low", "Close", "Volume"
        ]

        missing = [
            col for col in required
            if col not in data.columns
        ]

        if missing:
            return None, "البيانات المستلمة لا تحتوي على جميع الأعمدة المطلوبة"

        data = data[required].copy()

        for col in required:
            data[col] = pd.to_numeric(
                data[col], errors="coerce"
            )

        data = data.dropna(subset=required)

        if data.empty:
            return None, "لا توجد شموع صالحة للتحليل"

        data.index = pd.to_datetime(data.index)

        return data, None

    except Exception as error:
        return None, f"تعذر جلب البيانات: {str(error)}"
get_market_data(symbol, timeframe="يومي")
