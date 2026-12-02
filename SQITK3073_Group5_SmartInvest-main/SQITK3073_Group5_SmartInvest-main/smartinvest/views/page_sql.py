import streamlit as st
import pandas as pd

from database import get_conn


def render():
    st.markdown("""
    <div class="dash-header">
        <h1>SQL Database Logs</h1>
        <div class="sub">All data is stored in SQLite — browse tables below</div>
    </div>""", unsafe_allow_html=True)

    conn = get_conn()

    tab1, tab2, tab3 = st.tabs([
        "Price History",
        "Predictions",
        "News Articles",
    ])

    # Price history table
    with tab1:
        st.markdown('<div class="sec-title">price_history table</div>', unsafe_allow_html=True)
        df = pd.read_sql_query(
            "SELECT * FROM price_history ORDER BY id DESC LIMIT 100", conn
        )
        st.dataframe(df, use_container_width=True)
        count = pd.read_sql_query("SELECT COUNT(*) as n FROM price_history", conn).iloc[0, 0]
        st.caption("Total rows in table: " + str(count))

    # Predictions table
    with tab2:
        st.markdown('<div class="sec-title">predictions table</div>', unsafe_allow_html=True)
        df = pd.read_sql_query(
            "SELECT * FROM predictions ORDER BY id DESC LIMIT 100", conn
        )
        st.dataframe(df, use_container_width=True)
        count = pd.read_sql_query("SELECT COUNT(*) as n FROM predictions", conn).iloc[0, 0]
        st.caption("Total rows in table: " + str(count))

    # News articles table
    with tab3:
        st.markdown('<div class="sec-title">news_articles table</div>', unsafe_allow_html=True)
        df = pd.read_sql_query(
            "SELECT * FROM news_articles ORDER BY id DESC LIMIT 50", conn
        )
        st.dataframe(df, use_container_width=True)
        count = pd.read_sql_query("SELECT COUNT(*) as n FROM news_articles", conn).iloc[0, 0]
        st.caption("Total rows in table: " + str(count))

    conn.close()
