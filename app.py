
# -*- coding: utf-8 -*-
import streamlit as st
import pandas as pd
import numpy as np
import yfinance as yf
import plotly.graph_objects as go
from datetime import datetime
from pathlib import Path
import json

# ==========================================
# إعدادات المنصة
# ==========================================
st.set_page_config(
    page_title="حين تتكلم الشمعة",
    page_icon="🕯️",
    layout="wide"
)

BASE = Path(__file__).parent
DATA = BASE / "platform_data.json"

DEFAULT_STOCKS = {
    "COMI": "البنك التجاري الدولي",
    "TMGH": "مجموعة طلعت مصطفى",
    "EFID": "إيديتا",
    "FWRY": "فوري",
    "HRHO": "إي إف جي",
    "SWDY": "السويدي إليكتريك",
    "ETEL": "المصرية للاتصالات",
    "ESRS": "حديد عز",
    "ABUK": "أبو قير للأسمدة",
    "MFPC": "موبكو",
    "SKPC": "سيدي كرير"
}

# ==========================================
# حفظ البيانات
# ==========================================
def load_data():
    if DATA.exists():
        try:
            return json.loads(DATA.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {
        "favorites": [],
        "alerts": [],
        "plans": []
    }

def save_data(data):
    DATA.write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

if "database" not in st.session_state:
    st.session_state.database = load_data()

db = st.session_state.database

# ==========================================
# جلب بيانات السوق
# ==========================================
@st.cache_data(ttl=900, show_spinner=False)
def get_market_data(symbol, period="2y", interval="1d"):
    ticker = symbol.strip().upper()
    if not ticker.endswith(".CA"):
        ticker += ".CA"

    df = yf.download(
        ticker,
        period=period,
        interval=interval,
        auto_adjust=True,
        progress=False
    )

    if df is None or df.empty:
        return pd.DataFrame()

    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)

    required = ["Open", "High", "Low", "Close", "Volume"]
    if not all(c in df.columns for c in required):
        return pd.DataFrame()

    df = df[required].copy()
    df = df.dropna(subset=["Close"])
    return df

# ==========================================
# المؤشرات الفنية
# ==========================================
def calculate_indicators(df):
    df = df.copy()

    close = df["Close"]

    delta = close.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)

    avg_gain = gain.ewm(alpha=1/14, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1/14, adjust=False).mean()

    rs = avg_gain / avg_loss.replace(0, np.nan)
    df["RSI"] = 100 - (100 / (1 + rs))
    df["RSI"] = df["RSI"].fillna(50)

    df["EMA20"] = close.ewm(span=20, adjust=False).mean()
    df["EMA50"] = close.ewm(span=50, adjust=False).mean()
    df["EMA200"] = close.ewm(span=200, adjust=False).mean()

    ema12 = close.ewm(span=12, adjust=False).mean()
    ema26 = close.ewm(span=26, adjust=False).mean()

    df["MACD"] = ema12 - ema26
    df["SIGNAL"] = df["MACD"].ewm(span=9, adjust=False).mean()

    df["AVG_VOLUME"] = df["Volume"].rolling(20).mean()
    df["VOLUME_RATIO"] = (
        df["Volume"] / df["AVG_VOLUME"].replace(0, np.nan)
    )

    return df.dropna(subset=["EMA20", "EMA50"])

# ==========================================
# عقل الشمعة الاستباقي
# ==========================================
def analyze_market(df):
    if df.empty or len(df) < 30:
        return None

    last = df.iloc[-1]
    previous = df.iloc[-2]

    score = 0
    reasons = []

    if last["Close"] > last["EMA20"]:
        score += 1
        reasons.append("السعر أعلى متوسط 20")

    if last["EMA20"] > last["EMA50"]:
        score += 1
        reasons.append("متوسط 20 أعلى متوسط 50")

    if last["RSI"] >= 60:
        score += 1
        reasons.append("الزخم إيجابي")
    elif last["RSI"] < 50:
        score -= 1
        reasons.append("الزخم ضعيف")

    if last["MACD"] > last["SIGNAL"]:
        score += 1
        reasons.append("تقاطع MACD إيجابي")
    else:
        score -= 1
        reasons.append("MACD دون خط الإشارة")

    if pd.notna(last["VOLUME_RATIO"]) and last["VOLUME_RATIO"] >= 2:
        score += 1
        reasons.append("حجم التداول ضعف المتوسط")

    if score >= 3:
        state = "اتجاه إيجابي"
        color = "🟢"
    elif score <= -2:
        state = "اتجاه سلبي"
        color = "🔴"
    else:
        state = "أدلة متعارضة أو اتجاه غير واضح"
        color = "🟡"

    return {
        "score": score,
        "state": state,
        "color": color,
        "reasons": reasons,
        "price": float(last["Close"]),
        "rsi": float(last["RSI"]),
        "macd": float(last["MACD"]),
        "volume_ratio": (
            float(last["VOLUME_RATIO"])
            if pd.notna(last["VOLUME_RATIO"]) else 0
        ),
        "ema20": float(last["EMA20"]),
        "ema50": float(last["EMA50"])
    }

