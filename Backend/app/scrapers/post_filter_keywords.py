# ---------------------------------------------
# Keyword lists for Reddit post filtering
# ---------------------------------------------

# Strong review/experience keywords (+3)
STRONG_KEYWORDS = [
    "review", "experience", "experiences", "reaction", "reactions",
    "side effect", "side effects", "irritation", "irritated",
    "breakout", "breakouts", "broke me out", "purging", "purged",
    "rash", "stinging", "burning", "peeling", "flaking",
    "did nothing", "results", "worked for me", "does it work",
    "did it work", "worth it", "worth buying", "regret buying",
    "recommend", "recommendation"
]

# Medium intent keywords (+2)
MEDIUM_KEYWORDS = [
    "thoughts", "opinions", "feedback", "advice", "help", "need help",
    "anyone else", "anyone tried", "how is it", "how good",
    "impressions", "comparison", "compare", "vs", "versus",
    "beginner advice", "routine", "update", "after 1 week",
    "after 2 weeks"
]

# Skin condition/problem keywords (+2)
SKIN_KEYWORDS = [
    "acne", "redness", "dryness", "oily", "pimples",
    "blackheads", "whiteheads", "inflamed", "swelling",
    "eczema", "dermatitis", "allergy", "allergic"
]

# Light-context keywords (+1)
CONTEXT_KEYWORDS = [
    "where", "find", "source", "is it good", "quality",
    "good quality", "safe to use", "should i buy",
    "considering", "looking for", "question",
    "what do you think", "worth trying", "using this",
    "help me decide"
]

# Usage/routine keywords (+1)
USAGE_KEYWORDS = [
    "how to use", "use it", "using it", "apply", "application",
    "strength", "percentage", "concentration", "layering",
    "routine", "order", "when to use", "how often"
]

# Pack into a structure for easy loop access
KEYWORD_GROUPS = {
    "strong": {"keywords": STRONG_KEYWORDS, "weight": 3},
    "medium": {"keywords": MEDIUM_KEYWORDS, "weight": 2},
    "skin": {"keywords": SKIN_KEYWORDS, "weight": 2},
    "context": {"keywords": CONTEXT_KEYWORDS, "weight": 1},
    "usage": {"keywords": USAGE_KEYWORDS, "weight": 1},
}
