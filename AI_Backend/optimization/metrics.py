"""
Standard ranking metrics for implicit-feedback recommender systems.

Tat ca ham deu nhan:
    recommended : list cac ProductId theo thu tu uu tien (top-1 -> top-K)
    relevant    : set cac ProductId lien quan (ground truth)
    k           : cutoff

Gia tri tra ve nam trong [0, 1].
"""

import numpy as np


def precision_at_k(recommended, relevant, k):
    """Ty le item dung trong K vi tri dau."""
    if k <= 0:
        return 0.0
    return len(set(recommended[:k]) & set(relevant)) / float(k)


def recall_at_k(recommended, relevant, k):
    """Ty le item lien quan duoc tim thay trong K vi tri dau."""
    if not relevant:
        return 0.0
    return len(set(recommended[:k]) & set(relevant)) / float(len(relevant))


def hit_rate_at_k(recommended, relevant, k):
    """1.0 neu co it nhat 1 item dung trong top-K, nguoc lai 0.0."""
    return 1.0 if set(recommended[:k]) & set(relevant) else 0.0


def ndcg_at_k(recommended, relevant, k):
    """Normalized Discounted Cumulative Gain (binary relevance)."""
    dcg = 0.0
    for i, pid in enumerate(recommended[:k]):
        if pid in relevant:
            dcg += 1.0 / np.log2(i + 2)

    ideal_hits = min(len(relevant), k)
    idcg = sum(1.0 / np.log2(i + 2) for i in range(ideal_hits))
    return dcg / idcg if idcg > 0 else 0.0


def average_precision_at_k(recommended, relevant, k):
    """Average Precision @ K (binary relevance)."""
    if not relevant:
        return 0.0

    hits = 0
    precision_sum = 0.0
    for i, pid in enumerate(recommended[:k]):
        if pid in relevant:
            hits += 1
            precision_sum += hits / float(i + 1)

    return precision_sum / float(min(len(relevant), k))


def evaluate_ranking(recommended, relevant, k):
    """Tra ve dict 5 metric cho mot user."""
    return {
        "precision": precision_at_k(recommended, relevant, k),
        "recall": recall_at_k(recommended, relevant, k),
        "ndcg": ndcg_at_k(recommended, relevant, k),
        "map": average_precision_at_k(recommended, relevant, k),
        "hit_rate": hit_rate_at_k(recommended, relevant, k),
    }


def aggregate_metrics(rows):
    """Macro-average cac metric tren nhieu user."""
    if not rows:
        return {key: 0.0 for key in ("precision", "recall", "ndcg", "map", "hit_rate")}

    keys = rows[0].keys()
    return {key: float(np.mean([r[key] for r in rows])) for key in keys}
