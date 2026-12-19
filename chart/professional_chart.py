
# -*- coding: utf-8 -*-

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots


def build_professional_chart(
    df,
    symbol="السهم",
    timeframe="يومي"
):
    required = ["Open", "High", "Low", "Close", "Volume"]

    if df is None or not all(c in df.columns for c in required):
        raise ValueError("بيانات الشارت غير مكتملة")

    data = df.copy().dropna(subset=required)

    if data.empty:
        raise ValueError("لا توجد بيانات لعرضها")

    for col in required:
        data[col] = pd.to_numeric(data[col], errors="coerce")

    data = data.dropna(subset=required)

    if data.empty:
        raise ValueError("بيانات الأسعار غير صالحة")

    data["EMA20"] = data["Close"].ewm(
        span=20, adjust=False
    ).mean()

    data["EMA50"] = data["Close"].ewm(
        span=50, adjust=False
    ).mean()

    x = data.index

    fig = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.035,
        row_heights=[0.78, 0.22],
        subplot_titles=("حركة السعر", "حجم التداول")
    )

    # الشموع اليابانية
    fig.add_trace(
        go.Candlestick(
            x=x,
            open=data["Open"],
            high=data["High"],
            low=data["Low"],
            close=data["Close"],
            name="الشموع",
            increasing_line_color="#00D6A3",
            decreasing_line_color="#FF5263",
            increasing_fillcolor="#00D6A3",
            decreasing_fillcolor="#FF5263"
        ),
        row=1,
        col=1
    )

    # المتوسط المتحرك 20
    fig.add_trace(
        go.Scatter(
            x=x,
            y=data["EMA20"],
            mode="lines",
            name="EMA 20",
            line=dict(color="#F5C451", width=1.5)
        ),
        row=1,
        col=1
    )

    # المتوسط المتحرك 50
    fig.add_trace(
        go.Scatter(
            x=x,
            y=data["EMA50"],
            mode="lines",
            name="EMA 50",
            line=dict(color="#49A6FF", width=1.7)
        ),
        row=1,
        col=1
    )

    # حجم التداول
    volume_colors = [
        "#00D6A3" if c >= o else "#FF5263"
        for o, c in zip(data["Open"], data["Close"])
    ]

    fig.add_trace(
        go.Bar(
            x=x,
            y=data["Volume"],
            name="حجم التداول",
            marker_color=volume_colors,
            opacity=0.75
        ),
        row=2,
        col=1
    )

    fig.update_layout(
        title=dict(
            text=f"{symbol} | {timeframe}",
            x=0.98,
            xanchor="right"
        ),
        template="plotly_dark",
        paper_bgcolor="#0B132B",
        plot_bgcolor="#0B132B",
        font=dict(
            family="Arial",
            color="#FFFFFF",
            size=12
        ),
        height=720,
        margin=dict(l=15, r=15, t=65, b=20),
        hovermode="x unified",
        dragmode="pan",
        xaxis_rangeslider_visible=False,
        showlegend=True,
        legend=dict(
            orientation="h",
            y=1.04,
            x=1,
            xanchor="right"
        ),
        uirevision=f"{symbol}_{timeframe}"
    )

    fig.update_xaxes(
        showgrid=True,
        gridcolor="#263653",
        showspikes=True,
        spikemode="across",
        spikesnap="cursor",
        rangeslider_visible=False
    )

    fig.update_yaxes(
        showgrid=True,
        gridcolor="#263653",
        side="right"
    )

    fig.update_yaxes(
        title_text="الحجم",
        row=2,
        col=1
    )

    fig.update_xaxes(
        title_text="الوقت",
        row=2,
        col=1
    )

    return fig
