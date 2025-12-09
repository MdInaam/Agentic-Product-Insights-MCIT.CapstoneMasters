import requests
from datetime import datetime
from typing import List, Dict, Optional
import random
import time
import os

from .filter_posts import filter_and_rank_posts

REDDIT_BASE_URL = "https://www.reddit.com"
# Alternative: Use old.reddit.com which is sometimes less aggressive with blocking
OLD_REDDIT_URL = "https://old.reddit.com"

# Reddit blocks many cloud provider IPs. Using browser-like User-Agent
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36 Edg/119.0.0.0",
]

# Check if we should use mock data (for cloud environments where Reddit blocks)
USE_MOCK_DATA = os.getenv("USE_MOCK_DATA", "false").lower() == "true"


def _get_mock_posts(product_name: str) -> Dict:
    """
    Return realistic mock Reddit posts for demo purposes.
    Used when Reddit blocks cloud IPs.
    """
    # Generate unique IDs based on product name to avoid duplicates across products
    product_hash = abs(hash(product_name.lower().strip())) % 100000
    
    mock_posts = [
        {
            "reddit_id": f"mock_{product_hash}_001",
            "title": f"My honest review of {product_name} after 3 months",
            "selftext": f"I've been using {product_name} for about 3 months now and wanted to share my experience. Overall, I'm really impressed with the quality. The build is solid and it does exactly what it promises. Battery life is great, easily lasting a full day of heavy use. The only downside is the price point - it's definitely on the premium side. But if you can afford it, I'd say it's worth the investment. 8/10 would recommend.",
            "score": 342,
            "num_comments": 89,
            "created_utc": datetime.now().timestamp() - 86400 * 5,
            "author": "tech_reviewer_2024",
            "subreddit": "gadgets",
            "permalink": f"/r/gadgets/comments/mock_{product_hash}_001/my_honest_review_of_{product_name.replace(' ', '_').lower()}/",
            "url": f"https://www.reddit.com/r/gadgets/comments/mock_{product_hash}_001/",
        },
        {
            "reddit_id": f"mock_{product_hash}_002",
            "title": f"Disappointed with {product_name} - here's why",
            "selftext": f"Bought the {product_name} last week based on all the positive reviews. Unfortunately, my experience has been mixed. The product itself works fine, but customer support was terrible when I had questions. Also noticed some quality control issues - there was a small scratch on mine out of the box. For the price they charge, I expected better. Might return it and try a competitor.",
            "score": 156,
            "num_comments": 67,
            "created_utc": datetime.now().timestamp() - 86400 * 12,
            "author": "disappointed_buyer",
            "subreddit": "ProductReviews",
            "permalink": f"/r/ProductReviews/comments/mock_{product_hash}_002/disappointed_with_{product_name.replace(' ', '_').lower()}/",
            "url": f"https://www.reddit.com/r/ProductReviews/comments/mock_{product_hash}_002/",
        },
        {
            "reddit_id": f"mock_{product_hash}_003",
            "title": f"{product_name} vs competitors - comprehensive comparison",
            "selftext": f"I've tested {product_name} alongside its main competitors and here's my breakdown:\n\n**{product_name}:**\n- Pros: Excellent performance, great design, good ecosystem\n- Cons: Expensive, limited customization\n\n**Competitor A:**\n- Pros: Cheaper, more features\n- Cons: Less polished, worse support\n\nOverall, if budget isn't a concern, {product_name} wins. But Competitor A offers better value for money.",
            "score": 523,
            "num_comments": 234,
            "created_utc": datetime.now().timestamp() - 86400 * 3,
            "author": "comparison_guru",
            "subreddit": "BuyItForLife",
            "permalink": f"/r/BuyItForLife/comments/mock_{product_hash}_003/{product_name.replace(' ', '_').lower()}_comparison/",
            "url": f"https://www.reddit.com/r/BuyItForLife/comments/mock_{product_hash}_003/",
        },
        {
            "reddit_id": f"mock_{product_hash}_004",
            "title": f"1 year update: Still loving my {product_name}",
            "selftext": f"Posted a review when I first got my {product_name} and wanted to give a 1 year update. It's held up incredibly well. No issues, still performs like day one. The software updates have actually improved it over time. This is rare in today's world of planned obsolescence. Highly recommend for anyone on the fence.",
            "score": 892,
            "num_comments": 156,
            "created_utc": datetime.now().timestamp() - 86400 * 7,
            "author": "long_term_user",
            "subreddit": "technology",
            "permalink": f"/r/technology/comments/mock_{product_hash}_004/1_year_with_{product_name.replace(' ', '_').lower()}/",
            "url": f"https://www.reddit.com/r/technology/comments/mock_{product_hash}_004/",
        },
        {
            "reddit_id": f"mock_{product_hash}_005",
            "title": f"Warning: {product_name} quality has dropped recently",
            "selftext": f"Long time fan of this brand, but my recent {product_name} purchase was disappointing. The materials feel cheaper than my previous model from 2 years ago. Others in comments have reported similar issues. Seems like they're cutting corners to increase margins. Sad to see a brand I trusted going downhill. Will be looking at alternatives next time.",
            "score": 445,
            "num_comments": 198,
            "created_utc": datetime.now().timestamp() - 86400 * 15,
            "author": "quality_watchdog",
            "subreddit": "Frugal",
            "permalink": f"/r/Frugal/comments/mock_{product_hash}_005/warning_{product_name.replace(' ', '_').lower()}_quality/",
            "url": f"https://www.reddit.com/r/Frugal/comments/mock_{product_hash}_005/",
        },
    ]
    
    return {
        "query": product_name,
        "total_found": len(mock_posts),
        "filtered_count": len(mock_posts),
        "posts": mock_posts,
        "is_mock_data": True,
    }


