
# -*- coding: utf-8 -*-

from engine import analyze_market


def central_analysis(data):
    """
    العقل المركزي:
    يستقبل بيانات السوق، ويجمع نتائج التحليل،
    ويحدد حالة التوافق أو التعارض.
    """

    if data is None or len(data) < 60:
        return {
            "status": "بيانات غير كافية",
            "score": 0,
            "decision": "لا توجد نتيجة",
            "conflicts": [],
            "reasons": []
        }

    result = analyze_market(data)

    if "error" in result:
        return {
            "status": "تعذر التحليل",
            "score": 0,
            "decision": result["error"],
            "conflicts": [],
            "reasons": []
        }

    close = data["Close"]
    last = data.iloc[-1]

    conflicts = []
    reasons = list(result["reasons"])

    # فحص اتجاه المتوسطات
    bullish_trend = last["Close"] > last["EMA20"] > last["EMA50"]
    bearish_trend = last["Close"] < last["EMA20"] < last["EMA50"]

    # فحص الزخم
    bullish_momentum = result["rsi"] >= 60
    bearish_momentum = result["rsi"] < 50

    # اكتشاف التعارض
    if bullish_trend and bearish_momentum:
        conflicts.append(
            "الاتجاه صاعد لكن مؤشر RSI يظهر ضعفًا في الزخم"
        )

    if bearish_trend and bullish_momentum:
        conflicts.append(
            "الاتجاه هابط لكن مؤشر RSI يظهر قوة نسبية"
        )

    if bullish_trend and result["macd"] < 0:
        conflicts.append(
            "الاتجاه صاعد لكن MACD لا يزال أسفل خط الصفر"
        )

    if bearish_trend and result["macd"] > 0:
        conflicts.append(
            "الاتجاه هابط لكن MACD أعلى خط الصفر"
        )

    # الحالة النهائية
    if conflicts:
        status = "تعارض يحتاج مراقبة"
        decision = "أصفر"
    elif result["score"] >= 70:
        status = "توافق فني صاعد"
        decision = "أخضر"
    elif result["score"] < 40:
        status = "ضعف فني"
        decision = "أحمر"
    else:
        status = "حالة محايدة"
        decision = "محايد"

    return {
        "status": status,
        "score": result["score"],
        "decision": decision,
        "conflicts": conflicts,
        "reasons": reasons,
        "rsi": result["rsi"],
        "macd": result["macd"],
        "close": result["close"],
        "trend": (
            "صاعد" if bullish_trend
            else "هابط" if bearish_trend
            else "غير محسوم"
        )
    }
