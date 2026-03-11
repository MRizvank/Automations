import requests
import feedparser


# -------------------------
# 1. Hacker News API
# -------------------------
def fetch_hackernews(limit=10):
    top_ids = requests.get(
        "https://hacker-news.firebaseio.com/v0/topstories.json"
    ).json()[:limit]

    headlines = []

    for id in top_ids:
        item = requests.get(
            f"https://hacker-news.firebaseio.com/v0/item/{id}.json"
        ).json()

        if item and "title" in item:
            headlines.append({
                "source": "HackerNews",
                "title": item["title"],
                "url": item.get("url", "")
            })

    return headlines


# -------------------------
# 2. Generic RSS Fetcher
# -------------------------
def fetch_rss(source_name, rss_url, limit=5):
    feed = feedparser.parse(rss_url)
    articles = []

    for entry in feed.entries[:limit]:
        articles.append({
            "source": source_name,
            "title": entry.title,
            "url": entry.link
        })

    return articles


# -------------------------
# 3. AI Company Feeds
# -------------------------
def fetch_ai_company_news():
    sources = [
        ("OpenAI", "https://openai.com/blog/rss.xml"),
        ("DeepMind", "https://deepmind.google/blog/rss.xml"),
        ("Anthropic", "https://www.anthropic.com/news/rss.xml"),
    ]

    results = []
    for name, url in sources:
        results.extend(fetch_rss(name, url))

    return results


# -------------------------
# 4. Tech Media Feeds
# -------------------------
def fetch_tech_media_news():
    sources = [
        ("TechCrunch", "https://techcrunch.com/feed/"),
        ("MIT Tech Review", "https://www.technologyreview.com/feed/"),
        ("The Verge", "https://www.theverge.com/rss/index.xml"),
        ("Financial Times", "https://www.ft.com/rss/home"),
        ("Bloomberg", "https://feeds.bloomberg.com/markets/news.rss"),
    ]

    results = []
    for name, url in sources:
        results.extend(fetch_rss(name, url))

    return results


# -------------------------
# 5. Master Collector
# -------------------------
def fetch_all_news():
    data = []
    data.extend(fetch_hackernews())
    data.extend(fetch_ai_company_news())
    data.extend(fetch_tech_media_news())
    return data


if __name__ == "__main__":
    news = fetch_all_news()

    for article in news:
        print(f"[{article['source']}] {article['title']}")
        print(article["url"])
        print("-" * 80)