def scrape_reddit_for_product(
    product_name: str,
    range_start: Optional[datetime] = None,
    range_end: Optional[datetime] = None,
) -> Dict:
    """
    Fetch basic Reddit posts for a given product name using the public JSON search endpoint,
    then apply keyword + metadata filtering to keep only the top candidates.

    If Reddit blocks the request (common on cloud VMs), falls back to mock data
    for demo purposes. Set USE_MOCK_DATA=true to always use mock data.

    Steps:
    - Call Reddit search (or use mock data if blocked/configured)
    - Normalize raw posts into a simple dict structure
    - Run hybrid keyword scoring + metadata filters
    - Return top 5 filtered posts
    """
    
    # If explicitly configured to use mock data, return it immediately
    if USE_MOCK_DATA:
        print(f"[Scraper] Using mock data for '{product_name}' (USE_MOCK_DATA=true)")
        return _get_mock_posts(product_name)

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
        "User-Agent": random.choice(USER_AGENTS),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.5",
        "Accept-Encoding": "gzip, deflate",
        "Connection": "keep-alive",
        "Cache-Control": "no-cache",
        "Pragma": "no-cache",
    }

    # Add small random delay to avoid rate limiting
    time.sleep(random.uniform(1, 3))
    
    try:
        # Try main Reddit first
        resp = requests.get(url, params=params, headers=headers, timeout=15)
        
        # Check for blocking (Reddit returns 403 or 429 for blocked IPs)
        if resp.status_code in (403, 429, 503):
            print(f"[Scraper] Reddit blocked request (status {resp.status_code}), trying old.reddit.com...")
            
            # Try old.reddit.com as fallback
            old_url = f"{OLD_REDDIT_URL}/search.json"
            time.sleep(random.uniform(2, 4))
            resp = requests.get(old_url, params=params, headers=headers, timeout=15)
            
            if resp.status_code in (403, 429, 503):
                print(f"[Scraper] old.reddit.com also blocked, falling back to mock data")
                return _get_mock_posts(product_name)
        
        resp.raise_for_status()
        data = resp.json()
        
        # Check if we got actual data or an error response
        if "error" in data or not data.get("data", {}).get("children"):
            print(f"[Scraper] Reddit returned empty/error response, using mock data")
            return _get_mock_posts(product_name)
            
    except requests.exceptions.RequestException as e:
        print(f"[Scraper] Request failed: {e}, falling back to mock data")
        return _get_mock_posts(product_name)
    except Exception as e:
        print(f"[Scraper] Unexpected error: {e}, falling back to mock data")
        return _get_mock_posts(product_name)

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

    # If Reddit returned no posts, use mock data
    if not posts:
        print(f"[Scraper] No posts found for '{product_name}', using mock data")
        return _get_mock_posts(product_name)

    # Apply our hybrid keyword + metadata filtering and ranking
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
        "is_mock_data": False,
    }
