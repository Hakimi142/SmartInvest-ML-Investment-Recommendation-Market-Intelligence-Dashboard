import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec

from model import fetch_data, fetch_usd_myr_rate, convert_gold_to_myr_per_gram
from config import GOLD_TICKER, BURSA_STOCKS
from utils import apply_dark_style, dark_legend, BLUE, GRN, RED, YLW, ORG, TXT, PAN, GRD


TRADING_DAYS_PER_YEAR = 252


def compute_portfolio_metrics(gold_returns, stock_returns, weight_gold=0.5):
    w_stock = 1 - weight_gold

    # Combined daily portfolio return
    portfolio_returns = weight_gold * gold_returns + w_stock * stock_returns

    # Annualised return
    annual_return = portfolio_returns.mean() * TRADING_DAYS_PER_YEAR

    # Annualised volatility (risk)
    annual_vol = portfolio_returns.std() * np.sqrt(TRADING_DAYS_PER_YEAR)

    # Sharpe ratio (risk-free rate assumed 3.5% for Malaysia)
    risk_free = 0.035
    sharpe = (annual_return - risk_free) / annual_vol if annual_vol > 0 else 0

    # Correlation between gold and stock
    correlation = gold_returns.corr(stock_returns)

    # Max drawdown
    cumulative = (1 + portfolio_returns).cumprod()
    rolling_max = cumulative.cummax()
    drawdown = (cumulative - rolling_max) / rolling_max
    max_drawdown = drawdown.min()

    return {
        "annual_return":  annual_return,
        "annual_vol":     annual_vol,
        "sharpe":         sharpe,
        "correlation":    correlation,
        "max_drawdown":   max_drawdown,
        "portfolio_returns": portfolio_returns,
        "cumulative":     cumulative,
    }


def chart_cumulative_growth(results, gold_cum):
    fig, ax = plt.subplots(figsize=(10, 3.8))
    apply_dark_style(fig, ax)

    colors = [BLUE, GRN, ORG]
    for i, (name, data) in enumerate(results.items()):
        ax.plot(data["cumulative"].index, data["cumulative"].values,
                color=colors[i], lw=1.4, label=name + " + Gold")

    ax.plot(gold_cum.index, gold_cum.values,
            color=YLW, lw=1.0, ls="--", alpha=0.7, label="Gold only")

    ax.axhline(1.0, color=TXT, lw=0.6, ls="--")
    ax.set_title("Portfolio Cumulative Growth (50% Gold + 50% Stock)", fontsize=9.5, pad=8)
    ax.set_ylabel("Growth of MYR 1.00", fontsize=8)
    dark_legend(ax)
    fig.tight_layout(pad=1.2)
    return fig


def chart_risk_return(results):
    fig, ax = plt.subplots(figsize=(6, 4))
    apply_dark_style(fig, ax)

    colors = [BLUE, GRN, ORG]
    for i, (name, data) in enumerate(results.items()):
        ax.scatter(
            data["annual_vol"] * 100,
            data["annual_return"] * 100,
            color=colors[i], s=120, zorder=5,
        )
        ax.annotate(
            name.split("(")[0].strip(),
            (data["annual_vol"] * 100, data["annual_return"] * 100),
            textcoords="offset points", xytext=(8, 4),
            fontsize=8, color=colors[i],
        )

    ax.set_xlabel("Annual Risk / Volatility (%)", fontsize=8)
    ax.set_ylabel("Annual Return (%)", fontsize=8)
    ax.set_title("Risk vs Return by Portfolio", fontsize=9.5, pad=8)
    ax.axhline(0, color=TXT, lw=0.5, ls="--")
    fig.tight_layout(pad=1.2)
    return fig


def chart_correlation_bar(results):
    fig, ax = plt.subplots(figsize=(5, 3))
    apply_dark_style(fig, ax)

    names = [n.split("(")[0].strip() for n in results.keys()]
    corrs = [d["correlation"] for d in results.values()]
    colors = [GRN if c < 0 else RED if c > 0.6 else YLW for c in corrs]

    bars = ax.barh(names, corrs, color=colors, alpha=0.8, height=0.4)
    for bar, val in zip(bars, corrs):
        ax.text(val + 0.01, bar.get_y() + bar.get_height() / 2,
                f"{val:.3f}", va="center", fontsize=8, color=TXT)

    ax.axvline(0, color=TXT, lw=0.6)
    ax.set_xlim(-1, 1)
    ax.set_title("Correlation with Gold", fontsize=9.5, pad=8)
    ax.set_xlabel("Pearson Correlation", fontsize=8)
    fig.tight_layout(pad=1.2)
    return fig


