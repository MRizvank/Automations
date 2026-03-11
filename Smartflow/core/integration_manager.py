import requests
import feedparser
from core.logger import log

RSS_FEEDS = [
    "https://hnrss.org/newest?q=AI",
    "https://hnrss.org/newest?q=automation",
    "https://hnrss.org/newest?q=python",
]

def fetch_market_updates(limit=5):
    articles = []

    for feed_url in RSS_FEEDS:
        try:
            feed = feedparser.parse(feed_url)

            for entry in feed.entries[:limit]:
                articles.append({
                    "title": entry.title,
                    "link": entry.link,
                    "summary": entry.summary if hasattr(entry, "summary") else ""
                })

        except Exception as e:
            log(f"RSS fetch error: {e}")

    return articles[:10]