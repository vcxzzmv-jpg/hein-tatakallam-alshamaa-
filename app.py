import streamlit as st
import plotly.graph_objects as go

st.set_page_config(
    page_title="حين تتكلم الشمعة",
    layout="wide",
    initial_sidebar_state="collapsed",
)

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

# استبدل القيم التجريبية بناتج دوال التحليل الفعلية لكل فريم
FRAME_DATA = {
    "1 دقيقة": ("عرضي", 52, "side"),
    "5 دقائق": ("هبوط", 28, "down"),
    "10 دقائق": ("عرضي", 50, "side"),
    "15 دقيقة": ("صعود خفيف", 61, "up"),
    "30 دقيقة": ("صعود", 68, "up"),
    "ساعة": ("صعود قوي", 92, "up"),
    "4 ساعات": ("صعود قوي", 93, "up"),
    "اليومي": ("صعود قوي", 92, "up"),
    "الأسبوعي": ("صعود قوي", 94, "up"),
    "الشهري": ("صعود قوي", 96, "up"),
}

DIR_STYLE = {
    "up": ("▲", "#22c55e"),
    "down": ("▼", "#ef4444"),
    "side": ("◄►", "#facc15"),
}

if "page" not in st.session_state:
    st.session_state.page = "الشارت"
if "slots" not in st.session_state:
    st.session_state.slots = ["5 دقائق", "10 دقائق", "15 دقيقة", "30 دقيقة"]
if "active_frame" not in st.session_state:
    st.session_state.active_frame = "5 دقائق"

with st.expander("التحكم في التكبير والفريمات الأربعة", expanded=False):
    c1, c2 = st.columns(2)
    with c1:
        chart_height = st.slider("ارتفاع الشارت", min_value=240, max_value=720, value=360, step=20)
    with c2:
        table_scale = st.slider("تكبير الجدول والبطاقات", min_value=0.85, max_value=1.35, value=1.0, step=0.05)

    st.caption("اختر الفريم المعروض في كل خانة من الخانات الأربع:")
    slot_cols = st.columns(4)
    for i, col in enumerate(slot_cols):
        with col:
            st.session_state.slots[i] = st.selectbox(
                f"خانة {i + 1}",
                ALL_FRAMES,
                index=ALL_FRAMES.index(st.session_state.slots[i]),
                key=f"slot_select_{i}",
            )

    if st.session_state.active_frame not in st.session_state.slots:
        st.session_state.active_frame = st.session_state.slots[0]

st.markdown(f"""
<style>
[data-testid="stSidebar"], [data-testid="collapsedControl"],
header, footer, #MainMenu {{
    display: none !important;
}}
.stApp {{
    background: radial-gradient(circle at top, #0a1836 0%, #030712 75%);
    color: #f8fafc;
    direction: rtl;
    unicode-bidi: plaintext;
}}
.block-container {{
    padding: 0.6rem 0.65rem 4.8rem 0.65rem;
    max-width: 1200px;
}}
.clean-header {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 9px 14px;
    border-radius: 14px;
    background: linear-gradient(90deg, #07132b, #0d2247);
    border: 1px solid #1e40af;
    margin-bottom: 10px;
}}
.score-panel {{
    background: linear-gradient(180deg, rgba(6, 40, 38, 0.9), rgba(7, 16, 36, 0.95));
    border: 1.5px solid #22c55e;
    border-radius: 16px;
    padding: calc(12px * {table_scale}) calc(14px * {table_scale});
    box-shadow: 0 0 18px rgba(34, 197, 94, 0.22);
    text-align: center;
    font-size: calc(0.9rem * {table_scale});
}}
.score-title {{ color: #4ade80; font-size: 1.35em; font-weight: 800; }}
.score-num {{ color: #facc15; font-size: 1.85em; font-weight: 900; margin: 2px 0 8px 0; }}
.metric-row {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: calc(6px * {table_scale}) 2px;
    border-bottom: 1px solid rgba(148, 163, 184, 0.14);
    font-size: 1em;
}}
.metric-row:last-child {{ border-bottom: none; }}
.slots-grid {{
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 8px;
    margin-top: 8px;
}}
.tf-card {{
    background: #071126;
    border: 1px solid #334155;
    border-radius: 12px;
    padding: calc(8px * {table_scale}) 6px;
    text-align: center;
    font-size: calc(0.8rem * {table_scale});
}}
.tf-card.active {{
    border: 2px solid #facc15;
    box-shadow: 0 0 14px rgba(250, 204, 21, 0.35);
}}
.tf-bar {{
    height: 4px;
    border-radius: 99px;
    background: #1e293b;
    margin-top: 6px;
    overflow: hidden;
}}
.tf-fill {{ height: 100%; border-radius: 99px; }}
div[data-testid="stHorizontalBlock"]:has(.nav-anchor) {{
    position: fixed;
    bottom: 0;
    left: 0;
    right: 0;
    background: #060e20;
    border-top: 1px solid #1e293b;
    padding: 0.4rem 0.35rem;
    z-index: 999;
    gap: 0.25rem;
}}
.stButton > button {{
    width: 100%;
    min-height: 44px;
    border-radius: 11px;
    font-size: 0.84rem;
    font-weight: 700;
}}
</style>
""", unsafe_allow_html=True)

