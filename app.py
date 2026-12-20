import json
from datetime import datetime
from pathlib import Path
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="حين تتكلم الشمعة", layout="wide", initial_sidebar_state="collapsed")

DATA_DIR = Path("candle_brain_data")
DATA_DIR.mkdir(exist_ok=True)
WEIGHTS_FILE = DATA_DIR / "weights.json"
PREV_FILE = DATA_DIR / "prev_weights.json"
LOG_FILE = DATA_DIR / "signals_log.csv"
FAV_FILE = DATA_DIR / "favorites.json"

ALL_FRAMES = ["1 دقيقة", "5 دقائق", "10 دقائق", "15 دقيقة", "30 دقيقة", "ساعة", "4 ساعات", "اليومي", "الأسبوعي", "الشهري"]
RULES = {"1 دقيقة": "1min", "5 دقائق": "5min", "10 دقائق": "10min", "15 دقيقة": "15min", "30 دقيقة": "30min", "ساعة": "1h", "4 ساعات": "4h", "اليومي": "1D", "الأسبوعي": "1W", "الشهري": "1ME"}
DEF_W = {"trend": 0.30, "liquidity": 0.22, "supply_demand": 0.18, "mtf_alignment": 0.20, "risk_reward": 0.10}
LABELS = {"trend": "قوة الاتجاه", "liquidity": "السيولة", "supply_demand": "العرض والطلب", "mtf_alignment": "توافق الفريمات", "risk_reward": "الفرصة والمخاطرة"}

def load_json(p, fb):
    try:
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else fb
    except Exception:
        return fb

def save_json(p, data):
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

def load_log():
    cols = ["timestamp", "frame", "score", "direction", "trend", "liquidity", "supply_demand", "mtf_alignment", "risk_reward", "net_return"]
    if LOG_FILE.exists():
        try:
            d = pd.read_csv(LOG_FILE)
            if set(cols).issubset(d.columns):
                return d
        except Exception:
            pass
    return pd.DataFrame(columns=cols)

def dir_info(pct):
    if pct >= 60:
        return "up", "▲", "#22c55e", "صاعد"
    if pct <= 40:
        return "down", "▼", "#ef4444", "هابط"
    return "side", "◄►", "#facc15", "عرضي"

def resample_df(df_in, rule):
    w = df_in.copy()
    w["time"] = pd.to_datetime(w["time"])
    w = w.set_index("time").sort_index()
    agg = {"open": "first", "high": "max", "low": "min", "close": "last"}
    if "volume" in w.columns:
        agg["volume"] = "sum"
    return w.resample(rule).agg(agg).dropna(subset=["open", "close"]).reset_index()

@st.cache_data(ttl=120)
def base_5m_data():
    rng = np.random.default_rng(42)
    bars = 900
    t = pd.date_range(end=datetime.now().replace(second=0, microsecond=0), periods=bars, freq="5min")
    c = 30.0 + np.cumsum(rng.normal(0.015, 0.14, bars))
    o = np.roll(c, 1)
    o[0] = c[0] - 0.04
    sp = rng.uniform(0.03, 0.16, bars)
    return pd.DataFrame({"time": t, "open": np.round(o, 3), "high": np.round(np.maximum(o, c) + sp, 3), "low": np.round(np.minimum(o, c) - sp, 3), "close": np.round(c, 3), "volume": rng.integers(1200, 18000, bars)})

def frame_df(name, b5):
    if name == "5 دقائق":
        return b5.tail(70).reset_index(drop=True)
    if name == "10 دقائق":
        return resample_df(b5, "10min").tail(70).reset_index(drop=True)
    rule = RULES[name]
    out = resample_df(b5, rule) if name != "1 دقيقة" else b5.tail(70).copy().reset_index(drop=True)
    if len(out) < 25:
        out = b5.tail(70).copy().reset_index(drop=True)
        out["time"] = pd.date_range(end=out["time"].iloc[-1], periods=len(out), freq=rule)
    return out.tail(70).reset_index(drop=True)

