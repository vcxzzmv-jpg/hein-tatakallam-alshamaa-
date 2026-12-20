
# -*- coding: utf-8 -*-
"""
حين تتكلم الشمعة
منصة التحليل الفني والعقل المركزي
"""

import streamlit as st
import pandas as pd

from engine import analyze_market
from market.data_provider import get_market_data
from market.egyptian_stocks import EGX_STOCKS, search_stocks
from market.market_scanner import scan_market
from chart.professional_chart import build_professional_chart
from core.central_brain import central_analysis
from alerts.alert_engine import evaluate_alert

from databa


from storage import (
    add_favorite,
    get_favorites,
    remove_favorite,
    save_alert,
    get_alerts,
    save_trading_plan,
    get_trading_plans
)

    add_favorite,
    get_favorites,
    remove_favorite,
    save_alert,
    get_alerts,
    save_trading_plan,
    get_trading_plans
)

from portfolio.risk_manager import (
    calculate_trade_plan,
    calculate_portfolio_exposure
)


# =====================================================
# إعداد الصفحة
# =====================================================

st.set_page_config(
    page_title="حين تتكلم الشمعة",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)


# =====================================================
# التصميم
# =====================================================

st.markdown("""
<style>

@import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'Cairo', sans-serif;
    direction: rtl;
}

.stApp {
    background-color: #0B132B;
    color: white;
}

section[data-testid="stSidebar"] {
    background-color: #111B36;
}

div[data-testid="stMetric"] {
    background: #1C2541;
    padding: 13px;
    border-radius: 12px;
    border: 1px solid #263653;
}

.main-title {
    background: linear-gradient(110deg, #1C2541, #263653);
    padding: 20px;
    border-radius: 14px;
    border-right: 5px solid #00D6A3;
    margin-bottom: 20px;
}

.small-note {
    color: #AAB7CF;
    font-size: 13px;
}

.stButton button {
    border-radius: 9px;
    font-weight: bold;
}

</style>
""", unsafe_allow_html=True)


# =====================================================
# الإعدادات العامة
# =====================================================

TIMEFRAMES = [
    "يومي",
    "أسبوعي",
    "شهري",
    "ساعة",
    "30 دقيقة",
    "15 دقيقة",
    "5 دقائق"
]


def get_name(symbol):
    return EGX_STOCKS.get(symbol, symbol)


@st.cache_data(ttl=900, show_spinner=False)
def get_data_cached(symbol, timeframe):
    try:
        return get_market_data(symbol, timeframe)
    except Exception as error:
        return None, str(error)


def get_analysis(symbol, timeframe):

    try:
        data, error = get_data_cached(symbol, timeframe)

        if error:
            return None, None, str(error)

        if data is None or data.empty:
            return None, None, "لا توجد بيانات متاحة لهذا السهم."

        result = analyze_market(data)

        if not isinstance(result, dict):
            return data, None, "نتيجة التحليل الفني غير صالحة."

        if result.get("error"):
            return data, None, result["error"]

        brain = central_analysis(data)

        if not isinstance(brain, dict):
            return data, None, "تعذر الحصول على نتيجة العقل المركزي."

        return data, brain, None

    except Exception as error:
        return None, None, f"حدث خطأ أثناء التحليل: {error}"


def show_error(error):
    st.error(error or "تعذر الحصول على البيانات.")


def show_metrics(result):

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "قوة التوافق",
        f'{result.get("score", 0)}/100'
    )

    c2.metric(
        "RSI",
        result.get("rsi", "—")
    )

    c3.metric(
        "MACD",
        result.get("macd", "—")
    )

    c4.metric(
        "السعر",
        result.get("close", "—")
    )


