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


def summarize_with_ties(
    project: Project, ballots: dict[str, list[list[str]]]
) -> RankingSummary:
    """Контракт из задания 3, раздел Б «Задание 3пример_Эксперт_ОЦ.docx».

    Вход: альтернативы и эксперты из project. В ballots ключ — ID эксперта,
    значение — группы ID альтернатив от лучших к худшим. Каждая альтернатива
    входит ровно в одну группу полного ранжирования, включая одиночные группы.

    Выход: points — экспертные ранги (среднее баллов занятых позиций для
    каждой группы), totals — суммы по альтернативам, normalized_ranks —
    доли от общей суммы, concordance — W по формулам (7.8) и (7.9)
    с поправкой на связанные ранги. Итоговые места строятся из сводки.
    """
    raise NotImplementedError("Ранжирование со связанными рангами")


def _summarize(
    ids: set[str], points: dict[str, dict[str, float]]
) -> RankingSummary:
    totals = {key: sum(ballot[key] for ballot in points.values()) for key in ids}
    grand_total = sum(totals.values())
    normalized_ranks = (
        {key: total / grand_total for key, total in totals.items()} if grand_total else {}
    )
    concordance = _kendall_w(totals, len(points))
    return RankingSummary(points, totals, concordance, normalized_ranks)


def _kendall_w(totals: dict[str, float], experts: int) -> float | None:
    alternatives = len(totals)
    denominator = experts ** 2 * (alternatives ** 3 - alternatives)
    if experts < 2 or not denominator:
        return None
    mean = experts * (alternatives + 1) / 2
    squared_deviations = sum((total - mean) ** 2 for total in totals.values())
    return 12 * squared_deviations / denominator
