
# -*- coding: utf-8 -*-

from datetime import datetime, timezone


def evaluate_alert(
    symbol,
    timeframe,
    analysis,
    min_score=70,
    require_rsi=True,
    require_macd=True,
    require_no_conflict=True
):
    """
    تقييم شروط التنبيه بعد إغلاق الشمعة.
    لا يعتبر هذا المحرك إشارة تداول مضمونة.
    """

    if not analysis or "score" not in analysis:
        return {
            "triggered": False,
            "level": "لا توجد بيانات",
            "reasons": ["نتائج التحليل غير مكتملة"]
        }

    reasons = []
    conflicts = analysis.get("conflicts", [])

    score_ok = analysis["score"] >= min_score

    rsi_ok = (
        analysis.get("rsi") is not None
        and analysis["rsi"] >= 50
    )

    macd_ok = analysis.get("macd") is not None and (
        analysis["macd"] > 0
    )

    conflict_ok = not conflicts

    if not score_ok:
        reasons.append("درجة القوة أقل من الحد المحدد")

    if require_rsi and not rsi_ok:
        reasons.append("شرط RSI غير مكتمل")

    if require_macd and not macd_ok:
        reasons.append("شرط MACD غير مكتمل")

    if require_no_conflict and not conflict_ok:
        reasons.append("يوجد تعارض بين التحليلات")

    complete = (
        score_ok
        and (rsi_ok or not require_rsi)
        and (macd_ok or not require_macd)
        and (conflict_ok or not require_no_conflict)
    )

    if complete:
        level = "اكتمال جميع الشروط"
    elif analysis["score"] >= min_score:
        level = "إشارة قوية قيد التحقق"
    else:
        level = "مراقبة"

    return {
        "triggered": complete,
        "level": level,
        "symbol": symbol,
        "timeframe": timeframe,
        "score": analysis["score"],
        "reasons": reasons,
        "conflicts": conflicts,
        "created_at": datetime.now(
            timezone.utc
        ).isoformat()
    }