def show_brain(result):

    if not isinstance(result, dict):
        st.error("نتيجة التحليل غير متاحة.")
        return

    decision = result.get("decision", "محايد")

    if decision == "أخضر":
        st.success("توافق فني صاعد")

    elif decision == "أحمر":
        st.error("ضعف فني")

    elif decision == "أصفر":
        st.warning("تعارض يحتاج إلى مراقبة")

    else:
        st.info("حالة محايدة أو غير محسومة")

    show_metrics(result)

    st.subheader("قراءة الاتجاه")

    st.write(
        result.get("trend", "غير محسوم")
    )

    st.subheader("أسباب التحليل")

    reasons = result.get("reasons", [])

    if reasons:
        for reason in reasons:
            st.write("•", reason)
    else:
        st.info("لا توجد أسباب تفصيلية متاحة.")

    conflicts = result.get("conflicts", [])

    if conflicts:
        st.subheader("التعارضات")

        for conflict in conflicts:
            st.warning(conflict)


def stock_selector(label, key):

    symbols = list(EGX_STOCKS.keys())

    if not symbols:
        st.error("قائمة الأسهم غير متاحة.")
        return None

    return st.selectbox(
        label,
        symbols,
        format_func=lambda x: f"{x} — {EGX_STOCKS[x]}",
        key=key
    )


def safe_dataframe(data):

    if data is None:
        st.info("لا توجد بيانات للعرض.")
        return

    try:
        df = pd.DataFrame(data)

        if df.empty:
            st.info("لا توجد نتائج.")
        else:
            st.dataframe(
                df,
                use_container_width=True,
                hide_index=True
            )

    except Exception as error:
        st.error(f"تعذر عرض البيانات: {error}")


# =====================================================
# رأس المنصة
# =====================================================

st.markdown("""
<div class="main-title">

    <h1>حين تتكلم الشمعة</h1>

    <h4>العقل المركزي للتحليل الفني</h4>

    <p>
    منصة عربية لتحليل الأسهم ومراقبة الاتجاه والزخم والسيولة
    وإدارة رأس المال والمخاطر.
    </p>

</div>
""", unsafe_allow_html=True)


# =====================================================
# القائمة الجانبية
# =====================================================

with st.sidebar:

    st.title("📊 حين تتكلم الشمعة")

    page = st.radio(
        "أقسام المنصة",
        [
            "الرئيسية",
            "الشارت الاحترافي",
            "البحث عن الأسهم",
            "ماسح السوق",
            "العقل المركزي",
            "التنبيهات",
            "المفضلة",
            "إدارة المخاطر",
            "خطط التداول",
            "مختبر الاستراتيجيات",
            "الإعدادات"
        ]
    )

    st.divider()

    st.caption("نسخة تأسيسية قابلة للتطوير")
    st.caption("مصدر البيانات الحالي: Yahoo Finance")


# =====================================================
# 1 - الرئيسية
# =====================================================

if page == "الرئيسية":

    st.header("الرئيسية")

    try:
        favorites = get_favorites() or []
        alerts = get_alerts() or []

    except Exception as error:
        favorites = []
        alerts = []
        st.error(f"خطأ في قاعدة البيانات: {error}")

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "الأسهم في القائمة الأولية",
        len(EGX_STOCKS)
    )

    c2.metric(
        "الأسهم المفضلة",
        len(favorites)
    )

    c3.metric(
        "التنبيهات المحفوظة",
        len(alerts)
    )

    st.divider()

    st.subheader("ابدأ تحليل سهم")

    symbol = stock_selector(
        "اختر السهم",
        "home_symbol"
    )

    timeframe = st.selectbox(
        "الإطار الزمني",
        TIMEFRAMES,
        key="home_timeframe"
    )

    if st.button("تحليل السهم الآن", type="primary"):

        if symbol:

            with st.spinner("جارٍ تحميل البيانات والتحليل..."):

                data, brain, error = get_analysis(
                    symbol,
                    timeframe
                )

            if error:
                show_error(error)

            else:

                st.session_state["last_symbol"] = symbol
                st.session_state["last_timeframe"] = timeframe

                show_brain(brain)

    if st.button("إضافة السهم للمفضلة"):

        if symbol:
            try:
                add_favorite(symbol)
                st.success("تمت إضافة السهم للمفضلة.")
            except Exception as error:
                st.error(f"تعذرت الإضافة: {error}")


