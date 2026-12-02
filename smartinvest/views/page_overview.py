# views/page_overview.py
# Shows a quick price snapshot of all tracked assets and prediction summary from SQLite

import streamlit as st
import pandas as pd
import yfinance as yf

from model import fetch_usd_myr_rate
from database import get_all_predictions_summary
from config import BURSA_STOCKS, GOLD_TICKER


def fetch_latest_price(ticker):
    # Fetch 3 months so there is enough data for indicators to compute
    try:
        df = yf.download(ticker, period="3mo", auto_adjust=True, progress=False)
        if df is None or df.empty:
            return None
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        close = float(df["Close"].iloc[-1])
        prev  = float(df["Close"].iloc[-2])
        vol   = float(df["Volume"].iloc[-1]) if "Volume" in df.columns else 0
        chg   = (close - prev) / prev * 100
        return close, chg, vol
    except Exception:
        return None


def render(period):
    st.markdown("""
    <div class="dash-header">
        <h1>Market Overview</h1>
        <div class="sub">Live price snapshot of all tracked assets — Yahoo Finance API + SQLite</div>
    </div>""", unsafe_allow_html=True)

    # Fetch live USD/MYR rate to convert gold price
    usd_myr = fetch_usd_myr_rate()
    GRAMS_PER_TROY_OZ = 31.1035

    all_assets = (
        [(GOLD_TICKER, "Gold (XAU/MYR per gram)", "MYR", "gold")] +
        [(ticker, name.split("(")[0].strip(), "MYR", "stock")
         for name, ticker in BURSA_STOCKS.items()]
    )

    st.markdown('<div class="sec-title">Asset Snapshot</div>', unsafe_allow_html=True)

    rows = []
    progress = st.progress(0, text="Loading market data...")

    for i, (ticker, label, currency, asset_type) in enumerate(all_assets):
        progress.progress((i + 1) / len(all_assets), text="Fetching " + label + "...")
        result = fetch_latest_price(ticker)
        if result is None:
            continue
        close, chg, vol = result

        # Convert gold from USD/oz to MYR/gram
        if asset_type == "gold":
            close = close * usd_myr / GRAMS_PER_TROY_OZ

        rows.append({
            "Asset":    label,
            "Ticker":   ticker,
            "Currency": currency,
            "Price":    round(close, 4),
            "Change %": round(chg, 2),
            "Volume":   int(vol),
            "Status":   "Up" if chg > 0 else "Down",
        })

    progress.empty()

    if rows:
        summary_df = pd.DataFrame(rows)
        st.dataframe(
            summary_df.style
                .map(
                    lambda v: "color:#34d399" if isinstance(v, float) and v > 0
                    else "color:#f87171" if isinstance(v, float) and v < 0
                    else "",
                    subset=["Change %"],
                )
                .format({
                    "Price":    "{:.4f}",
                    "Change %": "{:+.2f}%",
                    "Volume":   "{:,}",
                }),
            use_container_width=True,
            height=220,
        )
    else:
        st.warning("Could not load asset prices. Check your internet connection.")

    # Prediction summary pulled from SQLite
    st.markdown('<div class="sec-title">Prediction Summary <span class="sql-badge">FROM SQLite</span></div>',
                unsafe_allow_html=True)

    pred_summary = get_all_predictions_summary()
    if not pred_summary.empty:
        st.dataframe(pred_summary, use_container_width=True)
    else:
        st.info("No predictions saved yet. Visit the Gold or Bursa pages first.")
