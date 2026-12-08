"""Inter-annotator disagreement adjudication for rubric evaluation.

Surfaces items whose disagreement is structural (rubric ambiguity,
boundary splits, competing valid readings) rather than annotator error.
Standard library only.
"""

from collections import Counter
from dataclasses import dataclass
from typing import Any, Dict, List, Optional


@dataclass
class DisputedItem:
    """An item surfaced for structural rubric disagreement adjudication."""
    item_id: str
    dimension: str
    disagreement_type: str
    competing_readings: List[Dict[str, Any]]
    annotator_votes: Dict[Any, int]
    is_structural: bool
    rationale: str


@dataclass
class AdjudicationReport:
    """Report summarizing structural disagreements and annotator errors."""
    total_items: int
    items_with_disagreement: int
    structural_disagreements: List[DisputedItem]
    annotator_error_item_ids: List[str]


def adjudicate_item(
    item_id: str,
    dimension: str,
    ratings: List[Any],
    rubric: Optional[Dict[str, Any]] = None,
    boundary_threshold: float = 0.4,
) -> Optional[DisputedItem]:
    """Evaluates multi-annotator ratings on an item for structural ambiguity.

    Does NOT establish:
    - Ground truth or correctness of any label.
    - Annotator skill, competence, or diligence.
    - Statistical significance of observed agreement rates.
    """
    if not ratings or len(ratings) < 2:
        return None

    counts = Counter(ratings)
    if len(counts) == 1:
        return None

    n = len(ratings)
    sorted_counts = counts.most_common()
    top_label, top_count = sorted_counts[0]
    second_label, second_count = sorted_counts[1]

    is_split = (second_count / n) >= boundary_threshold or (top_count == second_count)
    rubric_dim = (rubric or {}).get(dimension, {})
    descriptions = rubric_dim.get("criteria", {})
    boundaries = rubric_dim.get("boundaries", [])

    is_boundary = False
    for b in boundaries:
        if {top_label, second_label}.issubset(set(b)):
            is_boundary = True
            break
    if not is_boundary and isinstance(top_label, (int, float)) and isinstance(second_label, (int, float)):
        if abs(top_label - second_label) == 1:
            is_boundary = True

    dtype = "boundary_case" if is_boundary else "competing_readings"
    competing = [
        {"label": top_label, "votes": top_count, "criteria": descriptions.get(str(top_label), "")},
        {"label": second_label, "votes": second_count, "criteria": descriptions.get(str(second_label), "")},
    ]

    if is_split:
        rat = f"Bimodal split on {dimension}: {top_label} ({top_count}/{n}) vs {second_label} ({second_count}/{n})."
        return DisputedItem(str(item_id), dimension, dtype, competing, dict(counts), True, rat)
    else:
        rat = f"Isolated outlier {second_label} against consensus {top_label} ({top_count}/{n})."
        return DisputedItem(str(item_id), dimension, "annotator_error", competing, dict(counts), False, rat)


def surface_structural_disagreements(
    annotations: Dict[str, Dict[str, List[Any]]],
    rubric: Optional[Dict[str, Any]] = None,
    boundary_threshold: float = 0.4,
) -> AdjudicationReport:
    """Surfaces structural rubric disagreements across items and dimensions.

    Does NOT establish:
    - Definitive adjudication resolution or gold standard assignments.
    - Exhaustive coverage of all latent rubric ambiguities.
    - Universal generalizability outside the labeled dataset.
    """
    structural = []
    errors = []
    disagreed_count = 0

    for item_id, dim_map in annotations.items():
        item_has_disagreement = False
        for dim, ratings in dim_map.items():
            if not ratings:
                continue
            if len(set(ratings)) > 1:
                item_has_disagreement = True
            item_res = adjudicate_item(item_id, dim, ratings, rubric, boundary_threshold)
            if item_res:
                if item_res.is_structural:
                    structural.append(item_res)
                else:
                    errors.append(f"{item_id}:{dim}")
        if item_has_disagreement:
            disagreed_count += 1

    return AdjudicationReport(len(annotations), disagreed_count, structural, errors)