# =====================================================
# 2 - الشارت الاحترافي
# =====================================================

elif page == "الشارت الاحترافي":

    st.header("الشارت الاحترافي")

    symbol = stock_selector(
        "اختر السهم",
        "chart_symbol"
    )

    timeframe = st.selectbox(
        "الإطار الزمني",
        TIMEFRAMES,
        key="chart_timeframe"
    )

    if st.button("تحميل الشارت", type="primary"):

        if symbol:

            with st.spinner("جارٍ تحميل الشارت..."):

                data, error = get_data_cached(
                    symbol,
                    timeframe
                )

            if error or data is None:

                show_error(error)

            else:

                try:

                    if data.empty:
                        st.warning("البيانات التاريخية فارغة.")

                    else:

                        fig = build_professional_chart(
                            data,
                            symbol,
                            timeframe
                        )

                        st.plotly_chart(
                            fig,
                            use_container_width=True,
                            config={
                                "scrollZoom": True,
                                "displaylogo": False,
                                "responsive": True
                            }
                        )

                        st.caption(
                            "يمكنك التكبير والتحريك واستعراض بيانات الشموع."
                        )

                        brain = central_analysis(data)

                        st.subheader("قراءة الشارت")

                        show_brain(brain)

                except Exception as error:
                    st.error(
                        f"خطأ في إنشاء الشارت: {error}"
                    )


# =====================================================
# 3 - البحث عن الأسهم
# =====================================================

elif page == "البحث عن الأسهم":

    st.header("البحث التفصيلي عن الأسهم")

    query = st.text_input(
        "اكتب اسم الشركة أو رمز السهم",
        placeholder="مثال: COMI أو التجاري الدولي"
    )

    try:
        results = search_stocks(query) or {}
    except Exception as error:
        results = {}
        st.error(f"تعذر البحث: {error}")

    if results:

        st.write("نتائج البحث:")

        symbol = st.selectbox(
            "اختر السهم",
            list(results.keys()),
            format_func=lambda x: f"{x} — {results[x]}",
            key="search_result"
        )

    else:

        symbol = None
        st.info("لا توجد نتائج في القائمة الحالية.")

    st.divider()

    st.subheader("بحث مباشر برمز السهم")

    manual_symbol = st.text_input(
        "أدخل رمز السهم يدويًا",
        placeholder="مثال: COMI"
    )

    if manual_symbol.strip():
        symbol = manual_symbol.strip().upper()

    if symbol:

        timeframe = st.selectbox(
            "الإطار الزمني",
            TIMEFRAMES,
            key="search_timeframe"
        )

        if st.button("تحليل السهم"):

            with st.spinner("جارٍ التحليل..."):

                data, brain, error = get_analysis(
                    symbol,
                    timeframe
                )

            if error:
                show_error(error)

            else:
                show_brain(brain)

        if st.button(
            "إضافة إلى المفضلة",
            key="search_add"
        ):

            try:
                add_favorite(symbol)
                st.success("تمت الإضافة للمفضلة.")
            except Exception as error:
                st.error(f"تعذرت الإضافة: {error}")

    st.caption(
        "البحث المباشر يعتمد على دعم مزود البيانات للرمز."
    )


# =====================================================
# 4 - ماسح السوق
# =====================================================

