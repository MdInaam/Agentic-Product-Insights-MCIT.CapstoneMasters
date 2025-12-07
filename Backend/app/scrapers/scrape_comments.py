import requests
import time
from typing import List, Dict, Any

REDDIT_BASE_URL = "https://www.reddit.com"
# IMPORTANT: Reddit blocks requests with placeholder User-Agents
# Using a descriptive identifier to avoid being flagged as a bot
REDDIT_USER_AGENT = "ProductSentimentCloud/0.1 (by MdInaam; legitimate research use-case)"


def _flatten_comments(children: List[Dict[str, Any]], result: List[Dict[str, Any]], parent_id: str | None = None):
    """Recursively flatten Reddit comment tree into a simple list."""
    for child in children:
        kind = child.get("kind")
        data = child.get("data", {})

        if kind == "t1":  # comment
            comment_id = data.get("id")
            body = data.get("body") or ""
            score = data.get("score", 0)
            created_utc = data.get("created_utc")
            author = data.get("author")

            result.append(
                {
                    "reddit_id": comment_id,
                    "parent_id": parent_id,
                    "body": body,
                    "score": score,
                    "created_utc": created_utc,
                    "author": author,
                    "raw": data,
                }
            )

            # recurse into replies if present
            replies = data.get("replies")
            if isinstance(replies, dict):
                replies_children = replies.get("data", {}).get("children", [])
                _flatten_comments(replies_children, result, parent_id=comment_id)

        elif kind == "more":
            # "more" placeholder – ignore for now (could be expanded later)
            continue


def scrape_comments_for_reddit_post(reddit_id: str) -> List[Dict[str, Any]]:
    """
    Fetch comments for a given post reddit_id.
    Returns a flat list of comment dicts.
    """
    url = f"{REDDIT_BASE_URL}/comments/{reddit_id}.json"
    headers = {
        "User-Agent": REDDIT_USER_AGENT,
    }

    resp = requests.get(url, headers=headers, timeout=10)
    resp.raise_for_status()
    data = resp.json()

    # Reddit returns [post_listing, comment_listing]
    if not isinstance(data, list) or len(data) < 2:
        return []

    comment_listing = data[1]
    children = comment_listing.get("data", {}).get("children", [])

    flattened: List[Dict[str, Any]] = []
    _flatten_comments(children, flattened, parent_id=None)
    return flattened