def eval_df(cdf, w):
    c = cdf["close"].astype(float)
    v = cdf["volume"].astype(float)
    ef = c.ewm(span=8, adjust=False).mean().iloc[-1]
    es = c.ewm(span=21, adjust=False).mean().iloc[-1]
    trend = round(float(np.clip(50 + ((ef - es) / max(es, 1e-6)) * 3200, 5, 98)))
    sgn = 1.0 if c.iloc[-1] >= c.iloc[-6] else -1.0
    liq = round(float(np.clip(50 + sgn * (v.tail(8).mean() / max(v.mean(), 1e-6)) * 28, 5, 98)))
    hi, lo = cdf["high"].tail(30).max(), cdf["low"].tail(30).min()
    sd = round(float(np.clip(((c.iloc[-1] - lo) / max(hi - lo, 1e-6)) * 100, 5, 98)))
    mtf = round(float(np.clip((c.diff().tail(14) > 0).mean() * 100, 5, 98)))
    volat = (cdf["high"] - cdf["low"]).tail(14).mean() / max(c.iloc[-1], 1e-6)
    rr = round(float(np.clip(100 - volat * 4200, 5, 98)))
    m = {"trend": trend, "liquidity": liq, "supply_demand": sd, "mtf_alignment": mtf, "risk_reward": rr}
    sc = round(sum(m[k] * w[k] for k in w))
    dk, arr, col, word = dir_info(sc)
    if sc >= 75:
        word = "صعود قوي"
    elif sc <= 28:
        word = "هبوط قوي"
    return {"score": sc, "dir": dk, "arrow": arr, "color": col, "state": word, "metrics": m}

def propose_w(hist, cur_w):
    if len(hist) < 20:
        return False, "يلزم 20 إشارة مسجلة على الأقل (المتوفر: " + str(len(hist)) + ")", cur_w
    sp = int(len(hist) * 0.7)
    tr, te = hist.iloc[:sp], hist.iloc[sp:]
    wins, losses = tr[tr["net_return"] > 0], tr[tr["net_return"] <= 0]
    if wins.empty or losses.empty:
        return False, "يلزم وجود نتائج موجبة وسالبة للمقارنة", cur_w
    raw = {k: max(0.05, w + max(-0.05, min(0.05, ((wins[k].mean() - losses[k].mean()) / 100.0) * 0.15))) for k, w in cur_w.items()}
    tot = sum(raw.values())
    prop = {k: round(v / tot, 4) for k, v in raw.items()}
    def hr(fr, wm):
        pk = fr[sum(fr[k] * wm[k] for k in wm) >= 60]
        return 0.0 if pk.empty else round(float((pk["net_return"] > 0).mean() * 100), 1)
    ok = hr(te, prop) > hr(te, cur_w)
    msg = "الأوزان الجديدة تفوّقت في الاختبار الأمامي" if ok else "الأوزان الحالية ما زالت أفضل"
    return ok, msg, prop

st.session_state.setdefault("page", "الشارت")
st.session_state.setdefault("slots", ["5 دقائق", "10 دقائق", "15 دقيقة", "30 دقيقة"])
st.session_state.setdefault("active_frame", "5 دقائق")
st.session_state.setdefault("chart_h", 340)
st.session_state.setdefault("t_scale", 1.0)
st.session_state.setdefault("weights", load_json(WEIGHTS_FILE, DEF_W))
st.session_state.setdefault("favs", load_json(FAV_FILE, ["5 دقائق", "10 دقائق"]))

