import json
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(
    page_title="حين تتكلم الشمعة",
    layout="wide",
    initial_sidebar_state="collapsed",
)

DATA_DIR = Path("candle_brain_data")
DATA_DIR.mkdir(exist_ok=True)
WEIGHTS_FILE = DATA_DIR / "weights.json"
PREV_WEIGHTS_FILE = DATA_DIR / "prev_weights.json"
SIGNALS_FILE = DATA_DIR / "signals_log.csv"
FAVORITES_FILE = DATA_DIR / "favorites.json"

ALL_FRAMES = [
    "1 دقيقة",
    "5 دقائق",
    "10 دقائق",
    "15 دقيقة",
    "30 دقيقة",
    "ساعة",
    "4 ساعات",
    "اليومي",
    "الأسبوعي",
    "الشهري",
]

FRAME_RULES = {
    "1 دقيقة": "1min",
    "5 دقائق": "5min",
    "10 دقائق": "10min",
    "15 دقيقة": "15min",
    "30 دقيقة": "30min",
    "ساعة": "1h",
    "4 ساعات": "4h",
    "اليومي": "1D",
    "الأسبوعي": "1W",
    "الشهري": "1ME",
}

DEFAULT_WEIGHTS = {
    "trend": 0.30,
    "liquidity": 0.22,
    "supply_demand": 0.18,
    "mtf_alignment": 0.20,
    "risk_reward": 0.10,
}

METRIC_LABELS = {
    "trend": "قوة الاتجاه",
    "liquidity": "السيولة",
    "supply_demand": "العرض والطلب",
    "mtf_alignment": "توافق الفريمات",
    "risk_reward": "الفرصة والمخاطرة",
}


def load_json(path: Path, fallback):
    if path.exists():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return fallback
    return fallback


def save_json(path: Path, payload) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def load_signals() -> pd.DataFrame:
    cols = [
        "timestamp",
        "frame",
        "score",
        "direction",
        "trend",
        "liquidity",
        "supply_demand",
        "mtf_alignment",
        "risk_reward",
        "net_return",
    ]
    if SIGNALS_FILE.exists():
        try:
            data = pd.read_csv(SIGNALS_FILE)
            if set(cols).issubset(data.columns):
                return data
        except Exception:
            pass
    return pd.DataFrame(columns=cols)


def append_signal(row: dict) -> None:
    data = load_signals()
    data = pd.concat([data, pd.DataFrame([row])], ignore_index=True)
    data.to_csv(SIGNALS_FILE, index=False)


def classify_direction(pct: float, bull_cut: float = 60.0, bear_cut: float = 40.0):
    if pct >= bull_cut:
        return "up", "▲", "#22c55e", "صاعد"
    if pct <= bear_cut:
        return "down", "▼", "#ef4444", "هابط"
    return "side", "◄►", "#facc15", "عرضي"


def resample_candles(df_base: pd.DataFrame, rule: str) -> pd.DataFrame:
    work = df_base.copy()
    work["time"] = pd.to_datetime(work["time"])
    work = work.set_index("time").sort_index()
    agg = {
        "open": "first",
        "high": "max",
        "low": "min",
        "close": "last",
    }
    if "volume" in work.columns:
        agg["volume"] = "sum"
    return work.resample(rule).agg(agg).dropna(subset=["open", "close"]).reset_index()


@st.cache_data(ttl=120)
def generate_base_5m(seed: int = 42, bars: int = 900) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    times = pd.date_range(end=datetime.now().replace(second=0, microsecond=0), periods=bars, freq="5min")
    steps = rng.normal(loc=0.015, scale=0.14, size=bars)
    close = 30.0 + np.cumsum(steps)
    open_ = np.roll(close, 1)
    open_[0] = close[0] - 0.04
    spread = rng.uniform(0.03, 0.16, size=bars)
    high = np.maximum(open_, close) + spread
    low = np.minimum(open_, close) - spread
    volume = rng.integers(1200, 18000, size=bars)
    return pd.DataFrame(
        {
            "time": times,
            "open": np.round(open_, 3),
            "high": np.round(high, 3),
            "low": np.round(low, 3),
            "close": np.round(close, 3),
            "volume": volume,
        }
    )


def get_frame_candles(frame_name: str, base_5m: pd.DataFrame) -> pd.DataFrame:
    if frame_name == "5 دقائق":
        return base_5m.tail(70).reset_index(drop=True)
    if frame_name == "10 دقائق":
        return resample_candles(base_5m, "10min").tail(70).reset_index(drop=True)
    if frame_name == "1 دقيقة":
        out = base_5m.tail(70).copy().reset_index(drop=True)
        out["time"] = pd.date_range(end=out["time"].iloc[-1], periods=len(out), freq="1min")
        return out
    rule = FRAME_RULES[frame_name]
    resampled = resample_candles(base_5m, rule)
    if len(resampled) < 25:
        out = base_5m.tail(70).copy().reset_index(drop=True)
        out["time"] = pd.date_range(end=out["time"].iloc[-1], periods=len(out), freq=rule)
        return out
    return resampled.tail(70).reset_index(drop=True)


