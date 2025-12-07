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
# Scoring functions
# -------------------------------------------------------------

def calculate_product_relevance(text: str, product_name_tokens: List[str]) -> int:
    """
    Check if the specific product name appears in the text.
    Returns a score boost based on how many product terms match.
    """
    text_tokens = set(tokenize(text))
    match_count = 0
    
    for token in product_name_tokens:
        if token in text_tokens:
            match_count += 1
            
    # If we matched all parts of the product name (e.g. "ordinary" AND "niacinamide")
    if match_count == len(product_name_tokens):
        return 10  # Huge bonus for full match
    elif match_count > 0:
        return 2 * match_count # Small bonus for partial match
    
    return 0


def score_text_keyword_hits(text: str, tokens: List[str]) -> int:
    """
    Compute keyword score based on generic lists (Strong, Skin, Usage, etc.)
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


def score_post(post: Dict, product_name_tokens: List[str]) -> int:
    """
    Score a Reddit post.
    CRITICAL CHANGE: We now prioritize the Product Name appearing in the Title.
    """
    title = normalize_text(post.get("title", ""))
    selftext = normalize_text(post.get("selftext", ""))
    
    combined_text = f"{title} {selftext}".strip()
    tokens = tokenize(combined_text)

    # 1. Base Score from generic keywords (acne, review, etc.)
    keyword_score = score_text_keyword_hits(combined_text, tokens)

    # 2. Product Relevance Score (The Fix)
    # Check Title specifically
    title_relevance = calculate_product_relevance(title, product_name_tokens)
    
    # Check Body
    body_relevance = calculate_product_relevance(selftext, product_name_tokens)

    # If the product is NOT in the title, and only weakly in the body, penalize it.
    total_relevance = title_relevance * 2 + body_relevance

    if total_relevance == 0:
        return -100  # Penalize effectively removing it if product not mentioned

    return keyword_score + total_relevance


# -------------------------------------------------------------
# Filter + Rank posts
# -------------------------------------------------------------

def filter_and_rank_posts(posts: List[Dict], product_name: str) -> List[Dict]:
    """
    Apply metadata filters + keyword scoring + PRODUCT RELEVANCE.
    """
    
    # Prepare product tokens (e.g., "The Ordinary Niacinamide" -> ["ordinary", "niacinamide"])
    # We skip "the" as it's too common
    ignore_words = {"the", "a", "an", "of", "for", "in"}
    raw_tokens = tokenize(product_name)
    product_tokens = [t for t in raw_tokens if t not in ignore_words]

    filtered_posts = []

    for post in posts:
        num_comments = post.get("num_comments", 0)
        reddit_score = post.get("score", 0)

        # Metadata filtering
        if num_comments < 5:
            continue
        if reddit_score < 1:
            continue

        # Compute Score
        final_score = score_post(post, product_tokens)
        
        # If score is too low (meaning product likely not mentioned), skip it
        if final_score <= 0:
            continue

        post["keyword_score"] = final_score
        filtered_posts.append(post)

    # Sort by Score DESC
    sorted_posts = sorted(
        filtered_posts,
        key=lambda p: (p["keyword_score"], p.get("num_comments", 0)),
        reverse=True
    )

    return sorted_posts[:5]