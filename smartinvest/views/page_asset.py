import streamlit as st
import pandas as pd

from model import fetch_data, train_model, get_recommendation
from database import save_price_history, save_prediction, get_prediction_history
from charts import (
    chart_price, chart_candlestick,
    chart_rsi, chart_macd,
    chart_predictions, chart_feature_importance,
)


def render(ticker, label, currency, period, period_label, gold_myr_rate=None):
    # Fetch data from Yahoo Finance
    with st.spinner("Loading market data..."):
        df = fetch_data(ticker, period)

    if df is None or df.empty:
        st.error("Could not retrieve data for " + ticker + ". Check your internet connection.")
        return

    # If this is gold, convert prices from USD/oz to MYR/gram
    if gold_myr_rate is not None:
        from model import convert_gold_to_myr_per_gram
        df = convert_gold_to_myr_per_gram(df, gold_myr_rate)

    # Train Random Forest model
    with st.spinner("Training prediction model..."):
        model, mae, r2, mape, y_test, y_pred, next_price = train_model(df)

    # Calculate key values
    current_price = float(df["Close"].iloc[-1])
    prev_price    = float(df["Close"].iloc[-2])
    price_change  = current_price - prev_price
    change_pct    = price_change / prev_price * 100
    rsi           = float(df["RSI"].iloc[-1])
    rec, pred_pct = get_recommendation(current_price, next_price, rsi)

    # Save to SQLite database
    save_price_history(ticker, df)
    save_prediction(ticker, current_price, next_price, pred_pct, rec, mae, r2, mape)

    # Page header
    st.markdown(f"""
    <div class="dash-header">
        <h1>{label}</h1>
        <span class="ticker-badge">{ticker}</span>
        <span class="sql-badge">Saved to SQLite</span>
    </div>""", unsafe_allow_html=True)

    # KPI cards
    sign    = "+" if price_change >= 0 else ""
    chg_cls = "pos" if price_change >= 0 else "neg"
    pct_cls = "pos" if pred_pct >= 0 else "neg"
    rsi_lbl = "Overbought" if rsi > 70 else ("Oversold" if rsi < 30 else "Neutral")
    rsi_cls = "neg" if rsi > 70 else ("pos" if rsi < 30 else "neu")
    r2_lbl  = "Strong" if r2 >= 0.7 else ("Moderate" if r2 >= 0.5 else "Weak")
    r2_cls  = "pos" if r2 >= 0.7 else ("neu" if r2 >= 0.5 else "neg")

    acc_pred = "accent-green" if pred_pct >= 0 else "accent-red"
    acc_rsi  = "accent-red" if rsi > 70 else ("accent-green" if rsi < 30 else "")
    acc_r2   = "accent-green" if r2 >= 0.7 else ""

    st.markdown(f"""
    <div class="kpi-grid">
        <div class="kpi-card">
            <div class="kpi-label">Current Price</div>
            <div class="kpi-value">{currency} {current_price:,.4f}</div>
            <div class="kpi-delta-{chg_cls}">{sign}{price_change:.4f} ({sign}{change_pct:.2f}%)</div>
        </div>
        <div class="kpi-card {acc_pred}">
            <div class="kpi-label">Predicted (Next Day)</div>
            <div class="kpi-value">{currency} {next_price:,.4f}</div>
            <div class="kpi-delta-{pct_cls}">{'+' if pred_pct >= 0 else ''}{pred_pct:.2f}% forecast</div>
        </div>
        <div class="kpi-card {acc_rsi}">
            <div class="kpi-label">RSI (14-day)</div>
            <div class="kpi-value">{rsi:.1f}</div>
            <div class="kpi-delta-{rsi_cls}">{rsi_lbl}</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-label">Model MAE</div>
            <div class="kpi-value">{currency} {mae:,.4f}</div>
            <div class="kpi-delta-neu">Mean Absolute Error</div>
        </div>
        <div class="kpi-card {acc_r2}">
            <div class="kpi-label">Model R² Score</div>
            <div class="kpi-value">{r2:.4f}</div>
            <div class="kpi-delta-{r2_cls}">{r2_lbl} fit</div>
        </div>
    </div>""", unsafe_allow_html=True)

    # Recommendation card
    st.markdown('<div class="sec-title">Recommendation</div>', unsafe_allow_html=True)

    rec_body = {
        "BUY": (
            f"The model forecasts a <b>+{pred_pct:.2f}%</b> price increase to "
            f"<b>{currency} {next_price:,.4f}</b>. RSI at {rsi:.1f} is not overbought — "
            f"entry conditions look favourable based on current momentum."
        ),
        "SELL": (
            f"The model signals a <b>{pred_pct:+.2f}%</b> price move. "
            f"{'RSI at ' + str(round(rsi, 1)) + ' indicates overbought conditions. ' if rsi > 70 else ''}"
            f"Consider reducing your position or setting a stop-loss to protect gains."
        ),
        "HOLD": (
            f"Predicted change of <b>{pred_pct:+.2f}%</b> is within the neutral range. "
            f"RSI at {rsi:.1f} shows no strong momentum either way. "
            f"Hold current position and watch for a clearer signal."
        ),
    }

    st.markdown(f"""
    <div class="rec-card {rec.lower()}">
        <div class="rec-badge {rec.lower()}">
            <div class="rec-icon">{rec}</div>
        </div>
        <div>
            <div class="rec-headline {rec.lower()}">{rec} Signal</div>
            <div class="rec-body">{rec_body[rec]}</div>
        </div>
    </div>""", unsafe_allow_html=True)

    # Price charts (tabs)
    st.markdown('<div class="sec-title">Price Analysis</div>', unsafe_allow_html=True)
    tab1, tab2 = st.tabs(["Line Chart + Indicators", "Candlestick"])
    with tab1:
        st.markdown('<div class="chart-wrap">', unsafe_allow_html=True)
        st.pyplot(chart_price(df, label), use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)
    with tab2:
        st.markdown('<div class="chart-wrap">', unsafe_allow_html=True)
        st.pyplot(chart_candlestick(df, label), use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

    # RSI and MACD side by side
    col1, col2 = st.columns(2)
    with col1:
        st.markdown('<div class="sec-title">RSI Momentum</div>', unsafe_allow_html=True)
        st.markdown('<div class="chart-wrap">', unsafe_allow_html=True)
        st.pyplot(chart_rsi(df), use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)
    with col2:
        st.markdown('<div class="sec-title">MACD Trend</div>', unsafe_allow_html=True)
        st.markdown('<div class="chart-wrap">', unsafe_allow_html=True)
        st.pyplot(chart_macd(df), use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

    # Model performance
    st.markdown('<div class="sec-title">Model Performance</div>', unsafe_allow_html=True)
    col5, col6 = st.columns([3, 2])
    with col5:
        st.markdown('<div class="chart-wrap">', unsafe_allow_html=True)
        st.pyplot(chart_predictions(y_test, y_pred, label), use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)
    with col6:
        st.markdown('<div class="chart-wrap">', unsafe_allow_html=True)
        st.pyplot(chart_feature_importance(model), use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

    st.markdown(f"""
    <div class="model-grid">
        <div class="model-card">
            <div class="mc-label">Mean Absolute Error (MAE)</div>
            <div class="mc-value">{currency} {mae:,.4f}</div>
        </div>
        <div class="model-card">
            <div class="mc-label">Mean Absolute % Error (MAPE)</div>
            <div class="mc-value">{mape:.2f}%</div>
        </div>
        <div class="model-card">
            <div class="mc-label">R² Score</div>
            <div class="mc-value">{r2:.4f}</div>
        </div>
    </div>""", unsafe_allow_html=True)

    # Prediction history from database
    st.markdown('<div class="sec-title">Prediction History <span class="sql-badge">FROM SQLite</span></div>',
                unsafe_allow_html=True)
    history = get_prediction_history(ticker, 10)
    if not history.empty:
        st.dataframe(
            history.style.format({
                "current_price":   "{:.4f}",
                "predicted_price": "{:.4f}",
                "predicted_pct":   "{:+.2f}%",
                "mae":             "{:.4f}",
                "r2":              "{:.4f}",
                "mape":            "{:.2f}%",
            }),
            use_container_width=True,
        )