elif page == "ماسح السوق":

    st.header("ماسح السوق")

    st.warning(
        "القائمة الحالية أولية ولا تمثل جميع أسهم البورصة المصرية. "
        "تغطية Yahoo Finance وتوفر البيانات غير مضمونين."
    )

    timeframe = st.selectbox(
        "إطار الفحص",
        TIMEFRAMES,
        key="scanner_timeframe"
    )

    if st.button("ابدأ فحص الأسهم", type="primary"):

        with st.spinner("جارٍ فحص الأسهم..."):

            try:

                results = scan_market(timeframe)

                if results is None:
                    results = []

                st.session_state["scanner_results"] = results

            except Exception as error:
                st.error(f"تعذر تشغيل الماسح: {error}")

    if "scanner_results" in st.session_state:

        results = st.session_state["scanner_results"]

        if results:

            safe_dataframe(results)

            st.subheader("أفضل عشر نتائج")

            for item in results[:10]:

                with st.expander(
                    f'{item.get("الرمز", "—")} — القوة {item.get("القوة", 0)}/100'
                ):

                    st.write(
                        "الشركة:",
                        item.get("الشركة", "—")
                    )

                    st.write(
                        "الحالة:",
                        item.get("الحالة", "—")
                    )

                    st.write(
                        "RSI:",
                        item.get("RSI", "—")
                    )

                    st.write(
                        "السعر:",
                        item.get("السعر", "—")
                    )

                    st.write(
                        "السبب:",
                        item.get("السبب", "—")
                    )

        else:
            st.info("لا توجد نتائج.")


# =====================================================
# 5 - العقل المركزي
# =====================================================

elif page == "العقل المركزي":

    st.header("عقل الشمعة الاستباقي")

    st.write(
        "يجمع نتائج الاتجاه والزخم والمؤشرات الفنية "
        "ويكشف التعارض بين الأدلة."
    )

    symbol = stock_selector(
        "السهم",
        "brain_symbol"
    )

    timeframe = st.selectbox(
        "الإطار الزمني",
        TIMEFRAMES,
        key="brain_timeframe"
    )

    if st.button(
        "تشغيل العقل المركزي",
        type="primary"
    ):

        if symbol:

            with st.spinner("جارٍ التحليل..."):

                data, brain, error = get_analysis(
                    symbol,
                    timeframe
                )

            if error:
                show_error(error)

            else:

                show_brain(brain)

                st.divider()

                st.caption(
                    "درجة القوة تعبر عن توافق الشروط الفنية، "
                    "وليست احتمالًا إحصائيًا لنجاح الصفقة."
                )


# =====================================================
# 6 - التنبيهات
# =====================================================

elif page == "التنبيهات":

    st.header("نظام التنبيهات")

    st.info(
        "هذا الإصدار يفحص الشروط عند طلب الفحص داخل التطبيق. "
        "لا يعمل حاليًا كمراقب مستمر في الخلفية."
    )

    symbol = stock_selector(
        "السهم",
        "alert_symbol"
    )

    timeframe = st.selectbox(
        "الإطار الزمني",
        TIMEFRAMES,
        key="alert_timeframe"
    )

    min_score = st.slider(
        "الحد الأدنى للقوة",
        0,
        100,
        70
    )

    require_rsi = st.checkbox(
        "اشتراط RSI أكبر من أو يساوي 50",
        value=True
    )

    require_macd = st.checkbox(
        "اشتراط MACD أعلى من الصفر",
        value=True
    )

    require_no_conflict = st.checkbox(
        "اشتراط عدم وجود تعارض",
        value=True
    )

    if st.button(
        "فحص شروط التنبيه",
        type="primary"
    ):

        if symbol:

            with st.spinner("جارٍ فحص السهم..."):

                data, brain, error = get_analysis(
                    symbol,
                    timeframe
                )

            if error:
                show_error(error)

            else:

                try:

                    alert = evaluate_alert(
                        symbol=symbol,
                        timeframe=timeframe,
                        analysis=brain,
                        min_score=min_score,
                        require_rsi=require_rsi,
                        require_macd=require_macd,
                        require_no_conflict=require_no_conflict
                    )

                    st.session_state["current_alert"] = alert

                except Exception as error:
                    st.error(f"تعذر تقييم التنبيه: {error}")

    if "current_alert" in st.session_state:

        alert = st.session_state["current_alert"]

        st.subheader(alert.get("level", "نتيجة التنبيه"))

        st.metric(
            "قوة التحليل",
            f'{alert.get("score", 0)}/100'
        )

        if alert.get("triggered", False):

            st.success("اكتملت جميع الشروط.")

        elif alert.get("level") == "إشارة قوية قيد التحقق":

            st.warning(
                "القوة مناسبة لكن توجد شروط غير مكتملة."
            )

        else:

            st.info("الإشارة ما زالت تحت المراقبة.")

        for reason in alert.get("reasons", []):
            st.write("•", reason)

        for conflict in alert.get("conflicts", []):
            st.warning(conflict)

        if st.button("حفظ نتيجة التنبيه"):

            try:

                alert["message"] = " | ".join(
                    alert.get("reasons", [])
                    + alert.get("conflicts", [])
                )

                save_alert(alert)

                st.success("تم حفظ النتيجة.")

            except Exception as error:
                st.error(f"تعذر حفظ التنبيه: {error}")

    st.divider()

    st.subheader("سجل التنبيهات")

    try:
        history = get_alerts() or []
        safe_dataframe(history)

    except Exception as error:
        st.error(f"تعذر تحميل سجل التنبيهات: {error}")


