
# -*- coding: utf-8 -*-
"""
إدارة المخاطر ورأس المال
منصة حين تتكلم الشمعة
"""


def calculate_trade_plan(
    capital,
    entry_price,
    stop_loss_percent=2.0,
    target_1_percent=5.0,
    target_2_percent=8.0,
    risk_percent=1.0
):
    """
    حساب خطة تداول افتراضية دون تنفيذ صفقات.
    """

    if capital <= 0 or entry_price <= 0:
        raise ValueError("رأس المال وسعر الدخول يجب أن يكونا أكبر من صفر.")

    if not 0 < stop_loss_percent < 100:
        raise ValueError("نسبة وقف الخسارة غير صحيحة.")

    if risk_percent <= 0 or risk_percent > 100:
        raise ValueError("نسبة المخاطرة غير صحيحة.")

    stop_distance = entry_price * stop_loss_percent / 100

    stop_price = entry_price - stop_distance
    target_1 = entry_price * (1 + target_1_percent / 100)
    target_2 = entry_price * (1 + target_2_percent / 100)

    maximum_loss = capital * risk_percent / 100

    shares = int(maximum_loss / stop_distance)

    position_value = shares * entry_price
    actual_risk = shares * stop_distance

    if position_value > capital:
        shares = int(capital // entry_price)
        position_value = shares * entry_price
        actual_risk = shares * stop_distance

    return {
        "entry_price": round(entry_price, 4),
        "stop_loss": round(stop_price, 4),
        "target_1": round(target_1, 4),
        "target_2": round(target_2, 4),
        "shares": shares,
        "position_value": round(position_value, 2),
        "maximum_loss": round(actual_risk, 2),
        "risk_percent": round(actual_risk / capital * 100, 2),
        "reward_risk_1": round(
            (target_1 - entry_price) / stop_distance, 2
        ),
        "reward_risk_2": round(
            (target_2 - entry_price) / stop_distance, 2
        )
    }


def calculate_portfolio_exposure(positions, capital):
    if capital <= 0:
        return {
            "total_value": 0,
            "exposure_percent": 0
        }

    total_value = sum(
        float(position.get("value", 0))
        for position in positions
    )

    return {
        "total_value": round(total_value, 2),
        "exposure_percent": round(
            total_value / capital * 100, 2
        )
    }