# ==========================================
# الشارت الاحترافي
# ==========================================
def show_chart(df, symbol):
    fig = go.Figure()

    fig.add_trace(go.Candlestick(
        x=df.index,
        open=df["Open"],
        high=df["High"],
        low=df["Low"],
        close=df["Close"],
        name="الشموع"
    ))

    fig.add_trace(go.Scatter(
        x=df.index,
        y=df["EMA20"],
        name="متوسط 20",
        line=dict(width=1)
    ))

    fig.add_trace(go.Scatter(
        x=df.index,
        y=df["EMA50"],
        name="متوسط 50",
        line=dict(width=1)
    ))

    fig.update_layout(
        title=f"الشارت الاحترافي — {symbol}",
        template="plotly_dark",
        height=600,
        xaxis_rangeslider_visible=False,
        hovermode="x unified"
    )

    st.plotly_chart(fig, use_container_width=True)

# ==========================================
# تصميم الواجهة
# ==========================================
st.markdown("""
<style>
.stApp {
    background: #0B132B;
    color: white;
}
section[data-testid="stSidebar"] {
    background: #1C2541;
}
div[data-testid="stMetric"] {
    background: #1C2541;
    padding: 15px;
    border-radius: 12px;
}
h1, h2, h3, p, label {
    text-align: right;
}
</style>
""", unsafe_allow_html=True)

st.markdown(
    "<h1 style='text-align:center'>🕯️ حين تتكلم الشمعة</h1>",
    unsafe_allow_html=True
)
st.caption("منصة تحليل ومراقبة السوق المصري — التحليل ليس توصية شراء أو بيع")

# ==========================================
# القائمة الرئيسية
# ==========================================
pages = [
    "الرئيسية",
    "رادار السوق",
    "البحث عن الأسهم",
    "الشارت الاحترافي",
    "عقل الشمعة الاستباقي",
    "التنبيهات",
    "المفضلة",
    "إدارة المخاطر",
    "خطط التداول",
    "مختبر الاستراتيجيات",
    "الإعدادات"
]

page = st.sidebar.radio("أقسام المنصة", pages)

# ==========================================
# الرئيسية
# ==========================================
if page == "الرئيسية":
    st.header("لوحة التحكم الرئيسية")

    c1, c2, c3 = st.columns(3)
    c1.metric("الأسهم المعرفة", len(DEFAULT_STOCKS))
    c2.metric("المفضلة", len(db["favorites"]))
    c3.metric("التنبيهات", len(db["alerts"]))

    st.info(
        "تبدأ المنصة بجمع بيانات الأسهم وتحليل الاتجاه والزخم "
        "والسيولة، ثم تعرض الأدلة وأسباب النتيجة."
    )

    st.subheader("أهم وظائف المنصة")
    st.write(
        "الرادار • البحث التفصيلي • الشارت • عقل الشمعة • "
        "التنبيهات • إدارة المخاطر • خطط التداول • مختبر الاستراتيجيات"
    )

# ==========================================
# رادار السوق
# ==========================================
elif page == "رادار السوق":
    st.header("رادار البورصة المصرية")
    st.caption("يعرض أفضل النتائج المتاحة من الأسهم المعرفة داخل النسخة الحالية.")

    results = []

    with st.spinner("جارٍ تحليل الأسهم..."):
        for symbol, name in DEFAULT_STOCKS.items():
            df = get_market_data(symbol)
            if df.empty:
                continue

            df = calculate_indicators(df)
            analysis = analyze_market(df)

            if analysis:
                results.append({
                    "الرمز": symbol,
                    "الشركة": name,
                    "السعر": round(analysis["price"], 2),
                    "الاتجاه": analysis["state"],
                    "القوة": analysis["score"],
                    "RSI": round(analysis["rsi"], 1)
                })

    if results:
        radar = pd.DataFrame(results)
        radar = radar.sort_values("القوة", ascending=False)
        st.dataframe(radar.head(10), use_container_width=True)
    else:
        st.warning("لم تصل بيانات قابلة للتحليل. تحقق من مصدر البيانات أو الرمز.")

