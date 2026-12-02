import numpy as np
import pandas as pd
import streamlit as st
import ta
import yfinance as yf

from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.preprocessing import StandardScaler

from config import FEATURES


@st.cache_data(ttl=3600, show_spinner=False)
def fetch_data(ticker, period):
    # Download historical price data from Yahoo Finance
    df = yf.download(ticker, period=period, auto_adjust=True, progress=False)

    if df.empty:
        return pd.DataFrame()

    # Flatten multi-level column index if present
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)

    df = df[["Open", "High", "Low", "Close", "Volume"]].copy().dropna()
    close = df["Close"].squeeze()

    # RSI — Relative Strength Index
    df["RSI"] = ta.momentum.RSIIndicator(close=close, window=14).rsi()

    # MACD — Moving Average Convergence Divergence
    macd = ta.trend.MACD(close=close)
    df["MACD"]        = macd.macd()
    df["MACD_Signal"] = macd.macd_signal()
    df["MACD_Hist"]   = macd.macd_diff()

    # Bollinger Bands
    bb = ta.volatility.BollingerBands(close=close, window=20)
    df["BB_Upper"]  = bb.bollinger_hband()
    df["BB_Lower"]  = bb.bollinger_lband()
    df["BB_Middle"] = bb.bollinger_mavg()
    df["BB_Width"]  = (df["BB_Upper"] - df["BB_Lower"]) / df["BB_Middle"]

    # Moving averages
    df["SMA_20"] = close.rolling(20).mean()
    df["SMA_50"] = close.rolling(50).mean()
    df["EMA_20"] = close.ewm(span=20).mean()

    # Daily and period returns
    df["Return_1d"]  = close.pct_change(1)
    df["Return_5d"]  = close.pct_change(5)
    df["Return_20d"] = close.pct_change(20)

    # Rolling volatility
    df["Volatility"] = close.rolling(20).std()

    # Target: next day closing price (what we want to predict)
    df["Target"] = close.shift(-1)

    df.dropna(inplace=True)
    return df


def train_model(df):
    # Prepare features and target
    X = df[FEATURES].values
    y = df["Target"].values

    # 80% train, 20% test — keep time order (no shuffle)
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, shuffle=False
    )

    # Standardise features
    scaler = StandardScaler()
    X_train = scaler.fit_transform(X_train)
    X_test  = scaler.transform(X_test)

    # Train Random Forest
    model = RandomForestRegressor(
        n_estimators=200,
        max_depth=8,
        min_samples_split=5,
        random_state=42,
        n_jobs=-1,
    )
    model.fit(X_train, y_train)

    # Evaluate on test set
    y_pred = model.predict(X_test)
    mae    = mean_absolute_error(y_test, y_pred)
    r2     = r2_score(y_test, y_pred)
    mape   = np.mean(np.abs((y_test - y_pred) / y_test)) * 100

    # Predict the next day price using the last row of data
    last_row   = scaler.transform(df[FEATURES].iloc[[-1]].values)
    next_price = model.predict(last_row)[0]

    return model, mae, r2, mape, y_test, y_pred, next_price


def get_recommendation(current_price, predicted_price, rsi):
    pct_change = (predicted_price - current_price) / current_price * 100

    if pct_change > 1.0 and rsi < 70:
        return "BUY", pct_change
    elif pct_change < -1.0 or rsi > 75:
        return "SELL", pct_change
    else:
        return "HOLD", pct_change


@st.cache_data(ttl=3600, show_spinner=False)
def fetch_usd_myr_rate():
    # Fetch live USD to MYR exchange rate from Yahoo Finance
    try:
        df = yf.download("USDMYR=X", period="5d", auto_adjust=True, progress=False)
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        return float(df["Close"].iloc[-1])
    except Exception:
        return 4.47  # fallback to approximate rate if fetch fails


def convert_gold_to_myr_per_gram(df_usd, usd_myr_rate):
    # Gold prices from Yahoo Finance are in USD per troy oz
    # 1 troy oz = 31.1035 grams
    GRAMS_PER_TROY_OZ = 31.1035
    factor = usd_myr_rate / GRAMS_PER_TROY_OZ

    df_myr = df_usd.copy()

    # Convert OHLC price columns
    for col in ["Open", "High", "Low", "Close"]:
        df_myr[col] = df_myr[col] * factor

    # Recalculate all price-based indicators on the converted Close price
    close = df_myr["Close"].squeeze()

    df_myr["SMA_20"]  = close.rolling(20).mean()
    df_myr["SMA_50"]  = close.rolling(50).mean()
    df_myr["EMA_20"]  = close.ewm(span=20).mean()

    bb = ta.volatility.BollingerBands(close=close, window=20)
    df_myr["BB_Upper"]  = bb.bollinger_hband()
    df_myr["BB_Lower"]  = bb.bollinger_lband()
    df_myr["BB_Middle"] = bb.bollinger_mavg()
    df_myr["BB_Width"]  = (df_myr["BB_Upper"] - df_myr["BB_Lower"]) / df_myr["BB_Middle"]

    # Target also needs converting
    df_myr["Target"] = df_myr["Target"] * factor

    df_myr.dropna(inplace=True)
    return df_myr
