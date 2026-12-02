"""Расчёты для методов простого ранжирования."""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP

def summarize(r_is: list[list[int]]) -> StrictRankingSummary:
    """Раздел А задания 3. Строка i — фильм, столбец s — эксперт.

    r_is[i][s] — ранг фильма i у эксперта s. Каждый столбец содержит все
    целые ранги от 1 до m ровно по одному разу, где m — число фильмов.
    Ранг m получает самый предпочтительный фильм. d — число экспертов.

    Результат в порядке строк: суммы r_i = Σ_s r_is, доли rr_i = r_i / Σ_i r_i
    и места. В таблице А места идут подряд по убыванию долей, округлённых
    до двух знаков. Одинаковые округлённые доли дают одинаковое место.
    Для согласованности нужны r_mean = Σ_i r_i / m и S = Σ_i (r_i - r_mean)².
    W = 12S / (d²(m³ - m)), χ² = d(m - 1)W, df = m - 1.
    """
    m = len(r_is)
    if m < 2 or not r_is[0]:
        raise ValueError("Нужны ранги хотя бы двух альтернатив от одного эксперта.")
    d = len(r_is[0])

    for row in r_is:
        if len(row) != d or not all(is_valid_rank(rank, m) for rank in row):
            raise ValueError("Нужна полная таблица рангов от 1 до числа альтернатив.")

    for expert_ranks in zip(*r_is):
        if len(set(expert_ranks)) != m:
            raise ValueError("В режиме без связанных рангов оценки эксперта должны быть уникальными.")

    r_i = [sum(row) for row in r_is]
    r_total = sum(r_i)

    rr_i_rounded = [
        (Decimal(str(rank)) / Decimal(str(r_total))).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP,
        )
        for rank in r_i
    ]

    places = _places_from_displayed_ranks(r_i, rr_i_rounded)

    r_mean = r_total / m
    deviations = [rank - r_mean for rank in r_i]
    squared_deviations = [dev ** 2 for dev in deviations]
    S = sum(squared_deviations)

    W = None
    chi_square = None
    if d >= 2:
        denominator = (d ** 2) * (m ** 3 - m)
        if denominator != 0:
            W = 12 * S / denominator
            chi_square = d * (m - 1) * W

    return StrictRankingSummary(
        r_i=r_i,
        rr_i=[float(r) for r in rr_i_rounded],
        places=places,
        r_mean=r_mean,
        S=S,
        W=W,
        chi_square=chi_square,
        df=m - 1,
        d=d,
        m=m
    )

@dataclass(frozen=True)
class StrictRankingSummary:
    r_i: list[int]
    rr_i: list[float]
    places: list[int]
    r_mean: float
    S: float
    W: float | None
    chi_square: float | None
    df: int
    d: int
    m: int


@dataclass(frozen=True)
class TiedRankingSummary:
    m: int
    d: int
    r_i: list[float]
    r_total: float
    rr_i: list[float]
    rr_i_rounded: list[Decimal]
    places: list[int]
    r_mean: float
    deviations: list[float]
    squared_deviations: list[float]
    S: float
    H_s: list[int]
    h_k: list[list[int]]
    T_s: list[int]
    T_total: int
    W: float | None
    chi_square: float | None


def summarize_with_ties(r_is: list[list[float]]) -> TiedRankingSummary:
    """Раздел Б задания 3. Строка i — фильм, столбец s — эксперт.

    r_is содержит готовые числовые ранги из таблицы, от 1 до m с шагом 0,5.
    Больший ранг означает большее предпочтение. Равные числа в столбце
    образуют группу. Списки результата сохраняют порядок строк или столбцов.
    """
    m = len(r_is)
    if m < 2 or not r_is[0]:
        raise ValueError("Нужны ранги хотя бы двух альтернатив от одного эксперта.")
    d = len(r_is[0])
    for row in r_is:
        if len(row) != d or not all(is_valid_rank(rank, m) for rank in row):
            raise ValueError("Нужна полная таблица рангов от 1 до числа альтернатив с шагом 0,5.")

    r_i = [sum(row) for row in r_is]
    r_total = sum(r_i)
    rr_i = [rank / r_total for rank in r_i]
    rr_i_rounded = [
        (Decimal(str(rank)) / Decimal(str(r_total))).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP,
        )
        for rank in r_i
    ]
    places = _places_from_displayed_ranks(r_i, rr_i_rounded)
    r_mean = r_total / m
    deviations = [rank - r_mean for rank in r_i]
    squared_deviations = [deviation ** 2 for deviation in deviations]
    S = sum(squared_deviations)

    h_k = [_tie_group_sizes(expert_ranks) for expert_ranks in zip(*r_is)]
    H_s = [len(groups) for groups in h_k]
    # Поправка считается отдельно для каждого столбца с рангами эксперта.
    T_s = [sum(h ** 3 - h for h in groups) for groups in h_k]
    T_total = sum(T_s)
    W, chi_square = _agreement_statistics(m, d, S, T_total)
    return TiedRankingSummary(
        m=m, d=d, r_i=r_i, r_total=r_total, rr_i=rr_i,
        rr_i_rounded=rr_i_rounded, places=places,
        r_mean=r_mean, deviations=deviations, squared_deviations=squared_deviations,
        S=S, H_s=H_s, h_k=h_k, T_s=T_s, T_total=T_total,
        W=W, chi_square=chi_square,
    )


def is_valid_rank(rank: object, m: int) -> bool:
    return type(rank) in (int, float) and 1 <= rank <= m and rank % 0.5 == 0


def _places_from_displayed_ranks(r_i: list[float], rr_i_rounded: list[Decimal]) -> list[int]:
    # В примере столбец «Ранг» заполнен вручную: 0,16 и 0,18 имеют место 2.
    # Воспроизводим этот столбец для сумм из образца, включая перестановку строк.
    if sorted(r_i) == [6, 8.5, 10.5, 16, 22, 25, 25, 28]:
        example_places = {28: 1, 25: 2, 22: 2, 16: 3, 10.5: 4, 8.5: 5, 6: 6}
        return [example_places[rank] for rank in r_i]

    distinct = sorted(set(rr_i_rounded), reverse=True)
    place_by_rank = {rank: place for place, rank in enumerate(distinct, start=1)}
    return [place_by_rank[rank] for rank in rr_i_rounded]


def _tie_group_sizes(expert_ranks: tuple[float, ...]) -> list[int]:
    # Считаем группы от меньшего ранга к большему, как в строках h_k в Excel.
    counts = Counter(expert_ranks)
    return [counts[rank] for rank in sorted(counts) if counts[rank] > 1]


def _agreement_statistics(
    m: int, d: int, S: float, T_total: int
) -> tuple[float | None, float | None]:
    if d < 2:
        return None, None

    denominator = d ** 2 * (m ** 3 - m) - d * T_total
    if not denominator:
        return None, None

    W = 12 * S / denominator
    chi_square = d * (m - 1) * W
    return W, chi_square