st.markdown(f"""
<div class="clean-header">
  <span style="color:#facc15;font-weight:800;font-size:1rem;">حين تتكلم الشمعة</span>
  <span style="border:1px solid #22c55e;border-radius:999px;padding:3px 10px;color:#4ade80;font-size:0.78rem;">
    {st.session_state.active_frame}
  </span>
</div>
""", unsafe_allow_html=True)

if st.session_state.page == "الشارت":
    # مرّر df الفعلي الخاص بالفريم النشط (time, open, high, low, close)
    fig = go.Figure(data=[go.Candlestick(
        x=df["time"],
        open=df["open"],
        high=df["high"],
        low=df["low"],
        close=df["close"],
        increasing_line_color="#22c55e",
        increasing_fillcolor="#16a34a",
        decreasing_line_color="#ef4444",
        decreasing_fillcolor="#dc2626",
        showlegend=False,
    )])
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="#040a18",
        plot_bgcolor="#040a18",
        height=chart_height,
        margin=dict(l=6, r=6, t=10, b=6),
        dragmode="zoom",
        xaxis_rangeslider_visible=False,
        showlegend=False,
        yaxis=dict(side="right", gridcolor="rgba(148,163,184,0.10)"),
        xaxis=dict(gridcolor="rgba(148,163,184,0.06)"),
    )
    st.plotly_chart(
        fig,
        use_container_width=True,
        config={"scrollZoom": True, "displayModeBar": True},
    )

    metrics = [
        ("قوة الاتجاه", 93, "up"),
        ("السيولة", 88, "up"),
        ("العرض والطلب", 50, "side"),
        ("توافق الفريمات", 95, "up"),
        ("الفرصة والمخاطرة", 16, "down"),
    ]
    rows_html = "".join(
        f'<div class="metric-row"><span>{label}</span>'
        f'<b style="color:{DIR_STYLE[d][1]};">{pct}% {DIR_STYLE[d][0]}</b></div>'
        for label, pct, d in metrics
    )
    st.markdown(f"""
    <div class="score-panel">
      <div class="score-title">صعود قوي</div>
      <div class="score-num">92 <span style="font-size:0.55em;color:#e2e8f0;">/ 100</span></div>
      {rows_html}
    </div>
    """, unsafe_allow_html=True)

    cards_html = ""
    for frame in st.session_state.slots:
        state, pct, d = FRAME_DATA[frame]
        arrow, color = DIR_STYLE[d]
        active_cls = "active" if frame == st.session_state.active_frame else ""
        cards_html += (
            f'<div class="tf-card {active_cls}">'
            f'<div style="color:#cbd5e1;">{frame}</div>'
            f'<div style="color:{color};font-weight:700;margin:2px 0;">{state}</div>'
            f'<div style="color:{color};font-weight:800;">{pct}% {arrow}</div>'
            f'<div class="tf-bar"><div class="tf-fill" style="width:{pct}%;background:{color};"></div></div>'
            f'</div>'
        )
    st.markdown(f'<div class="slots-grid">{cards_html}</div>', unsafe_allow_html=True)

    pick_cols = st.columns(4)
    for i, (col, frame) in enumerate(zip(pick_cols, st.session_state.slots)):
        with col:
            if st.button(f"فتح {frame}", key=f"open_slot_{i}"):
                st.session_state.active_frame = frame
                st.rerun()

st.markdown('<div class="nav-anchor"></div>', unsafe_allow_html=True)
nav_items = ["الرئيسية", "الرادار", "الشارت", "المفضلة", "المزيد"]
cols = st.columns(len(nav_items))
for col, label in zip(cols, nav_items):
    with col:
        btn_type = "primary" if st.session_state.page == label else "secondary"
        if st.button(label, key=f"nav_{label}", type=btn_type):
            st.session_state.page = label
            st.rerun()
