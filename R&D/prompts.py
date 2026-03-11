def build_trend_prompt(news_list):

    formatted_news = []

    for item in news_list:
        source = item.get("source", "Unknown")
        title = item.get("title", "No Title")
        url = item.get("url", "")

        formatted_news.append(
            f"""
------------------------------
SOURCE: {source}
TITLE: {title}
URL: {url}
------------------------------
"""
        )

    news_text = "\n".join(formatted_news)

    prompt = f"""
You are an advanced AI trend intelligence analyst.

Your job:
1. Identify major AI, finance, startup, and global tech trends.
2. Detect emerging patterns or repeated themes.
3. List frequently mentioned companies, products, or technologies.
4. Highlight funding events or strategic market movements.
5. Provide actionable strategic insight (why this matters).

Be concise but insightful.
Think like a venture analyst + AI strategist.

NEWS DATA:
{news_text}
"""

    return prompt