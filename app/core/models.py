"""Доменные модели. Никаких импортов UI — модуль чистый.

Все объекты проектируются так, чтобы их можно было сериализовать в JSON
и передавать между слоями без потерь.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional


class Role(str, Enum):
    ADMIN = "admin"
    EXPERT = "expert"
    ANALYST = "analyst"


class Direction(str, Enum):
    """Направление критерия: чем больше — тем лучше, или наоборот."""

    MAXIMIZE = "max"
    MINIMIZE = "min"


class MatrixKind(str, Enum):
    """Что сравнивается в матрице."""

    CRITERIA = "criteria"        # критерии между собой
    ALTERNATIVES = "alternatives"  # альтернативы по одному критерию


class Method(str, Enum):
    AHP = "ahp"
    BORDA = "borda"
    CONDORCET = "condorcet"
    WEIGHTED_SUM = "weighted_sum"


@dataclass(frozen=True)
class Criterion:
    id: str
    name: str
    direction: Direction = Direction.MAXIMIZE
    comment: str = ""


@dataclass(frozen=True)
class Alternative:
    id: str
    name: str
    meta: Dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class Expert:
    id: str
    name: str
    email: str = ""
    role: Role = Role.EXPERT


@dataclass
class Project:
    """Одна задача выбора. Предметная область — это данные, а не код.

    «Фильмы», «поставщики», «ноутбуки» — всё это проект, у которого
    администратор задал свои критерии и свои альтернативы. UI подписывает
    разделы словами subject_plural, поэтому приложение не привязано к кино.
    """

    id: str
    name: str
    description: str = ""
    subject_label: str = "альтернатива"    # ед. ч.: фильм, поставщик
    subject_plural: str = "альтернативы"   # мн. ч.: фильмы, поставщики
    criteria: List[Criterion] = field(default_factory=list)
    alternatives: List[Alternative] = field(default_factory=list)
    experts: List[Expert] = field(default_factory=list)

    def criterion(self, cid: str) -> Optional[Criterion]:
        return next((c for c in self.criteria if c.id == cid), None)

    def alternative(self, aid: str) -> Optional[Alternative]:
        return next((a for a in self.alternatives if a.id == aid), None)


@dataclass
class PairwiseMatrix:
    """Матрица парных сравнений по шкале Саати (1..9 и обратные 1/k).

    values — ПОЛНАЯ матрица n×n. Инвариант: values[i][i] == 1 и
    values[j][i] == 1 / values[i][j]. UI редактирует только верхний
    треугольник, нижний считается сам.
    """

    kind: MatrixKind
    row_ids: List[str]
    values: List[List[float]]
    expert_id: str
    criterion_id: Optional[str] = None  # задан для MatrixKind.ALTERNATIVES
    comment: str = ""

    @property
    def size(self) -> int:
        return len(self.row_ids)

    def index_of(self, obj_id: str) -> int:
        return self.row_ids.index(obj_id)

    def get(self, row_id: str, col_id: str) -> float:
        return self.values[self.index_of(row_id)][self.index_of(col_id)]

    @classmethod
    def empty(cls, kind: MatrixKind, ids: List[str], expert_id: str,
              criterion_id: Optional[str] = None) -> "PairwiseMatrix":
        n = len(ids)
        return cls(
            kind=kind,
            row_ids=list(ids),
            values=[[1.0 if i == j else 0.0 for j in range(n)] for i in range(n)],
            expert_id=expert_id,
            criterion_id=criterion_id,
        )

    def is_complete(self) -> bool:
        """Заполнены ли все сравнения верхнего треугольника."""
        for i in range(self.size):
            for j in range(i + 1, self.size):
                if self.values[i][j] <= 0:
                    return False
        return True

    def filled_count(self) -> int:
        n = self.size
        total = n * (n - 1) // 2
        done = sum(1 for i in range(n) for j in range(i + 1, n) if self.values[i][j] > 0)
        return done if total else 0

    def total_count(self) -> int:
        n = self.size
        return n * (n - 1) // 2


# ---------------------------------------------------------------- результаты


@dataclass(frozen=True)
class ConsistencyReport:
    """Оценка согласованности матрицы (метод Саати)."""

    n: int
    lambda_max: float
    ci: float   # индекс согласованности
    cr: float   # отношение согласованности, порог 0.10
    threshold: float = 0.10

    @property
    def is_acceptable(self) -> bool:
        return self.cr <= self.threshold


@dataclass(frozen=True)
class RankingEntry:
    alternative_id: str
    name: str
    score: float
    rank: int
    by_criterion: Dict[str, float] = field(default_factory=dict)


@dataclass(frozen=True)
class CalculationResult:
    """Всё, что нужно UI для экрана аналитика.

    UI не считает ничего сам: он только рисует это DTO.
    """

    method: Method
    computed_at: str
    weights: Dict[str, float]                      # criterion_id -> вес
    ranking: List[RankingEntry]                    # отсортирован по score desc
    criteria_consistency: Optional[ConsistencyReport]
    matrix_consistency: Dict[str, ConsistencyReport]  # criterion_id -> отчёт
    warnings: List[str] = field(default_factory=list)

    def weight_of(self, cid: str) -> float:
        return self.weights.get(cid, 0.0)

    def leader(self) -> Optional[RankingEntry]:
        return self.ranking[0] if self.ranking else None
