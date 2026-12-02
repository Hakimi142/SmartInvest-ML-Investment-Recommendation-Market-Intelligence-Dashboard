import streamlit as st

from utils   import load_css
from database import init_db
from config  import BURSA_STOCKS, PERIOD_MAP, GOLD_TICKER

import views.page_overview   as page_overview
import views.page_asset      as page_asset
import views.page_news       as page_news
import views.page_sql        as page_sql
import views.page_portfolio  as page_portfolio
from model import fetch_usd_myr_rate, convert_gold_to_myr_per_gram, fetch_data



# Page configuration
st.set_page_config(
    page_title="SmartInvest - Market Intelligence",
    page_icon="chart_with_upwards_trend",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Load CSS and initialise database
load_css()
init_db()


# Sidebar navigation
with st.sidebar:
    st.markdown("""
    <div class="sidebar-logo">
        <div class="logo-text">SmartInvest</div>
        <div class="logo-sub">Market Intelligence Dashboard</div>
    </div>""", unsafe_allow_html=True)

    st.markdown("**Navigation**")
    page = st.radio(
        label="page",
        options=[
            "Market Overview",
            "Gold (XAU/MYR per gram)",
            "Bursa Malaysia Stocks",
            "Portfolio Recommendation",
            "Financial News",
            "SQL Database Logs",
        ],
        label_visibility="collapsed",
    )

    st.markdown("---")
    st.markdown("**Historical Period**")
    period_label = st.radio(
        label="period",
        options=list(PERIOD_MAP.keys()),
        index=1,
        label_visibility="collapsed",
    )
    period = PERIOD_MAP[period_label]

    if page == "Bursa Malaysia Stocks":
        st.markdown("---")
        st.markdown("**Select Stock**")
        stock_name   = st.selectbox("stock", list(BURSA_STOCKS.keys()), label_visibility="collapsed")
        stock_ticker = BURSA_STOCKS[stock_name]


# Route to selected page
if page == "Market Overview":
    page_overview.render(period)

elif page == "Gold (XAU/MYR per gram)":
    # Fetch USD/MYR rate and convert gold prices to MYR per gram
    usd_myr = fetch_usd_myr_rate()
    page_asset.render(
        GOLD_TICKER, "Gold (XAU/MYR per gram)", "MYR",
        period, period_label,
        gold_myr_rate=usd_myr,
    )

elif page == "Bursa Malaysia Stocks":
    page_asset.render(stock_ticker, stock_name, "MYR", period, period_label)

elif page == "Portfolio Recommendation":
    page_portfolio.render(period, period_label)

elif page == "Financial News":
    page_news.render()

elif page == "SQL Database Logs":
    page_sql.render()

