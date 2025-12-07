import requests
from datetime import datetime
from typing import List, Dict, Optional

from .filter_posts import filter_and_rank_posts

REDDIT_BASE_URL = "https://www.reddit.com"
# IMPORTANT: Reddit blocks requests with placeholder User-Agents
# Using a descriptive identifier to avoid being flagged as a bot
REDDIT_USER_AGENT = "ProductSentimentCloud/0.1 (by MdInaam; legitimate research use-case)"


def scrape_reddit_for_product(
    product_name: str,
    range_start: Optional[datetime] = None,
    range_end: Optional[datetime] = None,
) -> Dict:
    """
    Fetch basic Reddit posts for a given product name using the public JSON search endpoint,
    then apply keyword + metadata filtering to keep only the top candidates.

    Steps:
    - Call Reddit search
    - Normalize raw posts into a simple dict structure
    - Run hybrid keyword scoring + metadata filters
    - Return top 5 filtered posts (for now, no DB writes yet)
    """

    query = product_name

    url = f"{REDDIT_BASE_URL}/search.json"
    params = {
        "q": query,
        "sort": "relevance",
        "limit": 25,   # fetch a bit more, filtering will cut this down
        "t": "month",  # last month by default
    }

    if range_start or range_end:
        # When the caller specifies a time window, pull more data and filter manually.
        params["t"] = "all"
        params["sort"] = "new"
        params["limit"] = 100

    headers = {
        "User-Agent": REDDIT_USER_AGENT
    }

    resp = requests.get(url, params=params, headers=headers, timeout=10)
    resp.raise_for_status()
    data = resp.json()

    posts: List[Dict] = []

    for child in data.get("data", {}).get("children", []):
        post_data = child.get("data", {})

        post = {
            "reddit_id": post_data.get("id"),
            "title": post_data.get("title") or "",
            "selftext": post_data.get("selftext") or "",
            "score": post_data.get("score", 0),
            "num_comments": post_data.get("num_comments", 0),
            "created_utc": post_data.get("created_utc"),
            "author": post_data.get("author"),
            "subreddit": post_data.get("subreddit"),
            "permalink": post_data.get("permalink"),
            "url": f"{REDDIT_BASE_URL}{post_data.get('permalink', '')}",
        }

        posts.append(post)

# Apply our hybrid keyword + metadata filtering and ranking
    # PASS PRODUCT NAME HERE
    filtered_posts = filter_and_rank_posts(posts, product_name)

    if range_start or range_end:
        start_ts = range_start.timestamp() if range_start else None
        end_ts = range_end.timestamp() if range_end else None

        def within_window(post: Dict) -> bool:
            created_utc = post.get("created_utc")
            if created_utc is None:
                return False
            if start_ts is not None and created_utc < start_ts:
                return False
            if end_ts is not None and created_utc > end_ts:
                return False
            return True

        filtered_posts = [post for post in filtered_posts if within_window(post)]

    return {
        "query": query,
        "total_found": len(posts),
        "filtered_count": len(filtered_posts),
        "posts": filtered_posts,
    }