# ==========================================
# البحث عن الأسهم
# ==========================================
elif page == "البحث عن الأسهم":
    st.header("البحث التفصيلي عن سهم")

    symbol = st.text_input("أدخل رمز السهم", "COMI").upper().strip()

    if st.button("تحليل السهم"):
        df = get_market_data(symbol)

        if df.empty:
            st.error("لم يتم العثور على بيانات لهذا الرمز.")
        else:
            df = calculate_indicators(df)
            result = analyze_market(df)

            st.metric("السعر الأخير", round(result["price"], 2))
            st.subheader(result["color"] + " " + result["state"])

            a, b, c = st.columns(3)
            a.metric("RSI", round(result["rsi"], 2))
            b.metric("قوة الأدلة", result["score"])
            c.metric("حجم التداول / المتوسط", round(result["volume_ratio"], 2))

            st.write("أسباب التحليل:")
            for reason in result["reasons"]:
                st.write("• " + reason)

            if symbol not in db["favorites"]:
                if st.button("إضافة إلى المفضلة"):
                    db["favorites"].append(symbol)
                    save_data(db)
                    st.success("تمت الإضافة.")

# ==========================================
# الشارت
# ==========================================
elif page == "الشارت الاحترافي":
    st.header("الشارت الاحترافي")

    symbol = st.text_input("رمز السهم", "COMI").upper().strip()
    period = st.selectbox(
        "الفترة",
        ["6mo", "1y", "2y", "5y"],
        index=2
    )

    if st.button("عرض الشارت"):
        df = get_market_data(symbol, period=period)
        if df.empty:
            st.error("لا توجد بيانات.")
        else:
            df = calculate_indicators(df)
            show_chart(df, symbol)

# ==========================================
# عقل الشمعة
# ==========================================
elif page == "عقل الشمعة الاستباقي":
    st.header("عقل الشمعة الاستباقي")

    symbol = st.text_input("رمز السهم للتحليل", "COMI").upper().strip()

    if st.button("تشغيل العقل التحليلي"):
        df = get_market_data(symbol)

        if df.empty:
            st.error("تعذر جلب البيانات.")
        else:
            df = calculate_indicators(df)
            result = analyze_market(df)

            st.subheader(result["color"] + " " + result["state"])
            st.metric("درجة توافق الأدلة", result["score"])
            st.write("الأدلة:")
            for reason in result["reasons"]:
                st.write("• " + reason)

            st.warning(
                "هذه نتيجة تحليل فني مبسطة، وليست تنبؤًا مضمونًا "
                "ولا توصية استثمارية."
            )

# ==========================================
# التنبيهات
# ==========================================
elif page == "التنبيهات":
    st.header("إدارة التنبيهات")

    symbol = st.text_input("رمز السهم", "COMI").upper().strip()
    condition = st.selectbox(
        "شرط التنبيه",
        ["السعر أعلى من", "السعر أقل من", "RSI أعلى من", "RSI أقل من"]
    )
    value = st.number_input("القيمة المطلوبة", min_value=0.0, value=10.0)

    if st.button("حفظ التنبيه"):
        db["alerts"].append({
            "symbol": symbol,
            "condition": condition,
            "value": value
        })
        save_data(db)
        st.success("تم حفظ التنبيه.")

    st.subheader("التنبيهات المحفوظة")
    st.dataframe(pd.DataFrame(db["alerts"]), use_container_width=True)

# ==========================================
# المفضلة
# ==========================================
elif page == "المفضلة":
    st.header("قائمة الأسهم المفضلة")

    if db["favorites"]:
        for symbol in db["favorites"]:
            col1, col2 = st.columns([4, 1])
            col1.write(symbol)
            if col2.button("حذف", key="del_" + symbol):
                db["favorites"].remove(symbol)
                save_data(db)
                st.rerun()
    else:
        st.info("لم تتم إضافة أسهم بعد.")

