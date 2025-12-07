import re
from typing import List, Dict

from .post_filter_keywords import KEYWORD_GROUPS


# -------------------------------------------------------------
# Utility functions
# -------------------------------------------------------------

def normalize_text(text: str) -> str:
    """Lowercase + remove punctuation except spaces."""
    if not text:
        return ""
    text = text.lower()
    text = re.sub(r"[^a-z0-9\s]", " ", text)  # remove special chars
    text = re.sub(r"\s+", " ", text)  # collapse multiple spaces
    return text.strip()


def tokenize(text: str) -> List[str]:
    """Tokenize text into words."""
    return re.findall(r"\b\w+\b", text.lower())


# -------------------------------------------------------------
# Keyword matching logic
# -------------------------------------------------------------

def score_text_keyword_hits(text: str, tokens: List[str]) -> int:
    """
    Compute keyword score for a single Reddit post based on:
      - Strong keywords (+3)
      - Medium keywords (+2)
      - Skin/problem keywords (+2)
      - Context keywords (+1)
      - Usage keywords (+1)

    Hybrid matching:
      - Multi-word phrases → substring match
      - Long keywords (>= 5 chars) → substring match
      - Short/medium keywords (< 5 chars) → token match
    """

    score = 0

    for group_name, group_data in KEYWORD_GROUPS.items():
        keywords = group_data["keywords"]
        weight = group_data["weight"]

        for kw in keywords:
            kw_norm = kw.lower().strip()

            # Multi-word phrase → always substring match
            if " " in kw_norm:
                if kw_norm in text:
                    score += weight
                continue

            # Long keyword (≥ 5 chars) → substring match
            if len(kw_norm) >= 5:
                if kw_norm in text:
                    score += weight
                continue

            # Short keyword (< 5 chars) → token match
            if kw_norm in tokens:
                score += weight

    return score


# -------------------------------------------------------------
# Main scoring function
# -------------------------------------------------------------

def score_post(post: Dict) -> int:
    """Score a Reddit post based on title + selftext."""

    title = normalize_text(post.get("title", ""))
    selftext = normalize_text(post.get("selftext", ""))

    combined_text = f"{title} {selftext}".strip()
    tokens = tokenize(combined_text)

    keyword_score = score_text_keyword_hits(combined_text, tokens)
    return keyword_score


# -------------------------------------------------------------
# Filter + Rank posts
# -------------------------------------------------------------

def filter_and_rank_posts(posts: List[Dict]) -> List[Dict]:
    """
    Apply metadata filters + keyword scoring.
    Keep only:
      - Posts with >= 5 comments
      - Posts with score >= 1 (Reddit score)
    Then rank by:
      - keyword_score DESC
      - num_comments DESC
      - reddit_score DESC
    Finally take top 5.
    """

    filtered_posts = []

    for post in posts:
        num_comments = post.get("num_comments", 0)
        reddit_score = post.get("score", 0)

        # Metadata filtering
        if num_comments < 5:
            continue
        if reddit_score < 1:
            continue

        # Compute keyword score
        keyword_score = score_post(post)
        post["keyword_score"] = keyword_score

        filtered_posts.append(post)

    # Sort by keyword_score → num_comments → reddit_score
    sorted_posts = sorted(
        filtered_posts,
        key=lambda p: (p["keyword_score"], p.get("num_comments", 0), p.get("score", 0)),
        reverse=True
    )

    return sorted_posts[:5]