def render(period, period_label):
    st.markdown(f"""
    <div class="dash-header">
        <h1>Portfolio Recommendation</h1>
        <div class="sub">
            Analyses which stock pairs best with Gold — based on {period_label} of data.
            Equal weight: 50% Gold + 50% Stock.
        </div>
    </div>""", unsafe_allow_html=True)

    # Fetch gold data and convert to MYR/gram
    with st.spinner("Fetching Gold data..."):
        gold_df  = fetch_data(GOLD_TICKER, period)
        usd_myr  = fetch_usd_myr_rate()
        gold_df  = convert_gold_to_myr_per_gram(gold_df, usd_myr)

    if gold_df is None or gold_df.empty:
        st.error("Could not load Gold data. Check internet connection.")
        return

    gold_returns = gold_df["Close"].pct_change().dropna()
    gold_cum     = (1 + gold_returns).cumprod()

    # Fetch each stock and compute portfolio metrics
    results  = {}
    progress = st.progress(0, text="Analysing stocks...")

    for i, (stock_name, stock_ticker) in enumerate(BURSA_STOCKS.items()):
        progress.progress((i + 1) / len(BURSA_STOCKS), text="Analysing " + stock_name + "...")
        stock_df = fetch_data(stock_ticker, period)
        if stock_df is None or stock_df.empty:
            continue

        stock_returns = stock_df["Close"].pct_change().dropna()

        # Align date index between gold and stock
        aligned = pd.concat([gold_returns, stock_returns], axis=1, join="inner")
        aligned.columns = ["gold", "stock"]
        aligned.dropna(inplace=True)

        metrics = compute_portfolio_metrics(aligned["gold"], aligned["stock"])
        results[stock_name] = metrics

    progress.empty()

    if not results:
        st.error("Could not load stock data.")
        return

    # Pick the best pair — highest Sharpe ratio
    best_name = max(results, key=lambda k: results[k]["sharpe"])
    best      = results[best_name]

    # Winner card
    st.markdown('<div class="sec-title">Best Pairing with Gold</div>', unsafe_allow_html=True)

    short_name = best_name.split("(")[0].strip()
    st.markdown(f"""
    <div class="rec-card buy">
        <div class="rec-badge buy">
            <div style="font-size:1rem; font-weight:800;">BEST</div>
            <div style="font-size:0.7rem;">PAIR</div>
        </div>
        <div>
            <div class="rec-headline buy">Gold + {short_name}</div>
            <div class="rec-body">
                This combination gives the highest risk-adjusted return (Sharpe Ratio: <b>{best["sharpe"]:.3f}</b>)
                among the three stocks. The low correlation of <b>{best["correlation"]:.3f}</b> between
                gold and {short_name} means the two assets do not move together — reducing overall
                portfolio risk through diversification.
            </div>
            <div class="rec-stats">
                <div><div class="rs-label">Annual Return</div><div class="rs-val">{best["annual_return"]*100:+.2f}%</div></div>
                <div><div class="rs-label">Annual Risk</div><div class="rs-val">{best["annual_vol"]*100:.2f}%</div></div>
                <div><div class="rs-label">Sharpe Ratio</div><div class="rs-val">{best["sharpe"]:.3f}</div></div>
                <div><div class="rs-label">Correlation</div><div class="rs-val">{best["correlation"]:.3f}</div></div>
                <div><div class="rs-label">Max Drawdown</div><div class="rs-val">{best["max_drawdown"]*100:.2f}%</div></div>
            </div>
        </div>
    </div>""", unsafe_allow_html=True)

    # Comparison table
    st.markdown('<div class="sec-title">All Portfolio Comparisons</div>', unsafe_allow_html=True)

    table_rows = []
    for name, data in results.items():
        table_rows.append({
            "Portfolio":      "Gold + " + name.split("(")[0].strip(),
            "Annual Return":  round(data["annual_return"] * 100, 2),
            "Annual Risk (%)":round(data["annual_vol"] * 100, 2),
            "Sharpe Ratio":   round(data["sharpe"], 3),
            "Correlation":    round(data["correlation"], 3),
            "Max Drawdown (%)": round(data["max_drawdown"] * 100, 2),
        })

    table_df = pd.DataFrame(table_rows).sort_values("Sharpe Ratio", ascending=False)
    st.dataframe(
        table_df.style
            .format({
                "Annual Return":    "{:+.2f}%",
                "Annual Risk (%)":  "{:.2f}%",
                "Sharpe Ratio":     "{:.3f}",
                "Correlation":      "{:.3f}",
                "Max Drawdown (%)": "{:.2f}%",
            })
            .map(lambda v: "color:#34d399" if isinstance(v, float) and v > 0
                      else "color:#f87171" if isinstance(v, float) and v < 0 else "",
                      subset=["Annual Return", "Max Drawdown (%)"]),
        use_container_width=True,
        hide_index=True,
    )

    # Charts
    st.markdown('<div class="sec-title">Cumulative Growth</div>', unsafe_allow_html=True)
    st.markdown('<div class="chart-wrap">', unsafe_allow_html=True)
    st.pyplot(chart_cumulative_growth(results, gold_cum), use_container_width=True)
    st.markdown('</div>', unsafe_allow_html=True)

    col1, col2 = st.columns(2)
    with col1:
        st.markdown('<div class="sec-title">Risk vs Return</div>', unsafe_allow_html=True)
        st.markdown('<div class="chart-wrap">', unsafe_allow_html=True)
        st.pyplot(chart_risk_return(results), use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)
    with col2:
        st.markdown('<div class="sec-title">Correlation with Gold</div>', unsafe_allow_html=True)
        st.markdown('<div class="chart-wrap">', unsafe_allow_html=True)
        st.pyplot(chart_correlation_bar(results), use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)
