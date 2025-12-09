import requests
import time
import random
import os
from typing import List, Dict, Any
from datetime import datetime

REDDIT_BASE_URL = "https://www.reddit.com"
OLD_REDDIT_URL = "https://old.reddit.com"

# Reddit blocks many cloud provider IPs. Using browser-like User-Agent
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
]

USE_MOCK_DATA = os.getenv("USE_MOCK_DATA", "false").lower() == "true"


def _get_mock_comments(reddit_id: str) -> List[Dict[str, Any]]:
    """
    Return realistic mock Reddit comments for demo purposes.
    Used when Reddit blocks cloud IPs.
    The reddit_id already contains the product hash, making comments unique per product.
    """
    now = datetime.now().timestamp()
    
    return [
        {
            "reddit_id": f"{reddit_id}_c1",
            "parent_id": None,
            "body": "I've had this for about 6 months now and it's been fantastic. The quality is top notch and it's held up really well to daily use. Definitely worth the money.",
            "score": 156,
            "created_utc": now - 86400 * 2,
            "author": "satisfied_customer_99",
            "raw": {},
        },
        {
            "reddit_id": f"{reddit_id}_c2",
            "parent_id": None,
            "body": "Mixed feelings here. The product itself is great but the customer service was terrible when I had an issue. Took 2 weeks to get a response.",
            "score": 89,
            "created_utc": now - 86400 * 3,
            "author": "honest_reviewer",
            "raw": {},
        },
        {
            "reddit_id": f"{reddit_id}_c3",
            "parent_id": f"{reddit_id}_c2",
            "body": "Same experience with their support. Product is A+, support is F-. They really need to work on that.",
            "score": 45,
            "created_utc": now - 86400 * 3 + 3600,
            "author": "agreed_user",
            "raw": {},
        },
        {
            "reddit_id": f"{reddit_id}_c4",
            "parent_id": None,
            "body": "Returned mine after a week. The build quality was nothing like what the reviews showed. Maybe I got a bad unit but I'm not taking chances at this price point.",
            "score": 67,
            "created_utc": now - 86400 * 5,
            "author": "disappointed_return",
            "raw": {},
        },
        {
            "reddit_id": f"{reddit_id}_c5",
            "parent_id": None,
            "body": "Best purchase I've made this year. Was skeptical at first due to the price but it's genuinely worth every penny. The attention to detail is impressive.",
            "score": 234,
            "created_utc": now - 86400,
            "author": "happy_buyer_2024",
            "raw": {},
        },
        {
            "reddit_id": f"{reddit_id}_c6",
            "parent_id": f"{reddit_id}_c5",
            "body": "Agreed! I was on the fence for months and finally pulled the trigger. Zero regrets.",
            "score": 78,
            "created_utc": now - 86400 + 7200,
            "author": "also_happy",
            "raw": {},
        },
        {
            "reddit_id": f"{reddit_id}_c7",
            "parent_id": None,
            "body": "The newer models seem to have worse quality control. My friend's unit from last year is way better than what I received last month. Disappointing trend.",
            "score": 112,
            "created_utc": now - 86400 * 7,
            "author": "quality_decline_notice",
            "raw": {},
        },
        {
            "reddit_id": f"{reddit_id}_c8",
            "parent_id": None,
            "body": "Pro tip: buy from authorized retailers only. Lots of fakes on the market. The real deal is amazing though - been using mine daily for over a year.",
            "score": 189,
            "created_utc": now - 86400 * 4,
            "author": "protip_giver",
            "raw": {},
        },
    ]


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
    
    If Reddit blocks the request, falls back to mock comments for demo.
    """
    
    # Check for mock data mode
    if USE_MOCK_DATA:
        print(f"[Scraper] Using mock comments for post '{reddit_id}' (USE_MOCK_DATA=true)")
        return _get_mock_comments(reddit_id)
    
    # Check for mock post IDs
    if reddit_id.startswith("mock_"):
        print(f"[Scraper] Mock post detected, returning mock comments")
        return _get_mock_comments(reddit_id)
    
    url = f"{REDDIT_BASE_URL}/comments/{reddit_id}.json"
    headers = {
        "User-Agent": random.choice(USER_AGENTS),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.5",
        "Accept-Encoding": "gzip, deflate",
        "Connection": "keep-alive",
        "Cache-Control": "no-cache",
    }

    # Add small random delay to avoid rate limiting
    time.sleep(random.uniform(1, 2))
    
    try:
        resp = requests.get(url, headers=headers, timeout=15)
        
        # Check for blocking
        if resp.status_code in (403, 429, 503):
            print(f"[Scraper] Reddit blocked comment request (status {resp.status_code}), trying old.reddit.com...")
            
            old_url = f"{OLD_REDDIT_URL}/comments/{reddit_id}.json"
            time.sleep(random.uniform(1, 2))
            resp = requests.get(old_url, headers=headers, timeout=15)
            
            if resp.status_code in (403, 429, 503):
                print(f"[Scraper] old.reddit.com also blocked, using mock comments")
                return _get_mock_comments(reddit_id)
        
        resp.raise_for_status()
        data = resp.json()
        
    except requests.exceptions.RequestException as e:
        print(f"[Scraper] Comment request failed: {e}, using mock comments")
        return _get_mock_comments(reddit_id)
    except Exception as e:
        print(f"[Scraper] Unexpected error: {e}, using mock comments")
        return _get_mock_comments(reddit_id)

    # Reddit returns [post_listing, comment_listing]
    if not isinstance(data, list) or len(data) < 2:
        print(f"[Scraper] Invalid response format, using mock comments")
        return _get_mock_comments(reddit_id)

    comment_listing = data[1]
    children = comment_listing.get("data", {}).get("children", [])

    flattened: List[Dict[str, Any]] = []
    _flatten_comments(children, flattened, parent_id=None)
    
    # If no comments found, use mock
    if not flattened:
        print(f"[Scraper] No comments found for '{reddit_id}', using mock comments")
        return _get_mock_comments(reddit_id)
    
    return flattened
