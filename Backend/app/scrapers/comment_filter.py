from typing import List, Dict, Tuple, Set


def _build_index(
    comments: List[Dict]
) -> Tuple[Dict[str, Dict], Dict[str, List[Dict]], List[Dict]]:
    """
    Build helper structures:
    - by_id: reddit_id -> comment
    - children: reddit_id -> list of direct children
    - roots: list of top-level comments (no valid parent in this list)
    """
    by_id: Dict[str, Dict] = {}
    for c in comments:
        cid = c.get("reddit_id")
        if cid:
            by_id[cid] = c

    children: Dict[str, List[Dict]] = {cid: [] for cid in by_id}
    roots: List[Dict] = []

    for c in comments:
        cid = c.get("reddit_id")
        if not cid:
            continue

        pid = c.get("parent_id")
        # parent is another comment in this same thread
        if pid and pid in by_id:
            children[pid].append(c)
        else:
            # either top-level or parent is the post, treat as root
            roots.append(c)

    return by_id, children, roots


def _apply_ratio_filter(
    by_id: Dict[str, Dict],
    children: Dict[str, List[Dict]]
) -> Set[str]:
    """
    Ratio logic (simplified):
    - If a parent has negative score AND a child with higher score -> drop the parent.
    - Otherwise, keep everything for now. We'll prune more with score threshold later.
    """
    keep: Set[str] = set(by_id.keys())

    for pid, kids in children.items():
        parent = by_id.get(pid)
        if not parent:
            continue

        parent_score = parent.get("score", 0)
        child_scores = [k.get("score", 0) for k in kids]
        has_child_higher = any(cs > parent_score for cs in child_scores)

        if parent_score < 0 and has_child_higher:
            # parent got "ratioed" while being negative -> drop it
            if pid in keep:
                keep.remove(pid)

    return keep


def _apply_score_threshold(
    comments: List[Dict],
    initial_keep: Set[str]
) -> Tuple[Set[str], int]:
    """
    Apply a dynamic score threshold based on top comment.
    - Find max score S_top
    - threshold = max(5, S_top // 10)
    - Ensure any comment with score >= threshold is kept
    """
    if not comments:
        return initial_keep, 0

    scores = [c.get("score", 0) for c in comments]
    max_score = max(scores)
    threshold = max(5, max_score // 10)

    keep = set(initial_keep)
    for c in comments:
        cid = c.get("reddit_id")
        if not cid:
            continue
        if c.get("score", 0) >= threshold:
            keep.add(cid)

    return keep, threshold


def _add_top_replies(
    roots: List[Dict],
    children: Dict[str, List[Dict]],
    keep: Set[str],
) -> Set[str]:
    """
    For strong parent comments, keep a few top replies:
    - parent score 10..19  -> keep 1 best reply (if any)
    - parent score 20..29  -> keep 2 best replies
    - parent score >= 30   -> keep 3 best replies
    (capped at 3)
    """
    for parent in roots:
        pid = parent.get("reddit_id")
        if not pid or pid not in keep:
            continue

        parent_score = parent.get("score", 0)
        # how many children to keep at most
        n_children = min(3, max(0, parent_score // 10))
        if n_children <= 0:
            continue

        kids = children.get(pid, [])
        kids_sorted = sorted(kids, key=lambda x: x.get("score", 0), reverse=True)

        for child in kids_sorted[:n_children]:
            cid = child.get("reddit_id")
            if cid:
                keep.add(cid)

    return keep


def filter_comments_for_post(raw_comments: List[Dict]) -> List[Dict]:
    """
    Apply our comment filtering logic and return the subset of comments to keep.
    Steps:
    1) Build parent/child index
    2) Apply ratio filter (remove some negative parents)
    3) Apply dynamic score threshold
    4) Add top replies for strong parents
    """
    if not raw_comments:
        return []

    by_id, children, roots = _build_index(raw_comments)

    # 1) ratio filter
    keep_ids = _apply_ratio_filter(by_id, children)

    # 2) score threshold
    keep_ids, _threshold = _apply_score_threshold(raw_comments, keep_ids)

    # 3) pick limited top replies for strong parents
    keep_ids = _add_top_replies(roots, children, keep_ids)

    # finally, return only kept comments, preserving original order
    filtered = [c for c in raw_comments if c.get("reddit_id") in keep_ids]
    return filtered
