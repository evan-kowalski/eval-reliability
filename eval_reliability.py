"""
eval_reliability: Inter-annotator agreement for multi-annotator evaluation rubrics.

Standard library only. Degenerate cases return an explicit ReliabilityResult sentinel.
"""

from typing import Dict, List, Any, Optional
from collections import Counter


class ReliabilityResult:
    """Represents an agreement metric outcome or an explicit undefined result."""

    def __init__(self, value: Optional[float], is_defined: bool, reason: Optional[str] = None):
        self.value = value
        self.is_defined = is_defined
        self.reason = reason

    def __repr__(self) -> str:
        if self.is_defined:
            return f"ReliabilityResult(value={self.value:.4f}, is_defined=True)"
        return f"ReliabilityResult(value=None, is_defined=False, reason={self.reason!r})"


def observed_agreement_per_item(annotations: List[List[Any]]) -> List[ReliabilityResult]:
    """
    Computes observed pairwise agreement per item across annotators.

    Does NOT establish:
    - Chance-corrected agreement or statistical significance.
    - True label validity or annotator competence.
    - Consistency across differing item difficulty distributions.
    """
    results = []
    for item_ratings in annotations:
        n = len(item_ratings)
        if n == 0:
            results.append(ReliabilityResult(None, False, "empty annotator set for item"))
            continue
        if n == 1:
            results.append(ReliabilityResult(None, False, "single annotator; pairwise agreement undefined"))
            continue

        pairs_agree = 0
        total_pairs = n * (n - 1) // 2
        for i in range(n):
            for j in range(i + 1, n):
                if item_ratings[i] == item_ratings[j]:
                    pairs_agree += 1
        results.append(ReliabilityResult(pairs_agree / total_pairs, True))
    return results


def observed_agreement_per_dimension(
    dimension_annotations: Dict[str, List[List[Any]]]
) -> Dict[str, List[ReliabilityResult]]:
    """
    Computes observed pairwise agreement across multiple rubric dimensions.

    Does NOT establish:
    - Inter-dimensional correlation or independence of criteria.
    - Rubric criterion calibration or weighting.
    """
    if not dimension_annotations:
        return {}
    return {
        dim: observed_agreement_per_item(items)
        for dim, items in dimension_annotations.items()
    }


def cohen_kappa(rater1: List[Any], rater2: List[Any], categories: Optional[List[Any]] = None) -> ReliabilityResult:
    """
    Computes Cohen's kappa for two raters on categorical rubric ratings.

    Does NOT establish:
    - Reliability for more than two raters.
    - Weighted distance between ordinal categories.
    - Correctness of the rubric criteria themselves.
    """
    if len(rater1) != len(rater2):
        return ReliabilityResult(None, False, "annotator rating lengths do not match")
    n = len(rater1)
    if n == 0:
        return ReliabilityResult(None, False, "empty item set")

    cats = categories if categories is not None else sorted(list(set(rater1) | set(rater2)))
    if len(cats) <= 1:
        return ReliabilityResult(None, False, "fewer than two categories observed or defined; kappa undefined")

    agree_count = sum(1 for a, b in zip(rater1, rater2) if a == b)
    p_o = agree_count / n

    c1 = Counter(rater1)
    c2 = Counter(rater2)
    p_e = sum((c1[c] / n) * (c2[c] / n) for c in cats)

    if p_e >= 1.0:
        return ReliabilityResult(None, False, "total chance agreement expected; kappa denominator is zero")

    kappa = (p_o - p_e) / (1.0 - p_e)
    return ReliabilityResult(kappa, True)


def fleiss_kappa(ratings_matrix: List[List[int]]) -> ReliabilityResult:
    """
    Computes Fleiss' kappa for fixed number of raters per item across categories.
    Input matrix: N items x k categories, where entry (i, j) is count of raters assigning category j to item i.

    Does NOT establish:
    - Individual annotator bias or drift over time.
    - Rubric validity or independence of item ratings.
    - Ordinal or continuous scale agreement.
    """
    if not ratings_matrix or len(ratings_matrix) == 0:
        return ReliabilityResult(None, False, "empty ratings matrix")

    N = len(ratings_matrix)
    k = len(ratings_matrix[0])
    if k <= 1:
        return ReliabilityResult(None, False, "fewer than two categories defined; kappa undefined")

    n = sum(ratings_matrix[0])
    if n <= 1:
        return ReliabilityResult(None, False, "single annotator per item; Fleiss kappa undefined")

    for row in ratings_matrix:
        if sum(row) != n:
            return ReliabilityResult(None, False, "variable number of annotators per item not supported")

    total_assignments = N * n
    p = [sum(ratings_matrix[i][j] for i in range(N)) / total_assignments for j in range(k)]

    p_e = sum(pj ** 2 for pj in p)
    if p_e >= 1.0:
        return ReliabilityResult(None, False, "one category used exclusively; chance agreement is 1.0")

    p_i = []
    for i in range(N):
        sum_sq = sum(ratings_matrix[i][j] ** 2 for j in range(k))
        p_i.append((sum_sq - n) / (n * (n - 1)))

    p_o = sum(p_i) / N
    kappa = (p_o - p_e) / (1.0 - p_e)
    return ReliabilityResult(kappa, True)
