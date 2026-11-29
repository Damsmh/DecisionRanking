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
    n = len(ids)
    points = {}
    for expert in project.experts:
        order = ballots.get(expert.id, [])
        if (n >= 2 and isinstance(order, list) and len(order) == n
                and all(isinstance(key, str) for key in order) and set(order) == ids):
            points[expert.id] = {key: n - i for i, key in enumerate(order)}
    totals = {key: sum(ballot[key] for ballot in points.values()) for key in ids}
    grand_total = sum(totals.values())
    normalized_ranks = (
        {key: total / grand_total for key, total in totals.items()} if grand_total else {}
    )
    m = len(points)
    concordance = None
    if m >= 2 and n >= 2:
        mean = m * (n + 1) / 2
        deviation = sum((total - mean) ** 2 for total in totals.values())
        concordance = 12 * deviation / (m ** 2 * (n ** 3 - n))
    return RankingSummary(points, totals, concordance, normalized_ranks)


def summarize_with_ties(
    project: Project, ranks: dict[str, dict[str, float]]
) -> RankingSummary:
    """Заготовка. ranks содержит ранги альтернатив по каждому эксперту.

    Равнозначным альтернативам соответствует среднее занятых рангов.
    При расчёте W потребуется поправка на группы связанных рангов.
    """
    raise NotImplementedError("Простое ранжирование со связанными рангами в разработке.")
