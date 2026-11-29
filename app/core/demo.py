"""Демонстрационные данные: два проекта из разных предметных областей.

Показывают главное: предмет ранжирования и критерии — это ДАННЫЕ, которые
задаёт администратор. Один и тот же код ранжирует и фильмы, и поставщиков.

Пока математик не подключил БД, интерфейс запускается на этом наборе.
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Dict, List, Sequence

from .models import (
    Alternative,
    Criterion,
    Direction,
    Expert,
    MatrixKind,
    PairwiseMatrix,
    Project,
)


@dataclass
class Dataset:
    """Проект вместе со всеми оценками экспертов."""

    project: Project
    judgements: List[PairwiseMatrix]
    rankings: dict[str, list[str]] = field(default_factory=dict)
    scores: dict[str, dict[str, float]] = field(default_factory=dict)
    priorities: list[str] = field(default_factory=list)
    importance: dict[str, float] = field(default_factory=dict)
    concessions: dict[str, float] = field(default_factory=dict)
    weight_method: str = "rank"
    tied_rankings: dict[str, list[list[str]]] = field(default_factory=dict)


# --------------------------------------------------------------- «кино» (пример)

FILM_CRITERIA = [
    ("K1", "Сюжет и сценарий", Direction.MAXIMIZE),
    ("K2", "Режиссура", Direction.MAXIMIZE),
    ("K3", "Актёрская игра", Direction.MAXIMIZE),
    ("K4", "Визуальный ряд", Direction.MAXIMIZE),
    ("K5", "Музыка", Direction.MAXIMIZE),
]
FILM_ALTERNATIVES = [
    ("A1", "Дюна: Часть третья", "2026"),
    ("A2", "Оппенгеймер", "2023"),
    ("A3", "Бедные-несчастные", "2023"),
    ("A4", "Анатомия падения", "2023"),
    ("A5", "Зона интересов", "2023"),
]
# Базовая матрица критериев (верхний треугольник, шкала Саати).
FILM_CRITERIA_PATTERN = [
    [1, 2, 2, 3, 3],
    [0, 1, 1, 2, 2],
    [0, 0, 1, 2, 2],
    [0, 0, 0, 1, 1],
    [0, 0, 0, 0, 1],
]

# ------------------------------------------------------------ «поставщики» (пример)

SUPPLIER_CRITERIA = [
    ("C1", "Цена за единицу", Direction.MINIMIZE),
    ("C2", "Срок поставки", Direction.MINIMIZE),
    ("C3", "Качество продукции", Direction.MAXIMIZE),
    ("C4", "Надёжность поставщика", Direction.MAXIMIZE),
]
SUPPLIER_ALTERNATIVES = [
    ("S1", "ООО «Северный завод»", "договор №14"),
    ("S2", "АО «Технолайн»", "договор №22"),
    ("S3", "ООО «Промдеталь»", "договор №31"),
    ("S4", "ИП Кравцов", "договор №08"),
]
SUPPLIER_CRITERIA_PATTERN = [
    [1, 2, 2, 3],
    [0, 1, 1, 2],
    [0, 0, 1, 2],
    [0, 0, 0, 1],
]

EXPERTS = [
    ("E1", "И. Петров", "petrov@mai.ru"),
    ("E2", "А. Смирнова", "smirnova@mai.ru"),
    ("E3", "Д. Кузнецов", "kuznetsov@mai.ru"),
]


def film_dataset() -> Dataset:
    project = Project(
        id="kinopremia-2026",
        name="Кинопремия 2026",
        description="Выбор лучшего фильма года · пример предметной области",
        subject_label="фильм",
        subject_plural="фильмы",
        criteria=[Criterion(cid, name, d) for cid, name, d in FILM_CRITERIA],
        alternatives=[
            Alternative(aid, name, {"год": year}) for aid, name, year in FILM_ALTERNATIVES
        ],
        experts=[Expert(eid, name, email) for eid, name, email in EXPERTS],
    )
    priorities = [0.40, 0.24, 0.15, 0.12, 0.09]
    return Dataset(
        project,
        _judgements(project, FILM_CRITERIA_PATTERN, priorities, base_seed=100),
    )


def supplier_dataset() -> Dataset:
    project = Project(
        id="suppliers-2026",
        name="Поставщики комплектующих",
        description="Закупка на 2027 год · пример другой предметной области",
        subject_label="поставщик",
        subject_plural="поставщики",
        criteria=[Criterion(cid, name, d) for cid, name, d in SUPPLIER_CRITERIA],
        alternatives=[
            Alternative(aid, name, {"договор": doc})
            for aid, name, doc in SUPPLIER_ALTERNATIVES
        ],
        experts=[
            Expert("E1", "И. Петров", "petrov@mai.ru"),
            Expert("E3", "Д. Кузнецов", "kuznetsov@mai.ru"),
        ],
    )
    priorities = [0.36, 0.28, 0.20, 0.16]
    return Dataset(
        project,
        _judgements(project, SUPPLIER_CRITERIA_PATTERN, priorities, base_seed=500),
    )


def demo_datasets() -> List[Dataset]:
    return [film_dataset(), supplier_dataset()]


# ------------------------------------------------------------------ генератор

def _judgements(project: Project, criteria_pattern: List[List[int]],
                priorities: Sequence[float], *, base_seed: int) -> List[PairwiseMatrix]:
    """Правдоподобные матрицы Саати для каждого эксперта.

    Матрица критериев берётся из шаблона и слегка «портится» каждым экспертом,
    чтобы отношение согласованности было живым, но в пределах нормы.
    """
    criteria_ids = [c.id for c in project.criteria]
    alt_ids = [a.id for a in project.alternatives]

    matrices: List[PairwiseMatrix] = []
    for expert_index, expert in enumerate(project.experts):
        jitter = 0.10 + 0.05 * expert_index
        matrices.append(
            _matrix_from_pattern(
                criteria_ids, criteria_pattern,
                seed=base_seed + expert_index,
                strength=0.25 + 0.15 * expert_index,
                kind=MatrixKind.CRITERIA,
                expert_id=expert.id,
            )
        )
        for k, criterion in enumerate(project.criteria):
            local = _blend(priorities, k)
            matrices.append(
                _matrix_from_weights(
                    alt_ids, local,
                    seed=base_seed + 100 + expert_index * 10 + k, jitter=jitter,
                    kind=MatrixKind.ALTERNATIVES, expert_id=expert.id,
                    criterion_id=criterion.id,
                )
            )
    return matrices


def _blend(priorities: Sequence[float], shift: int) -> List[float]:
    """Глобальные предпочтения + небольшая поправка под конкретный критерий.

    Так лидер остаётся узнаваемым, но локальные рейтинги по критериям
    отличаются — иначе экран аналитика выглядит подозрительно ровным.
    """
    n = len(priorities)
    rotated = list(priorities[shift % n:]) + list(priorities[:shift % n])
    mixed = [0.75 * a + 0.25 * b for a, b in zip(priorities, rotated)]
    total = sum(mixed)
    return [v / total for v in mixed]


def _matrix_from_pattern(
    ids: Sequence[str],
    pattern: List[List[int]],
    *,
    seed: int,
    strength: float,
    kind: MatrixKind,
    expert_id: str,
) -> PairwiseMatrix:
    """Матрица из шаблона: каждую оценку эксперт может сдвинуть на ±1."""
    rng = random.Random(seed)
    n = len(ids)
    values = [[1.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i + 1, n):
            base = float(pattern[i][j] or 1)
            if rng.random() < strength:
                base = min(9.0, max(1.0, base + rng.choice([-1, 1])))
            values[i][j] = base
            values[j][i] = 1.0 / base
    return PairwiseMatrix(
        kind=kind, row_ids=list(ids), values=values, expert_id=expert_id
    )


def _matrix_from_weights(
    ids: Sequence[str],
    weights: Sequence[float],
    *,
    seed: int,
    jitter: float = 0.0,
    kind: MatrixKind,
    expert_id: str,
    criterion_id: str | None = None,
) -> PairwiseMatrix:
    n = len(ids)
    rng = random.Random(seed)
    values = [[1.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i + 1, n):
            ratio = (weights[i] / weights[j]) * (1 + rng.uniform(-jitter, jitter))
            snapped = _snap_to_saaty(ratio)
            values[i][j] = snapped
            values[j][i] = 1.0 / snapped
    return PairwiseMatrix(
        kind=kind,
        row_ids=list(ids),
        values=values,
        expert_id=expert_id,
        criterion_id=criterion_id,
    )


def _snap_to_saaty(value: float) -> float:
    """Округлить отношение к ближайшему допустимому значению шкалы Саати."""
    value = min(max(value, 1 / 9), 9.0)
    if value >= 1.0:
        return float(min(9, max(1, round(value))))
    inverse = 1.0 / value
    return 1.0 / min(9, max(1, round(inverse)))


def expert_progress(judgements: Sequence[PairwiseMatrix],
                    project: Project) -> Dict[str, tuple[int, int]]:
    """id эксперта -> (заполнено матриц, всего матриц)."""
    total = 1 + len(project.criteria)
    result: Dict[str, tuple[int, int]] = {}
    for expert in project.experts:
        done = sum(
            1 for m in judgements
            if m.expert_id == expert.id and m.is_complete()
        )
        result[expert.id] = (done, total)
    return result