def evaluate_candles(candles: pd.DataFrame, weights: dict) -> dict:
    close = candles["close"].astype(float)
    vol = candles["volume"].astype(float) if "volume" in candles.columns else pd.Series(np.ones(len(candles)))
    ema_fast = close.ewm(span=8, adjust=False).mean().iloc[-1]
    ema_slow = close.ewm(span=21, adjust=False).mean().iloc[-1]
    trend_raw = 50.0 + ((ema_fast - ema_slow) / max(ema_slow, 1e-6)) * 3200.0
    trend = float(np.clip(trend_raw, 5, 98))

    recent_vol = vol.tail(8).mean()
    avg_vol = max(vol.mean(), 1e-6)
    signed_move = 1.0 if close.iloc[-1] >= close.iloc[-6] else -1.0
    liquidity = float(np.clip(50.0 + signed_move * ((recent_vol / avg_vol) * 28.0), 5, 98))

    hi = candles["high"].tail(30).max()
    lo = candles["low"].tail(30).min()
    pos = (close.iloc[-1] - lo) / max(hi - lo, 1e-6)
    supply_demand = float(np.clip(pos * 100.0, 5, 98))

    up_ratio = (close.diff().tail(14) > 0).mean() * 100.0
    mtf_alignment = float(np.clip(up_ratio, 5, 98))

    volatility = (candles["high"] - candles["low"]).tail(14).mean() / max(close.iloc[-1], 1e-6)
    risk_reward = float(np.clip(100.0 - volatility * 4200.0, 5, 98))

    metrics = {
        "trend": round(trend),
        "liquidity": round(liquidity),
        "supply_demand": round(supply_demand),
        "mtf_alignment": round(mtf_alignment),
        "risk_reward": round(risk_reward),
    }
    score = round(sum(metrics[k] * weights[k] for k in weights))
    d_key, arrow, color, state_word = classify_direction(score)
    if score >= 75:
        state_word = "صعود قوي"
    elif score <= 28:
        state_word = "هبوط قوي"

    return {
        "score": score,
        "dir": d_key,
        "arrow": arrow,
        "color": color,
        "state": state_word,
        "metrics": metrics,
    }


def propose_weight_update(
    history_df: pd.DataFrame,
    current_weights: dict,
    max_step: float = 0.05,
    min_samples: int = 20,
) -> dict:
    if len(history_df) < min_samples:
        return {
            "ready": False,
            "reason": f"يلزم {min_samples} إشارة مسجلة على الأقل (المتوفر: {len(history_df)})",
            "proposed": current_weights,
        }

    split = int(len(history_df) * 0.7)
    train_df = history_df.iloc[:split]
    test_df = history_df.iloc[split:]
    wins = train_df[train_df["net_return"] > 0]
    losses = train_df[train_df["net_return"] <= 0]
    if wins.empty or losses.empty:
        return {
            "ready": False,
            "reason": "يلزم وجود نتائج موجبة وسالبة معًا للمقارنة",
            "proposed": current_weights,
        }

    raw = {}
    for k, w in current_weights.items():
        edge = (wins[k].mean() - losses[k].mean()) / 100.0
        step = max(-max_step, min(max_step, edge * 0.15))
        raw[k] = max(0.05, w + step)

    total = sum(raw.values())
    proposed = {k: round(v / total, 4) for k, v in raw.items()}

    def hit_rate(frame: pd.DataFrame, w_map: dict) -> float:
        s = sum(frame[k] * w_map[k] for k in w_map)
        picked = frame[s >= 60]
        if picked.empty:
            return 0.0
        return round(float((picked["net_return"] > 0).mean() * 100), 1)

    old_rate = hit_rate(test_df, current_weights)
    new_rate = hit_rate(test_df, proposed)
    return {
        "ready": new_rate > old_rate,
        "old_rate": old_rate,
        "new_rate": new_rate,
        "proposed": proposed,
        "reason": "الأوزان الجديدة تفوّقت في الاختبار الأمامي" if new_rate > old_rate else "الأوزان الحالية ما زالت أفضل في الاختبار الأمامي",
    }


if "page" not in st.session_state:
    st.session_state.page = "الشارت"
if "slots" not in st.session_state:
    st.session_state.slots = ["5 دقائق", "10 دقائق", "15 دقيقة", "30 دقيقة"]
if "active_frame" not in st.session_state:
    st.session_state.active_frame = "5 دقائق"
if "chart_height" not in st.session_state:
    st.session_state.chart_height = 340
if "table_scale" not in st.session_state:
    st.session_state.table_scale = 1.0
if "weights" not in st.session_state:
    st.session_state.weights = load_json(WEIGHTS_FILE, DEFAULT_WEIGHTS)
if "favorites" not in st.session_state:
    st.session_state.favorites = load_json(FAVORITES_FILE, ["5 دقائق", "10 دقائق"])

scale = st.session_state.table_scale

css_parts = [
    '<meta name="google" content="notranslate">',
    "<style>",
    '[data-testid="stSidebar"], [data-testid="collapsedControl"], header, footer, #MainMenu { display: none !important; }',
    ".stApp { background: radial-gradient(circle at top, #0a1836 0%, #030712 75%); color: #f8fafc; direction: rtl; unicode-bidi: plaintext; }",
    ".block-container { padding: 0.55rem 0.65rem 4.9rem 0.65rem; max-width: 1180px; }",
    ".app-header { display: flex; justify-content: space-between; align-items: center; padding: 9px 14px; border-radius: 14px; background: linear-gradient(90deg, #07132b, #0d2247); border: 1px solid #1e40af; margin-bottom: 8px; }",
    f".score-panel {{ background: linear-gradient(180deg, rgba(6, 40, 38, 0.90), rgba(7, 16, 36, 0.96)); border: 1.5px solid #22c55e; border-radius: 16px; padding: calc(12px * {scale}) calc(14px * {scale}); box-shadow: 0 0 18px rgba(34, 197, 94, 0.22); text-align: center; font-size: calc(0.92rem * {scale}); margin-top: 6px; }}",
