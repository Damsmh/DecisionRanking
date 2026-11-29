"""Расчёты для методов простого ранжирования."""
from dataclasses import dataclass

from .models import Project


@dataclass(frozen=True)
class RankingSummary:
    points: dict[str, dict[str, float]]
    totals: dict[str, float]
    concordance: float | None
    normalized_ranks: dict[str, float]


def summarize(project: Project, ballots: dict[str, list[str]]) -> RankingSummary:
    ids = {alternative.id for alternative in project.alternatives}
    points: dict[str, dict[str, float]] = {}
    for expert in project.experts:
        order = ballots.get(expert.id, [])
        if is_complete_order(order, ids):
            points[expert.id] = {key: len(ids) - i for i, key in enumerate(order)}
    return _summarize(ids, points)


def is_complete_order(order: list[str], ids: set[str]) -> bool:
    return (len(ids) >= 2 and isinstance(order, list) and len(order) == len(ids)
            and all(isinstance(key, str) for key in order) and set(order) == ids)


def is_complete_grouping(groups: list[list[str]], ids: set[str]) -> bool:
    if not isinstance(groups, list) or any(not isinstance(group, list) or not group for group in groups):
        return False
    return is_complete_order([key for group in groups for key in group], ids)


def points_for_groups(groups: list[list[str]]) -> dict[str, float]:
    """Средние баллы занятых позиций для групп от лучшей к худшей."""
    next_rank = sum(map(len, groups))
    points = {}
    for group in groups:
        # Среднее верхнего и нижнего ранга в группе, например (3 + 2) / 2.
        rank = next_rank - (len(group) - 1) / 2
        points.update(dict.fromkeys(group, rank))
        next_rank -= len(group)
    return points


def summarize_with_ties(
    project: Project, ballots: dict[str, list[list[str]]]
) -> RankingSummary:
    ids = {alternative.id for alternative in project.alternatives}
    points = {}
    correction = 0
    for expert in project.experts:
        groups = ballots.get(expert.id, [])
        if is_complete_grouping(groups, ids):
            points[expert.id] = points_for_groups(groups)
            # Равные ранги уменьшают максимально возможный разброс сумм.
            correction += sum(len(group) ** 3 - len(group) for group in groups)
    return _summarize(ids, points, correction)


def _summarize(
    ids: set[str], points: dict[str, dict[str, float]], correction: int = 0
) -> RankingSummary:
    totals = {key: sum(ballot[key] for ballot in points.values()) for key in ids}
    grand_total = sum(totals.values())
    normalized_ranks = (
        {key: total / grand_total for key, total in totals.items()} if grand_total else {}
    )
    concordance = _kendall_w(totals, len(points), correction)
    return RankingSummary(points, totals, concordance, normalized_ranks)


def _kendall_w(totals: dict[str, float], experts: int, correction: int) -> float | None:
    alternatives = len(totals)
    denominator = experts * (experts * (alternatives ** 3 - alternatives) - correction)
    if experts < 2 or not denominator:
        return None
    mean = experts * (alternatives + 1) / 2
    squared_deviations = sum((total - mean) ** 2 for total in totals.values())
    return 12 * squared_deviations / denominator