s = str(st.session_state.t_scale)
css = "<meta name='google' content='notranslate'><style>[data-testid='stSidebar'],[data-testid='collapsedControl'],header,footer,#MainMenu{display:none!important}.stApp{background:radial-gradient(circle at top,#0a1836 0%,#030712 75%);color:#f8fafc;direction:rtl;unicode-bidi:plaintext}.block-container{padding:.55rem .65rem 4.9rem;max-width:1180px}.hd{display:flex;justify-content:space-between;align-items:center;padding:9px 14px;border-radius:14px;background:linear-gradient(90deg,#07132b,#0d2247);border:1px solid #1e40af;margin-bottom:8px}.sp{background:linear-gradient(180deg,rgba(6,40,38,.9),rgba(7,16,36,.96));border:1.5px solid #22c55e;border-radius:16px;padding:calc(12px*S) calc(14px*S);box-shadow:0 0 18px rgba(34,197,94,.22);text-align:center;font-size:calc(.92rem*S);margin-top:6px}.mr{display:flex;justify-content:space-between;padding:calc(6px*S) 2px;border-bottom:1px solid rgba(148,163,184,.14)}.mr:last-child{border-bottom:none}.sg{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:7px;margin-top:8px}.tc{background:#071126;border:1px solid #334155;border-radius:12px;padding:calc(8px*S) 5px;text-align:center;font-size:calc(.78rem*S)}.tc.on{border:2px solid #facc15;box-shadow:0 0 14px rgba(250,204,21,.35)}.tb{height:4px;border-radius:99px;background:#1e293b;margin-top:6px;overflow:hidden}.kg{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;margin:8px 0}.kb{background:#071126;border:1px solid #1e3a8a;border-radius:12px;padding:10px 8px;text-align:center}div[data-testid='stHorizontalBlock']:has(.nav-anchor){position:fixed;bottom:0;left:0;right:0;background:#060e20;border-top:1px solid #1e293b;padding:.4rem .3rem;z-index:999;gap:.25rem}.stButton>button{width:100%;min-height:42px;border-radius:11px;font-size:.8rem;font-weight:700;padding:.25rem .15rem}</style>".replace("S", s)
st.markdown(css, unsafe_allow_html=True)

b5 = base_5m_data()
res_all = {f: eval_df(frame_df(f, b5), st.session_state.weights) for f in ALL_FRAMES}
st.markdown("<div class='hd'><span style='color:#facc15;font-weight:800'>حين تتكلم الشمعة</span><span style='border:1px solid #22c55e;border-radius:999px;padding:3px 10px;color:#4ade80;font-size:.78rem'>" + st.session_state.active_frame + "</span></div>", unsafe_allow_html=True)

pg = st.session_state.page
if pg == "الشارت":
    with st.expander("التحكم في التكبير والفريمات الأربعة", expanded=False):
        c1, c2 = st.columns(2)
        st.session_state.chart_h = c1.slider("ارتفاع الشارت", 240, 720, st.session_state.chart_h, 20)
        st.session_state.t_scale = c2.slider("تكبير الجدول والبطاقات", 0.85, 1.35, st.session_state.t_scale, 0.05)
        scols = st.columns(4)
        for i, col in enumerate(scols):
            st.session_state.slots[i] = col.selectbox("خانة " + str(i + 1), ALL_FRAMES, index=ALL_FRAMES.index(st.session_state.slots[i]), key="sl_" + str(i))
        if st.session_state.active_frame not in st.session_state.slots:
            st.session_state.active_frame = st.session_state.slots[0]
    dfa = frame_df(st.session_state.active_frame, b5)
    ra = res_all[st.session_state.active_frame]
    fig = go.Figure(data=[go.Candlestick(x=dfa["time"], open=dfa["open"], high=dfa["high"], low=dfa["low"], close=dfa["close"], increasing_line_color="#22c55e", increasing_fillcolor="#16a34a", decreasing_line_color="#ef4444", decreasing_fillcolor="#dc2626", showlegend=False)])
    fig.update_layout(template="plotly_dark", paper_bgcolor="#040a18", plot_bgcolor="#040a18", height=st.session_state.chart_h, margin=dict(l=6, r=6, t=10, b=6), dragmode="zoom", xaxis_rangeslider_visible=False, showlegend=False, yaxis=dict(side="right", gridcolor="rgba(148,163,184,.1)"), xaxis=dict(gridcolor="rgba(148,163,184,.06)"))
    st.plotly_chart(fig, use_container_width=True, config={"scrollZoom": True, "displayModeBar": True})
    rows = "".join("<div class='mr'><span>" + lbl + "</span><b style='color:" + dir_info(ra["metrics"][k])[2] + "'>" + str(ra["metrics"][k]) + "% " + dir_info(ra["metrics"][k])[1] + "</b></div>" for k, lbl in LABELS.items())
