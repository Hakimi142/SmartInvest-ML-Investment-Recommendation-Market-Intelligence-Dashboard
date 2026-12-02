import streamlit as st

from scraper import scrape_all_news
from database import save_news, get_recent_news


def render():
    st.markdown("""
    <div class="dash-header">
        <h1>Financial News</h1>
        <div class="sub">Live news headlines scraped via BeautifulSoup + RSS — stored in SQLite</div>
    </div>""", unsafe_allow_html=True)

    if st.button("Refresh News"):
        with st.spinner("Scraping latest financial news..."):
            articles = scrape_all_news(filter_relevant=True)
            if articles:
                save_news(articles)
                st.success("Scraped and saved " + str(len(articles)) + " articles to SQLite.")
            else:
                st.warning("No articles found. Check your internet connection.")

    st.markdown('<div class="sec-title">Recent Headlines <span class="sql-badge">FROM SQLite</span></div>',
                unsafe_allow_html=True)

    news = get_recent_news(20)

    if news.empty:
        st.info("Click Refresh News to fetch the latest articles.")
        return

    for _, row in news.iterrows():
        link_html = ""
        if row.url:
            link_html = f'<a href="{row.url}" target="_blank" style="color:#3b82f6; font-size:0.75rem;">Read more</a>'

        st.markdown(f"""
        <div class="news-card">
            <div class="news-source">{row.source}</div>
            <div class="news-title">{row.title}</div>
            <div class="news-summary">{row.summary or ''}</div>
            <div class="news-time">{link_html} &nbsp;·&nbsp; {row.scraped_at}</div>
        </div>""", unsafe_allow_html=True)
