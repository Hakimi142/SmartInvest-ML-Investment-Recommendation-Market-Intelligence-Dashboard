import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import matplotlib.patches as mpatches

from utils import apply_dark_style, dark_legend, BG, PAN, GRD, TXT, BLUE, GRN, RED, YLW, ORG

FEATURES = [
    "Open", "High", "Low", "Close", "Volume",
    "RSI", "MACD", "MACD_Signal", "MACD_Hist",
    "BB_Upper", "BB_Lower", "BB_Width",
    "SMA_20", "SMA_50", "EMA_20",
    "Return_1d", "Return_5d", "Return_20d", "Volatility",
]


def chart_price(df: pd.DataFrame, label: str) -> plt.Figure:
    """Line chart with SMA and Bollinger Bands."""
    fig, ax = plt.subplots(figsize=(11, 3.8))
    apply_dark_style(fig, ax)
    d = df.index
    c = df["Close"].squeeze()

    ax.fill_between(d, c, alpha=0.06, color=BLUE)
    ax.plot(d, c,            color=BLUE, lw=1.6, label="Close",  zorder=4)
    ax.plot(d, df["SMA_20"], color=YLW,  lw=0.9, ls="--", alpha=0.85, label="SMA 20")
    ax.plot(d, df["SMA_50"], color=ORG,  lw=0.9, ls="--", alpha=0.85, label="SMA 50")
    ax.fill_between(d, df["BB_Upper"], df["BB_Lower"], alpha=0.05, color=BLUE)
    ax.plot(d, df["BB_Upper"], color=BLUE, lw=0.5, alpha=0.35)
    ax.plot(d, df["BB_Lower"], color=BLUE, lw=0.5, alpha=0.35)

    ax.set_title(f"{label}  ·  Price · SMA · Bollinger Bands", fontsize=9.5, pad=10)
    dark_legend(ax, loc="upper left")
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b '%y"))
    fig.tight_layout(pad=1.2)
    return fig


def chart_candlestick(df: pd.DataFrame, label: str, n: int = 60) -> plt.Figure:
    """Candlestick chart for the last n trading days."""
    df2 = df.tail(n).copy()
    fig, ax = plt.subplots(figsize=(11, 3.8))
    apply_dark_style(fig, ax)

    for i, (_, row) in enumerate(df2.iterrows()):
        o = float(row["Open"])
        h = float(row["High"])
        l = float(row["Low"])
        c = float(row["Close"])
        col = GRN if c >= o else RED
        ax.plot([i, i], [l, h], color=col, lw=0.8, alpha=0.7)
        ax.add_patch(plt.Rectangle((i - 0.3, min(o, c)), 0.6, abs(c - o),
                                   color=col, alpha=0.85))

    tick_step = max(1, n // 8)
    ticks = list(range(0, len(df2), tick_step))
    labels = [df2.index[t].strftime("%d %b") for t in ticks if t < len(df2)]
    ax.set_xticks(ticks[:len(labels)])
    ax.set_xticklabels(labels, fontsize=7, color=TXT)
    ax.set_title(f"{label}  ·  Candlestick (Last {n} Days)", fontsize=9.5, pad=10)

    up_patch = mpatches.Patch(color=GRN, label="Bullish")
    dn_patch = mpatches.Patch(color=RED, label="Bearish")
    dark_legend(ax, handles=[up_patch, dn_patch])
    fig.tight_layout(pad=1.2)
    return fig


def chart_rsi(df: pd.DataFrame) -> plt.Figure:
    """RSI momentum chart with overbought/oversold bands."""
    fig, ax = plt.subplots(figsize=(11, 1.9))
    apply_dark_style(fig, ax)

    ax.plot(df.index, df["RSI"], color=ORG, lw=1.2)
    ax.axhline(70, color=RED, lw=0.8, ls="--", alpha=0.6)
    ax.axhline(30, color=GRN, lw=0.8, ls="--", alpha=0.6)
    ax.fill_between(df.index, df["RSI"], 70, where=(df["RSI"] >= 70), alpha=0.12, color=RED)
    ax.fill_between(df.index, df["RSI"], 30, where=(df["RSI"] <= 30), alpha=0.12, color=GRN)
    ax.text(df.index[-1], 72, " Overbought", color=RED, fontsize=6.5, va="bottom")
    ax.text(df.index[-1], 28, " Oversold",   color=GRN, fontsize=6.5, va="top")
    ax.set_ylim(0, 100)
    ax.set_title("RSI (14)", fontsize=9, pad=6)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b '%y"))
    fig.tight_layout(pad=1.0)
    return fig


def chart_macd(df: pd.DataFrame) -> plt.Figure:
    """MACD line, signal line, and histogram."""
    fig, ax = plt.subplots(figsize=(11, 1.9))
    apply_dark_style(fig, ax)

    ax.plot(df.index, df["MACD"],        color=BLUE, lw=1.2, label="MACD")
    ax.plot(df.index, df["MACD_Signal"], color=ORG,  lw=1.0, label="Signal")
    cols = [GRN if v >= 0 else RED for v in df["MACD_Hist"]]
    ax.bar(df.index, df["MACD_Hist"], color=cols, alpha=0.45, width=1.8)
    ax.axhline(0, color=GRD, lw=0.8)
    ax.set_title("MACD", fontsize=9, pad=6)
    dark_legend(ax)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b '%y"))
    fig.tight_layout(pad=1.0)
    return fig


def chart_predictions(y_test: np.ndarray, y_pred: np.ndarray, label: str) -> plt.Figure:
    """Actual vs Predicted price on the test set."""
    fig, ax = plt.subplots(figsize=(7, 3.5))
    apply_dark_style(fig, ax)

    x = np.arange(len(y_test))
    ax.plot(x, y_test, color=BLUE, lw=1.4, label="Actual",    alpha=0.9)
    ax.plot(x, y_pred, color=GRN,  lw=1.1, label="Predicted", alpha=0.85, ls="--")
    ax.fill_between(x, y_test, y_pred, alpha=0.06, color=GRN)
    ax.set_title(f"{label}  ·  Actual vs Predicted", fontsize=9.5, pad=8)
    ax.set_xlabel("Test Samples", fontsize=8)
    dark_legend(ax)
    fig.tight_layout(pad=1.2)
    return fig


def chart_feature_importance(model, top_n: int = 10) -> plt.Figure:
    """Horizontal bar chart of top Random Forest feature importances."""
    imp = pd.Series(model.feature_importances_, index=FEATURES).nlargest(top_n).sort_values()
    fig, ax = plt.subplots(figsize=(6, 3.8))
    apply_dark_style(fig, ax)

    bars = ax.barh(imp.index, imp.values, color=BLUE, alpha=0.8, height=0.6)
    for bar, val in zip(bars, imp.values):
        ax.text(val + 0.001, bar.get_y() + bar.get_height() / 2,
                f"{val:.3f}", va="center", ha="left", color=TXT, fontsize=6.5)
    ax.set_title("Feature Importance · Random Forest", fontsize=9.5, pad=8)
    ax.set_xlabel("Importance", fontsize=7.5)
    fig.tight_layout(pad=1.2)
    return fig