# =====================================================
# 7 - المفضلة
# =====================================================

elif page == "المفضلة":

    st.header("الأسهم المفضلة")

    try:
        favorites = get_favorites() or []
    except Exception as error:
        favorites = []
        st.error(f"تعذر تحميل المفضلة: {error}")

    if not favorites:

        st.info("قائمة المفضلة فارغة.")

    else:

        for item in favorites:

            symbol = item["symbol"]

            with st.container():

                c1, c2 = st.columns([3, 1])

                with c1:

                    st.write(
                        f"**{symbol}** — {get_name(symbol)}"
                    )

                with c2:

                    if st.button(
                        "حذف",
                        key=f"remove_{symbol}"
                    ):

                        try:
                            remove_favorite(symbol)
                            st.rerun()

                        except Exception as error:
                            st.error(f"تعذر الحذف: {error}")


# =====================================================
# 8 - إدارة المخاطر
# =====================================================

elif page == "إدارة المخاطر":

    st.header("إدارة رأس المال والمخاطر")

    st.write(
        "حساب افتراضي لحجم الصفقة ووقف الخسارة والأهداف."
    )

    capital = st.number_input(
        "رأس المال بالجنيه",
        min_value=1.0,
        value=110000.0,
        step=1000.0
    )

    entry = st.number_input(
        "سعر الدخول",
        min_value=0.01,
        value=10.0,
        step=0.1
    )

    stop_percent = st.number_input(
        "وقف الخسارة %",
        min_value=0.1,
        max_value=99.0,
        value=2.0,
        step=0.1
    )

    target_1_percent = st.number_input(
        "الهدف الأول %",
        min_value=0.1,
        value=5.0,
        step=0.5
    )

    target_2_percent = st.number_input(
        "الهدف الثاني %",
        min_value=0.1,
        value=8.0,
        step=0.5
    )

    risk_percent = st.number_input(
        "المخاطرة من رأس المال %",
        min_value=0.1,
        max_value=100.0,
        value=1.0,
        step=0.1
    )

    if st.button(
        "احسب خطة المخاطر",
        type="primary"
    ):

        try:

            plan = calculate_trade_plan(
                capital=capital,
                entry_price=entry,
                stop_loss_percent=stop_percent,
                target_1_percent=target_1_percent,
                target_2_percent=target_2_percent,
                risk_percent=risk_percent
            )

            st.session_state["risk_plan"] = plan

        except Exception as error:
            st.error(str(error))

    if "risk_plan" in st.session_state:

        plan = st.session_state["risk_plan"]

        st.divider()

        c1, c2, c3 = st.columns(3)

        c1.metric(
            "عدد الأسهم",
            plan["shares"]
        )

        c2.metric(
            "قيمة الصفقة",
            plan["position_value"]
        )

        c3.metric(
            "الخسارة القصوى المحسوبة",
            plan["maximum_loss"]
        )

        c1, c2, c3 = st.columns(3)

        c1.metric(
            "وقف الخسارة",
            plan["stop_loss"]
        )

        c2.metric(
            "الهدف الأول",
            plan["target_1"]
        )

        c3.metric(
            "الهدف الثاني",
            plan["target_2"]
        )

        st.write(
            "نسبة المخاطرة الفعلية:",
            f'{plan["risk_percent"]}%'
        )

        st.write(
            "العائد مقابل المخاطرة للهدف الأول:",
            plan["reward_risk_1"]
        )

        st.write(
            "العائد مقابل المخاطرة للهدف الثاني:",
            plan["reward_risk_2"]
        )

        st.caption(
            "الحساب لا يشمل العمولات أو الانزلاق السعري "
            "ولا ينفذ أي صفقة."
        )

    st.divider()

    st.subheader("حساب الانكشاف للمراكز")

    positions_text = st.text_area(
        "أدخل قيم المراكز، كل قيمة في سطر منفصل",
        placeholder="10000\n15000\n20000"
    )

    if st.button("احسب الانكشاف"):

        try:

            values = [
                float(x.strip())
                for x in positions_text.splitlines()
                if x.strip()
            ]

            positions = [
                {"value": value}
                for value in values
            ]

            exposure = calculate_portfolio_exposure(
                positions,
                capital
            )

            c1, c2 = st.columns(2)

            c1.metric(
                "إجمالي قيمة المراكز",
                exposure["total_value"]
            )

            c2.metric(
                "نسبة الانكشاف",
                f'{exposure["exposure_percent"]}%'
            )

        except ValueError:

            st.error(
                "أدخل أرقامًا صحيحة، قيمة واحدة في كل سطر."
            )

        except Exception as error:

            st.error(f"تعذر حساب الانكشاف: {error}")


