
# -*- coding: utf-8 -*-
"""
محرك توافق الأطر الزمنية
منصة حين تتكلم الشمعة
"""

import pandas as pd
from engine import analyze_market


TIMEFRAMES = {
    "شهري": "1mo",
    "أسبوعي": "1wk",
    "يومي": "1d",
    "4 ساعات": "4h",
    "ساعة": "1h",
    "30 دقيقة": "30m",
    "15 دقيقة": "15m",
}


def analyze_timeframe(data):
    if data is None or len(data) < 30:
        return {
            "status": "بيانات غير كافية",
            "score": 0,
            "trend": "غير محدد",
            "reasons": []
        }

    try:
        result = analyze_market(data)

        score = float(result.get("score", 0))
        score = max(0, min(100, score))

        if score >= 65:
            trend = "صاعد"
        elif score <= 35:
            trend = "هابط"
        else:
            trend = "محايد"

        return {
            "status": "تم التحليل",
            "score": round(score, 2),
            "trend": trend,
            "reasons": result.get("reasons", [])
        }

    except Exception as error:
        return {
            "status": "تعذر التحليل",
            "score": 0,
            "trend": "غير محدد",
            "reasons": [str(error)]
        }


def analyze_multiple_timeframes(data_by_timeframe):
    results = {}

    for timeframe, data in data_by_timeframe.items():
        results[timeframe] = analyze_timeframe(data)

    valid = [
        item for item in results.values()
        if item["status"] == "تم التحليل"
    ]

    if not valid:
        return {
            "timeframes": results,
            "overall_score": 0,
            "agreement": "بيانات غير كافية",
            "summary": "لا توجد بيانات كافية للحكم."
        }

    average_score = sum(
        item["score"] for item in valid
    ) / len(valid)

    bullish = sum(
        1 for item in valid
        if item["trend"] == "صاعد"
    )

    bearish = sum(
        1 for item in valid
        if item["trend"] == "هابط"
    )

    neutral = sum(
        1 for item in valid
        if item["trend"] == "محايد"
    )

    if bullish > bearish and bullish > neutral:
        agreement = "توافق صاعد"
        summary = "أغلب الأطر الزمنية تميل للصعود."
    elif bearish > bullish and bearish > neutral:
        agreement = "توافق هابط"
        summary = "أغلب الأطر الزمنية تميل للهبوط."
    else:
        agreement = "تعارض أو حياد"
        summary = "الاتجاهات غير متوافقة بشكل واضح."

    return {
        "timeframes": results,
        "overall_score": round(average_score, 2),
        "agreement": agreement,
        "summary": summary,
        "bullish_count": bullish,
        "bearish_count": bearish,
        "neutral_count": neutral,
        "analyzed_count": len(valid)
    }