# ==========================================
# إدارة المخاطر
# ==========================================
elif page == "إدارة المخاطر":
    st.header("إدارة رأس المال والمخاطر")

    capital = st.number_input(
        "رأس المال بالجنيه",
        min_value=0.0,
        value=110000.0
    )
    risk = st.slider("نسبة المخاطرة من رأس المال %", 0.1, 5.0, 1.0)
    entry = st.number_input("سعر الدخول", min_value=0.0, value=10.0)
    stop_percent = st.number_input("وقف الخسارة %", value=2.0)
    target_percent = st.number_input("الهدف الأول %", value=5.0)

    if st.button("احسب خطة المخاطر"):
        if entry <= 0 or stop_percent <= 0:
            st.error("أدخل أسعارًا ونسبًا صحيحة.")
        else:
            risk_money = capital * risk / 100
            stop_price = entry * (1 - stop_percent / 100)
            target_price = entry * (1 + target_percent / 100)
            quantity = int(risk_money / (entry - stop_price))

            st.metric("المبلغ المعرض للمخاطرة", round(risk_money, 2))
            st.metric("عدد الأسهم وفق حد المخاطرة", quantity)
            st.metric("سعر وقف الخسارة", round(stop_price, 3))
            st.metric("الهدف الأول", round(target_price, 3))

# ==========================================
# خطط التداول
# ==========================================
elif page == "خطط التداول":
    st.header("خطط التداول")

    symbol = st.text_input("رمز السهم", "COMI").upper().strip()
    entry = st.number_input("الدخول", min_value=0.0, value=10.0)
    stop = st.number_input("الإبطال / وقف الخسارة", min_value=0.0, value=9.8)
    target1 = st.number_input("الهدف الأول", min_value=0.0, value=10.5)
    target2 = st.number_input("الهدف الثاني", min_value=0.0, value=10.8)

    if st.button("حفظ خطة التداول"):
        db["plans"].append({
            "symbol": symbol,
            "entry": entry,
            "stop": stop,
            "target1": target1,
            "target2": target2,
            "date": datetime.now().strftime("%Y-%m-%d")
        })
        save_data(db)
        st.success("تم حفظ الخطة.")

    st.dataframe(pd.DataFrame(db["plans"]), use_container_width=True)

# ==========================================
# مختبر الاستراتيجيات
# ==========================================
elif page == "مختبر الاستراتيجيات":
    st.header("مختبر الاستراتيجيات")

    symbol = st.text_input("رمز السهم للاختبار", "COMI").upper().strip()

    if st.button("اختبار استراتيجية المتوسطات"):
        df = get_market_data(symbol, period="5y")

        if df.empty or len(df) < 60:
            st.error("البيانات غير كافية للاختبار.")
        else:
            df = calculate_indicators(df)
            df["Signal"] = (
                df["EMA20"] > df["EMA50"]
            ).astype(int)

            df["Market_Return"] = df["Close"].pct_change()
            df["Strategy_Return"] = (
                df["Signal"].shift(1) * df["Market_Return"]
            )

            df["Equity"] = (
                1 + df["Strategy_Return"].fillna(0)
            ).cumprod()

            total_return = (df["Equity"].iloc[-1] - 1) * 100
            st.metric("العائد النظري للاستراتيجية %", round(total_return, 2))

            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=df.index,
                y=df["Equity"],
                name="منحنى رأس المال"
            ))
            fig.update_layout(
                template="plotly_dark",
                height=400
            )
            st.plotly_chart(fig, use_container_width=True)

            st.warning(
                "اختبار تاريخي أولي لا يشمل العمولات أو الانزلاق السعري، "
                "ولا يضمن نتائج مستقبلية."
            )

# ==========================================
# الإعدادات
# ==========================================
elif page == "الإعدادات":
    st.header("إعدادات المنصة")

    st.write("اسم المنصة: حين تتكلم الشمعة")
    st.write("السوق المستهدف: البورصة المصرية")
    st.write("الواجهة: عربية")
    st.write("مصدر البيانات الحالي: Yahoo Finance عبر yfinance")

    if st.button("مسح ذاكرة التخزين المؤقت للبيانات"):
        st.cache_data.clear()
        st.success("تم مسح ذاكرة البيانات المؤقتة.")

st.divider()
st.caption(
    "حين تتكلم الشمعة — أداة تحليل ومتابعة تعليمية. "
    "النتائج ليست توصيات شراء أو بيع."
)
