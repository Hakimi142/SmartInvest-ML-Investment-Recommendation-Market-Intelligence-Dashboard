import requests
from bs4 import BeautifulSoup
import xml.etree.ElementTree as ET
import re

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )
}

RSS_FEEDS = {
    "Reuters Business": "https://feeds.reuters.com/reuters/businessNews",
    "Yahoo Finance":    "https://finance.yahoo.com/rss/topstories",
    "Investing.com":    "https://www.investing.com/rss/news_301.rss",
}

KEYWORDS = [
    "gold", "xau", "bursa", "malaysia", "stock", "market",
    "commodity", "ringgit", "klse", "klci", "investment",
    "inflation", "interest rate", "fed", "oil", "economy",
]


def _is_relevant(title: str, summary: str = "") -> bool:
    text = (title + " " + summary).lower()
    return any(kw in text for kw in KEYWORDS)


def scrape_rss(feed_url: str, source_name: str, max_items: int = 15) -> list:
    """Parse an RSS feed and return list of article dicts."""
    articles = []
    try:
        resp = requests.get(feed_url, headers=HEADERS, timeout=8)
        resp.raise_for_status()
        root = ET.fromstring(resp.content)
        channel = root.find("channel")
        items = channel.findall("item") if channel else root.findall(".//item")
        for item in items[:max_items]:
            title   = (item.findtext("title")       or "").strip()
            url     = (item.findtext("link")        or "").strip()
            summary = (item.findtext("description") or "").strip()
            # Strip HTML tags from summary
            summary = re.sub(r"<[^>]+>", "", summary)[:300]
            if title:
                articles.append({
                    "source":  source_name,
                    "title":   title,
                    "url":     url,
                    "summary": summary,
                })
    except Exception:
        pass
    return articles


def scrape_all_news(filter_relevant: bool = True) -> list:
    """Scrape all RSS feeds and optionally filter by keywords."""
    all_articles = []
    for source, url in RSS_FEEDS.items():
        articles = scrape_rss(url, source)
        all_articles.extend(articles)

    if filter_relevant:
        relevant = [a for a in all_articles if _is_relevant(a["title"], a.get("summary",""))]
        # If too few relevant, return all
        return relevant if len(relevant) >= 3 else all_articles

    return all_articles


def scrape_gold_price_live() -> dict:
    """
    Scrape live gold spot price from goldprice.org as a supplementary data point.
    Returns dict with price info or empty dict on failure.
    """
    try:
        url  = "https://goldprice.org/"
        resp = requests.get(url, headers=HEADERS, timeout=8)
        soup = BeautifulSoup(resp.text, "html.parser")
        # goldprice.org uses JS rendering — fallback: parse meta description
        meta = soup.find("meta", {"name": "description"})
        if meta and meta.get("content"):
            return {"source": "goldprice.org", "raw": meta["content"][:200]}
    except Exception:
        pass
    return {}
