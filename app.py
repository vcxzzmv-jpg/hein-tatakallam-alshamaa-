# -*- coding: utf-8 -*-
"""
حين تتكلم الشمعة — منصة تحليل ومتابعة البورصة المصرية
ملف تشغيل واحد: app.py
تنبيه: التحليل تعليمي واحتمالي وليس توصية شراء أو بيع.
"""

import streamlit as st
import pandas as pd
import numpy as np
import yfinance as yf
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from datetime import datetime, date
import json
from pathlib import Path

# ------------------------- إعداد الصفحة والهوية -------------------------
st.set_page_config(
    page_title="حين تتكلم الشمعة | EGX",
    page_icon="🕯️",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700;800&display=swap');
html, body, [class*="css"] {font-family:'Cairo',sans-serif; direction:rtl;}
.stApp {background:#0B132B; color:#F4F7FB;}
section[data-testid="stSidebar"] {background:#101B38;}
div[data-testid="stMetric"] {background:#1C2541;border:1px solid #34415f;padding:12px;border-radius:12px;}
div.stButton>button {border-radius:10px;font-weight:700;}
h1,h2,h3 {color:#F4F7FB;}
.small-note {color:#AAB7D0;font-size:13px;}
.signal-green {color:#42D392;font-weight:800;}
.signal-red {color:#FF7070;font-weight:800;}
.signal-yellow {color:#FFD166;font-weight:800;}
</style>
""", unsafe_allow_html=True)

st.title("🕯️ حين تتكلم الشمعة")
st.caption("رادار وتحليل فني للبورصة المصرية | الاحتراف في التحليل، والبساطة في الاستخدام")

# ------------------------- الإعدادات والبيانات -------------------------
DATA_DIR = Path("data")
DATA_DIR.mkdir(exist_ok=True)
FAV_FILE = DATA_DIR / "favorites.json"
PLANS_FILE = DATA_DIR / "plans.json"
PORT_FILE = DATA_DIR / "portfolio.json"

STOCKS = {
    "البنك التجاري الدولي": "COMI.CA",
    "طلعت مصطفى": "TMGH.CA",
    "إيديتا": "EFID.CA",
    "فوري": "FWRY.CA",
    "هيرميس": "HRHO.CA",
    "السويدي إليكتريك": "SWDY.CA",
    "المصرية للاتصالات": "ETEL.CA",
    "حديد عز": "ESRS.CA",
    "أبو قير للأسمدة": "ABUK.CA",
    "موبكو": "MFPC.CA",
    "سيدي كرير للبتروكيماويات": "SKPC.CA",
    "الشرقية للدخان": "EAST.CA",
    "جهينة": "JUFO.CA",
    "مدينة مصر": "MASR.CA",
    "بالم هيلز": "PHDC.CA",
    "إعمار مصر": "EMFD.CA",
    "النساجون الشرقيون": "ORWE.CA",
    "المصرية للمنتجعات": "EGTS.CA",
    "القابضة المصرية الكويتية": "EKHO.CA",
    "العربية لحليج الأقطان": "ACGC.CA",
    "دايس": "DSCW.CA",
    "ابن سينا فارما": "ISPH.CA",
    "راميدا": "RMDA.CA",
    "مستشفى كليوباترا": "CLHO.CA",
    "أوراسكوم للتنمية": "ORHD.CA",
    "أوراسكوم للاستثمار": "OIH.CA",
    "المالية والصناعية": "EFIC.CA",
    "القاهرة للاستثمار": "CIRA.CA",
    "كونتكت المالية": "CNFN.CA",
    "بلتون": "BTFH.CA",
}
TIMEFRAMES = {
    "يومي": ("1d", "2y"),
    "أسبوعي": ("1wk", "5y"),
    "شهري": ("1mo", "10y"),
    "ساعة": ("1h", "730d"),
    "30 دقيقة": ("30m", "60d"),
    "15 دقيقة": ("15m", "60d"),
}

def read_json(path, default):
    try:
        if path.exists():
            return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        pass
    return default

def write_json(path, value):
    try:
        path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")
        return True
    except Exception:
        return False

if "favorites" not in st.session_state:
    st.session_state.favorites = read_json(FAV_FILE, [])
if "plans" not in st.session_state:
    st.session_state.plans = read_json(PLANS_FILE, [])
if "portfolio" not in st.session_state:
    st.session_state.portfolio = read_json(PORT_FILE, [])

@st.cache_data(ttl=900, show_spinner=False)
def load_data(symbol, interval="1d", period="2y"):
    try:
        df = yf.download(symbol, period=period, interval=interval, auto_adjust=False,
                         progress=False, threads=False)
        if df is None or df.empty:
            return pd.DataFrame()
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        df = df.rename(columns={c: str(c).title() for c in df.columns})
        required = ["Open", "High", "Low", "Close", "Volume"]
        if not all(c in df.columns for c in required):
            return pd.DataFrame()
        df = df[required].copy()
        for c in required:
            df[c] = pd.to_numeric(df[c], errors="coerce")
        return df.dropna(subset=["Open", "High", "Low", "Close"])
    except Exception:
        return pd.DataFrame()

# ------------------------- المؤشرات والتحليل -------------------------
def indicators(df):
    x = df.copy()
    close = x["Close"]
    delta = close.diff()
    gain = delta.clip(lower=0).ewm(alpha=1/14, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1/14, adjust=False).mean()
    rs = gain / loss.replace(0, np.nan)
    x["RSI"] = (100 - 100 / (1 + rs)).fillna(50)
    ema12 = close.ewm(span=12, adjust=False).mean()
    ema26 = close.ewm(span=26, adjust=False).mean()
    x["MACD"] = ema12 - ema26
    x["MACD_Signal"] = x["MACD"].ewm(span=9, adjust=False).mean()
    x["EMA20"] = close.ewm(span=20, adjust=False).mean()
    x["EMA50"] = close.ewm(span=50, adjust=False).mean()
    x["EMA200"] = close.ewm(span=200, adjust=False).mean()
    x["ATR"] = pd.concat([
        x["High"] - x["Low"],
        (x["High"] - close.shift()).abs(),
        (x["Low"] - close.shift()).abs()
    ], axis=1).max(axis=1).rolling(14).mean()
    x["VOL_AVG20"] = x["Volume"].rolling(20).mean()
    return x

def analyze(df):
    if df.empty or len(df) < 35:
        return {"signal": "بيانات غير كافية", "color": "yellow", "score": 0,
                "reasons": ["نحتاج بيانات تاريخية أكثر لإصدار قراءة مستقرة."]}
    x = indicators(df)
    last, prev = x.iloc[-1], x.iloc[-2]
    score, reasons = 0, []
    if last.Close > last.EMA20:
        score += 1; reasons.append("السعر أعلى متوسط 20: ميل إيجابي قصير الأجل.")
    else:
        score -= 1; reasons.append("السعر أسفل متوسط 20: ضغط قصير الأجل.")
    if last.EMA20 > last.EMA50:
        score += 1; reasons.append("متوسط 20 أعلى متوسط 50: ترتيب إيجابي.")
    else:
        score -= 1; reasons.append("متوسط 20 أسفل متوسط 50: ترتيب سلبي.")
    if last.MACD > last.MACD_Signal:
        score += 1; reasons.append("خط MACD أعلى خط الإشارة.")
    else:
        score -= 1; reasons.append("خط MACD أسفل خط الإشارة.")
    if last.RSI >= 60:
        score += 1; reasons.append("RSI أعلى 60: زخم جيد.")
    elif last.RSI < 45:
        score -= 1; reasons.append("RSI أقل من 45: الزخم ضعيف.")
    else:
        reasons.append("RSI في منطقة وسطية.")
    if pd.notna(last.VOL_AVG20) and last.VOL_AVG20 > 0:
        ratio = last.Volume / last.VOL_AVG20
        if ratio >= 2:
            score += 1; reasons.append(f"حجم التداول يساوي {ratio:.1f} مرة متوسط 20 جلسة.")
        else:
            reasons.append(f"حجم التداول {ratio:.1f} مرة متوسط 20 جلسة.")
    if score >= 3:
        signal, color = "إيجابي", "green"
    elif score <= -3:
        signal, color = "سلبي", "red"
    else:
        signal, color = "متعارض / غير حاسم", "yellow"
        reasons.append("الأدلة لا تتفق بما يكفي؛ لا يتم فرض إشارة صعود أو هبوط.")
    support = float(x["Low"].tail(20).min())
    resistance = float(x["High"].tail(20).max())
    return {"signal": signal, "color": color, "score": score, "reasons": reasons,
            "data": x, "support": support, "resistance": resistance}

def make_chart(df, title):
    x = indicators(df).tail(180)
    fig = make_subplots(rows=3, cols=1, shared_xaxes=True, vertical_spacing=.04,
                        row_heights=[.62, .19, .19])
    fig.add_trace(go.Candlestick(x=x.index, open=x.Open, high=x.High, low=x.Low,
                                 close=x.Close, name="الشموع"), row=1, col=1)
    fig.add_trace(go.Scatter(x=x.index, y=x.EMA20, name="متوسط 20"), row=1, col=1)
    fig.add_trace(go.Scatter(x=x.index, y=x.EMA50, name="متوسط 50"), row=1, col=1)
    fig.add_trace(go.Bar(x=x.index, y=x.Volume, name="الحجم"), row=2, col=1)
    fig.add_trace(go.Scatter(x=x.index, y=x.RSI, name="RSI"), row=3, col=1)
    fig.add_hline(y=70, line_dash="dash", line_color="#FF7070", row=3, col=1)
    fig.add_hline(y=30, line_dash="dash", line_color="#42D392", row=3, col=1)
    fig.update_layout(title=title, template="plotly_dark", height=700,
                      paper_bgcolor="#0B132B", plot_bgcolor="#101B38",
                      xaxis_rangeslider_visible=False, legend_orientation="h",
                      margin=dict(l=15, r=15, t=55, b=15))
    return fig

# ------------------------- القائمة الجانبية -------------------------
with st.sidebar:
    st.header("⚙️ لوحة التحكم")
    page = st.radio("الأقسام", [
        "الرادار الرئيسي", "تحليل سهم", "الماسح الكامل", "المفضلة",
        "المحفظة", "خطط التداول", "مختبر الاستراتيجيات", "التعلم ومختبر الشموع"
    ])
    st.divider()
    st.caption("مصدر البيانات: Yahoo Finance عبر yfinance")
    st.caption("التحديث التلقائي للبيانات المخزنة: كل 15 دقيقة عند فتح التطبيق.")
    if st.button("🔄 تحديث البيانات الآن", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

# ------------------------- وظائف عرض -------------------------
def stock_label(symbol):
    return next((n for n, s in STOCKS.items() if s == symbol), symbol)

def show_analysis(symbol, timeframe="يومي"):
    interval, period = TIMEFRAMES[timeframe]
    df = load_data(symbol, interval, period)
    if df.empty:
        st.error("لم تصل بيانات لهذا السهم من مصدر البيانات حاليًا. جرّب لاحقًا أو تحقق من رمز التداول.")
        return
    result = analyze(df)
    st.subheader(stock_label(symbol))
    a, b, c, d = st.columns(4)
    a.metric("آخر إغلاق", f"{df.Close.iloc[-1]:,.2f}")
    b.metric("RSI", f"{result['data'].RSI.iloc[-1]:.1f}" if "data" in result else "—")
    c.metric("قوة القراءة", f"{result['score']:+d}/5")
    d.metric("الحالة", result["signal"])
    st.plotly_chart(make_chart(df, f"{stock_label(symbol)} — {timeframe}"), use_container_width=True)
    if result["color"] == "green":
        st.success("قراءة إيجابية وفق الشروط الحالية، وليست ضمانًا لاستمرار الصعود.")
    elif result["color"] == "red":
        st.error("قراءة سلبية وفق الشروط الحالية.")
    else:
        st.warning("الأدلة متعارضة أو غير حاسمة؛ الأفضل انتظار وضوح الاتجاه.")
    st.markdown("**لماذا ظهرت هذه القراءة؟**")
    for reason in result["reasons"]:
        st.write("• " + reason)
    if "support" in result:
        st.write(f"الدعم التقريبي لآخر 20 شمعة: **{result['support']:.2f}**")
        st.write(f"المقاومة التقريبية لآخر 20 شمعة: **{result['resistance']:.2f}**")
    with st.expander("تفاصيل المؤشرات"):
        st.dataframe(result["data"].tail(12)[["Close","EMA20","EMA50","EMA200","RSI","MACD","MACD_Signal","Volume","VOL_AVG20"]], use_container_width=True)

def scan_market():
    rows = []
    progress = st.progress(0)
    items = list(STOCKS.items())
    for i, (name, symbol) in enumerate(items):
        df = load_data(symbol, "1d", "1y")
        res = analyze(df)
        if not df.empty and "data" in res:
            last = res["data"].iloc[-1]
            rows.append({"السهم": name, "الرمز": symbol, "الإغلاق": round(float(last.Close), 2),
                         "التغير عن الجلسة السابقة %": round(float((last.Close/df.Close.iloc[-2]-1)*100), 2) if len(df)>1 else 0,
                         "RSI": round(float(last.RSI), 1), "الدرجة": res["score"],
                         "الحالة": res["signal"], "الحجم/متوسطه": round(float(last.Volume/last.VOL_AVG20), 2) if pd.notna(last.VOL_AVG20) and last.VOL_AVG20 else 0})
        progress.progress((i+1)/len(items))
    progress.empty()
    return pd.DataFrame(rows)

# ------------------------- صفحات التطبيق -------------------------
if page == "الرادار الرئيسي":
    st.header("🎯 رادار السوق — أفضل 10 قراءات")
    st.write("الترتيب حسب مجموع أدلة الاتجاه والزخم والحجم، وليس حسب تغير يوم واحد.")
    with st.spinner("جارٍ فحص الأسهم المتاحة..."):
        market = scan_market()
    if market.empty:
        st.warning("لم يتم استلام بيانات. قد يكون مزود البيانات متوقفًا أو رموز بعض الأسهم غير متاحة.")
    else:
        market = market.sort_values(["الدرجة", "الحجم/متوسطه"], ascending=False)
        st.dataframe(market.head(10), use_container_width=True, hide_index=True)
        st.subheader("ملخص السوق")
        st.write(f"إيجابي: {int((market['الحالة']=='إيجابي').sum())} | سلبي: {int((market['الحالة']=='سلبي').sum())} | متعارض: {int((market['الحالة']=='متعارض / غير حاسم').sum())}")
        st.caption("القائمة المتاحة هنا مجموعة رموز متابعة أولية، وليست جميع الشركات المقيدة بالبورصة.")

elif page == "تحليل سهم":
    st.header("📈 التحليل الفني الاحترافي")
    name = st.selectbox("اختر السهم", list(STOCKS.keys()))
    tf = st.selectbox("الإطار الزمني", list(TIMEFRAMES.keys()), index=0)
    show_analysis(STOCKS[name], tf)
    if st.button("⭐ إضافة إلى المفضلة"):
        symbol = STOCKS[name]
        if symbol not in st.session_state.favorites:
            st.session_state.favorites.append(symbol)
            write_json(FAV_FILE, st.session_state.favorites)
            st.success("تمت الإضافة إلى المفضلة.")

elif page == "الماسح الكامل":
    st.header("🔎 الماسح الكامل للأسهم المتاحة")
    if st.button("بدء الفحص"):
        with st.spinner("يتم فحص الأسهم..."):
            result = scan_market()
        if not result.empty:
            st.session_state.scan_result = result
    if "scan_result" in st.session_state:
        result = st.session_state.scan_result
        filt = st.multiselect("تصفية الحالة", ["إيجابي","سلبي","متعارض / غير حاسم"], default=["إيجابي","سلبي","متعارض / غير حاسم"])
        st.dataframe(result[result["الحالة"].isin(filt)], use_container_width=True, hide_index=True)
        st.download_button("تنزيل نتائج الفحص CSV", result.to_csv(index=False).encode("utf-8-sig"),
                           "egx_scan.csv", "text/csv")

elif page == "المفضلة":
    st.header("⭐ الأسهم المفضلة")
    if not st.session_state.favorites:
        st.info("لم تضف أسهمًا بعد. افتح تحليل سهم ثم اضغط إضافة إلى المفضلة.")
    for symbol in list(st.session_state.favorites):
        col1, col2, col3 = st.columns([3,1,1])
        col1.write(stock_label(symbol))
        if col2.button("تحليل", key=f"fav_{symbol}"):
            st.session_state.selected_fav = symbol
        if col3.button("حذف", key=f"del_{symbol}"):
            st.session_state.favorites.remove(symbol)
            write_json(FAV_FILE, st.session_state.favorites)
            st.rerun()
    if st.session_state.get("selected_fav"):
        show_analysis(st.session_state.selected_fav)

elif page == "المحفظة":
    st.header("💼 محفظة المتابعة")
    with st.form("portfolio_form"):
        name = st.selectbox("السهم", list(STOCKS.keys()), key="port_stock")
        qty = st.number_input("الكمية", min_value=0.0, value=0.0, step=1.0)
        buy = st.number_input("متوسط سعر الشراء", min_value=0.0, value=0.0, step=0.1)
        submitted = st.form_submit_button("إضافة / تحديث")
    if submitted and qty > 0 and buy > 0:
        sym = STOCKS[name]
        st.session_state.portfolio = [p for p in st.session_state.portfolio if p["symbol"] != sym]
        st.session_state.portfolio.append({"symbol": sym, "qty": qty, "buy": buy})
        write_json(PORT_FILE, st.session_state.portfolio)
        st.success("تم حفظ بيانات المتابعة.")
    if st.session_state.portfolio:
        rows=[]
        for p in st.session_state.portfolio:
            df=load_data(p["symbol"],"1d","5d")
            current=float(df.Close.iloc[-1]) if not df.empty else None
            pnl=(current-p["buy"])*p["qty"] if current is not None else None
            rows.append({"السهم":stock_label(p["symbol"]),"الكمية":p["qty"],"متوسط الشراء":p["buy"],
                         "آخر سعر":current,"ربح/خسارة غير محققة":pnl})
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
        if st.button("مسح بيانات المحفظة"):
            st.session_state.portfolio=[]
            write_json(PORT_FILE, [])
            st.rerun()
    st.caption("المحفظة للمتابعة اليدوية فقط؛ لا يوجد اتصال بحساب تداول ولا تنفيذ أوامر.")

elif page == "خطط التداول":
    st.header("🧭 خطط التداول وإدارة المخاطر")
    with st.form("plan_form"):
        name=st.selectbox("السهم",list(STOCKS.keys()),key="plan_stock")
        capital=st.number_input("رأس المال بالجنيه",min_value=0.0,value=110000.0,step=1000.0)
        entry=st.number_input("سعر الدخول الافتراضي",min_value=0.0,value=0.0,step=0.1)
        stop_pct=st.number_input("وقف الخسارة %",min_value=0.1,value=2.0,step=0.1)
        target1=st.number_input("الهدف الأول %",min_value=0.1,value=5.0,step=0.5)
        target2=st.number_input("الهدف الثاني %",min_value=0.1,value=8.0,step=0.5)
        risk_pct=st.number_input("نسبة المخاطرة من رأس المال %",min_value=0.1,value=1.0,step=0.1)
        save=st.form_submit_button("حساب وحفظ الخطة")
    if save:
        if entry<=0:
            st.error("أدخل سعر دخول أكبر من صفر.")
        else:
            risk_cash=capital*risk_pct/100
            loss_per_share=entry*stop_pct/100
            qty=int(risk_cash/loss_per_share) if loss_per_share>0 else 0
            qty=min(qty,int(capital/entry)) if entry else 0
            plan={"stock":STOCKS[name],"capital":capital,"entry":entry,"stop":entry*(1-stop_pct/100),
                  "target1":entry*(1+target1/100),"target2":entry*(1+target2/100),
                  "qty":qty,"risk_cash":risk_cash,"date":str(date.today())}
            st.session_state.plans.append(plan)
            write_json(PLANS_FILE,st.session_state.plans)
            st.success(f"الكمية النظرية: {qty:,} سهم | قيمة المخاطرة المخططة: {risk_cash:,.2f} جنيه")
            st.write(f"وقف الخسارة: **{plan['stop']:.2f}**")
            st.write(f"الهدف الأول: **{plan['target1']:.2f}**")
            st.write(f"الهدف الثاني: **{plan['target2']:.2f}**")
    if st.session_state.plans:
        st.subheader("الخطط المحفوظة")
        pview=[{"السهم":stock_label(p["stock"]),"التاريخ":p["date"],"الدخول":p["entry"],
                "الوقف":p["stop"],"الهدف 1":p["target1"],"الهدف 2":p["target2"],"الكمية":p["qty"]} for p in st.session_state.plans]
        st.dataframe(pd.DataFrame(pview),use_container_width=True,hide_index=True)
        if st.button("حذف كل الخطط"):
            st.session_state.plans=[]
            write_json(PLANS_FILE,[])
            st.rerun()

elif page == "مختبر الاستراتيجيات":
    st.header("🧪 مختبر الاستراتيجيات")
    st.write("اختبار تاريخي مبسط لاستراتيجية تقاطع المتوسطات. النتائج السابقة لا تضمن النتائج المستقبلية.")
    name=st.selectbox("السهم",list(STOCKS.keys()),key="bt_stock")
    fast=st.slider("المتوسط السريع",5,50,20)
    slow=st.slider("المتوسط البطيء",20,200,50)
    if st.button("تشغيل الاختبار"):
        df=load_data(STOCKS[name],"1d","5y")
        if df.empty or len(df)<slow+5:
            st.error("البيانات غير كافية للاختبار.")
        else:
            x=df.copy()
            x["fast"]=x.Close.ewm(span=fast,adjust=False).mean()
            x["slow"]=x.Close.ewm(span=slow,adjust=False).mean()
            x["signal"]=(x.fast>x.slow).astype(int)
            x["position"]=x.signal.shift(1).fillna(0)
            x["return"]=x.Close.pct_change().fillna(0)
            x["strategy"]=x.position*x["return"]
            x["equity"]=(1+x.strategy).cumprod()
            x["buy_hold"]=(1+x["return"]).cumprod()
            total=(x.equity.iloc[-1]-1)*100
            bh=(x.buy_hold.iloc[-1]-1)*100
            dd=(x.equity/x.equity.cummax()-1).min()*100
            trades=int((x.position.diff()==1).sum())
            a,b,c=st.columns(3)
            a.metric("عائد الاستراتيجية",f"{total:.2f}%")
            b.metric("عائد الاحتفاظ",f"{bh:.2f}%")
            c.metric("أقصى تراجع",f"{dd:.2f}%")
            st.metric("عدد مرات الدخول",trades)
            fig=go.Figure()
            fig.add_trace(go.Scatter(x=x.index,y=x.equity,name="الاستراتيجية"))
            fig.add_trace(go.Scatter(x=x.index,y=x.buy_hold,name="الاحتفاظ"))
            fig.update_layout(template="plotly_dark",height=420,title="منحنى رأس المال الافتراضي")
            st.plotly_chart(fig,use_container_width=True)
            st.caption("هذا نموذج أولي لا يحتسب العمولات أو الانزلاق السعري أو حدود السيولة، ولا يمثل محاكاة تنفيذ واقعية.")

elif page == "التعلم ومختبر الشموع":
    st.header("📚 التعلم ومختبر الشموع")
    st.subheader("قراءة الشمعة")
    st.write("- جسم الشمعة يوضح المسافة بين الافتتاح والإغلاق.")
    st.write("- الظلال توضح مناطق تحرك السعر خارج الجسم.")
    st.write("- لا تُقرأ الشمعة منفردة؛ اربطها بالاتجاه والحجم والدعم والمقاومة.")
    st.subheader("مبادئ المؤشرات")
    st.write("**RSI:** مقياس زخم؛ القراءات المرتفعة لا تعني وحدها وجوب البيع.")
    st.write("**MACD:** يقارن متوسطات متحركة لتقدير الزخم والاتجاه.")
    st.write("**EMA:** متوسط متحرك يعطي وزنًا أكبر للأسعار الأحدث.")
    st.subheader("قواعد الانضباط")
    st.write("1. حدد نقطة إبطال الفكرة قبل الدخول.")
    st.write("2. احسب حجم المركز وفق مقدار الخسارة المقبول.")
    st.write("3. لا تعتبر أي إشارة ضمانًا للربح.")
    st.info("المحتوى تعليمي، ويمكن إضافة فصول الكتاب ومختبر أنماط الشموع لاحقًا.")

st.divider()
st.markdown("""
<div class="small-note">
منصة تحليل ومتابعة تعليمية مستقلة. البيانات من مزود خارجي وقد تتأخر أو تنقطع أو تكون غير مكتملة.
لا تنفذ المنصة صفقات ولا تقدم توصيات استثمارية شخصية. تحقق من الأسعار والبيانات لدى وسيطك قبل اتخاذ أي قرار.
</div>
""", unsafe_allow_html=True)