# =====================================================
# 9 - خطط التداول
# =====================================================

elif page == "خطط التداول":

    st.header("خطط التداول")

    st.subheader("حفظ خطة جديدة")

    symbol = st.text_input(
        "رمز السهم",
        placeholder="COMI"
    ).strip().upper()

    entry = st.number_input(
        "سعر الدخول",
        min_value=0.0,
        value=0.0,
        step=0.1,
        key="plan_entry"
    )

    stop = st.number_input(
        "وقف الخسارة",
        min_value=0.0,
        value=0.0,
        step=0.1,
        key="plan_stop"
    )

    target_1 = st.number_input(
        "الهدف الأول",
        min_value=0.0,
        value=0.0,
        step=0.1,
        key="plan_target1"
    )

    target_2 = st.number_input(
        "الهدف الثاني",
        min_value=0.0,
        value=0.0,
        step=0.1,
        key="plan_target2"
    )

    notes = st.text_area(
        "ملاحظات الخطة"
    )

    if st.button(
        "حفظ خطة التداول",
        type="primary"
    ):

        if not symbol:

            st.error("أدخل رمز السهم.")

        elif entry <= 0:

            st.error("أدخل سعر دخول صحيحًا.")

        else:

            try:

                save_trading_plan(
                    symbol=symbol,
                    entry_price=entry,
                    stop_loss=stop if stop > 0 else None,
                    target_1=target_1 if target_1 > 0 else None,
                    target_2=target_2 if target_2 > 0 else None,
                    notes=notes
                )

                st.success("تم حفظ الخطة.")

            except Exception as error:
                st.error(f"تعذر حفظ الخطة: {error}")

    st.divider()

    st.subheader("الخطط المحفوظة")

    try:

        plans = get_trading_plans() or []

        safe_dataframe(plans)

    except Exception as error:
        st.error(f"تعذر تحميل الخطط: {error}")


# =====================================================
# 10 - مختبر الاستراتيجيات
# =====================================================

