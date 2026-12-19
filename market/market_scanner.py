
# -*- coding: utf-8 -*-

from market.data_provider import get_market_data
from market.egyptian_stocks import EGX_STOCKS
from engine import analyze_market


def scan_market(timeframe="يومي"):
    results = []

    for symbol, name in EGX_STOCKS.items():
        data, error = get_market_data(symbol, timeframe)

        if error or data is None:
            results.append({
                "الرمز": symbol,
                "الشركة": name,
                "الحالة": "تعذر جلب البيانات",
                "القوة": 0,
                "RSI": None,
                "السعر": None,
                "السبب": error or "لا توجد بيانات"
            })
            continue

        analysis = analyze_market(data)

        if "error" in analysis:
            results.append({
                "الرمز": symbol,
                "الشركة": name,
                "الحالة": "بيانات غير كافية",
                "القوة": 0,
                "RSI": None,
                "السعر": None,
                "السبب": analysis["error"]
            })
            continue

        results.append({
            "الرمز": symbol,
            "الشركة": name,
            "الحالة": analysis["state"],
            "القوة": analysis["score"],
            "RSI": analysis["rsi"],
            "السعر": analysis["close"],
            "السبب": " — ".join(analysis["reasons"])
        })

    return sorted(
        results,
        key=lambda item: item["القوة"],
        reverse=True
    )