elif page == "مختبر الاستراتيجيات":

    st.header("مختبر الاستراتيجيات")

    st.warning(
        "هذا إصدار أولي للاختبار التاريخي المبسط، "
        "وليس نظام ذكاء اصطناعي متعلمًا أو منفذًا للصفقات."
    )

    symbol = stock_selector(
        "السهم",
        "lab_symbol"
    )

    timeframe = st.selectbox(
        "الإطار الزمني",
        ["يومي", "أسبوعي", "شهري"],
        key="lab_timeframe"
    )

    if st.button(
        "اختبار استراتيجية الاتجاه",
        type="primary"
    ):

        if symbol:

            with st.spinner(
                "جارٍ تحميل البيانات والاختبار..."
            ):

                data, error = get_data_cached(
                    symbol,
                    timeframe
                )

            if error or data is None:

                show_error(error)

            elif len(data) < 60:

                st.warning(
                    "البيانات التاريخية غير كافية للاختبار."
                )

            else:

                try:

                    test = data.copy()

                    test["EMA20"] = test["Close"].ewm(
                        span=20,
                        adjust=False
                    ).mean()

                    test["EMA50"] = test["Close"].ewm(
                        span=50,
                        adjust=False
                    ).mean()

                    test["Signal"] = (
                        test["EMA20"] > test["EMA50"]
                    ).astype(int)

                    test["Position"] = (
                        test["Signal"].shift(1).fillna(0)
                    )

                    test["Market_Return"] = (
                        test["Close"].pct_change().fillna(0)
                    )

                    test["Strategy_Return"] = (
                        test["Position"] * test["Market_Return"]
                    )

                    test["Equity"] = (
                        1 + test["Strategy_Return"]
                    ).cumprod()

                    total_return = (
                        test["Equity"].iloc[-1] - 1
                    ) * 100

                    buy_hold_return = (
                        test["Close"].iloc[-1]
                        / test["Close"].iloc[0] - 1
                    ) * 100

                    trades = (
                        test["Signal"].diff() == 1
                    ).sum()

                    c1, c2, c3 = st.columns(3)

                    c1.metric(
                        "عائد الاستراتيجية",
                        f"{total_return:.2f}%"
                    )

                    c2.metric(
                        "عائد الاحتفاظ بالسهم",
                        f"{buy_hold_return:.2f}%"
                    )

                    c3.metric(
                        "عدد إشارات الدخول",
                        int(trades)
                    )

                    st.subheader(
                        "منحنى رأس المال الافتراضي"
                    )

                    st.line_chart(test["Equity"])

                    st.caption(
                        "الاختبار مبسط، ولا يشمل العمولات أو "
                        "الانزلاق السعري أو ضمان تنفيذ الصفقات "
                        "بالسعر الظاهر. النتائج التاريخية لا "
                        "تضمن نتائج مستقبلية."
                    )

                except Exception as error:

                    st.error(
                        f"حدث خطأ أثناء الاختبار: {error}"
                    )


# =====================================================
# 11 - الإعدادات
# =====================================================

elif page == "الإعدادات":

    st.header("إعدادات المنصة")

    st.subheader("معلومات المنصة")

    st.write("الاسم: حين تتكلم الشمعة")
    st.write("نوع التطبيق: منصة تحليل ومراقبة")
    st.write("السوق المستهدف: البورصة المصرية")
    st.write("واجهة الاستخدام: عربية")

    st.divider()

    st.subheader("مصدر البيانات")

    st.write("Yahoo Finance")

    st.warning(
        "قد تكون بعض الرموز أو الأطر الزمنية غير مدعومة "
        "من مزود البيانات."
    )

    st.divider()

    st.subheader("حدود الإصدار الحالي")

    st.write("""
    - التحليل الفني لا يمثل توصية شراء أو بيع.
    - درجة القوة ليست احتمال نجاح الصفقة.
    - الماسح يستخدم قائمة أسهم أولية.
    - التنبيهات لا تعمل باستمرار في الخلفية.
    - الشارت يدعم التكبير والتحريك واستعراض البيانات.
    - أدوات الرسم المتقدمة والتعلم الذاتي لم تُنفذ بعد.
    - لا توجد أوامر تداول تلقائية.
    """)


# =====================================================
# نهاية التطبيق
# =====================================================

st.divider()

st.markdown(
    """
    <div style="text-align:center;color:#AAB7CF;">
    حين تتكلم الشمعة — التحليل أولًا، وإدارة المخاطر دائمًا
    </div>
    """,
    unsafe_allow_html=True
)
