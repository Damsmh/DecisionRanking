"""Контракт между математикой и интерфейсом.

UI зависит ТОЛЬКО от этого протокола и от DTO из models.py.
Реализацию пишет математический модуль. Шаблон для неё — core/template.py,
временная демо-реализация — core/reference.py (её заменяет модуль товарища).

Правило: ни одна функция здесь не знает про Qt, окна и кнопки.
"""
from __future__ import annotations

from typing import Dict, Iterable, Protocol, Sequence, runtime_checkable

from .models import (
    CalculationResult,
    ConsistencyReport,
    Method,
    PairwiseMatrix,
    Project,
)


class IncompleteMatrixError(ValueError):
    """Матрица заполнена не полностью — считать нельзя."""


@runtime_checkable
class DecisionEngine(Protocol):
    """Всё, что интерфейсу нужно от математики."""

    name: str

    def local_weights(self, matrix: PairwiseMatrix) -> Dict[str, float]:
        """Локальные приоритеты: id объекта -> вес (сумма = 1).

        Для неполной матрицы — IncompleteMatrixError.
        """
        ...

    def consistency(self, matrix: PairwiseMatrix) -> ConsistencyReport:
        """λmax, ИС, ОС для одной матрицы."""
        ...

    def aggregate(self, matrices: Sequence[PairwiseMatrix]) -> PairwiseMatrix:
        """Свести оценки нескольких экспертов в одну матрицу.

        Базовая реализация — среднее геометрическое поэлементно.
        """
        ...

    def calculate(
        self,
        project: Project,
        judgements: Iterable[PairwiseMatrix],
        method: Method = Method.AHP,
    ) -> CalculationResult:
        """Полный расчёт: веса критериев, локальные приоритеты, рейтинг."""
        ...


# ---------------------------------------------------------------------------
# Что должен уметь UI-слой (для полноты картины, реализуется в ui/)
# ---------------------------------------------------------------------------
#
# 1. Хранить черновики: PairwiseMatrix — обычный dataclass, копируется и
#    сериализуется без магии (см. services/store.py).
# 2. Показывать прогресс: matrix.filled_count() / matrix.total_count().
# 3. Показывать согласованность сразу: engine.consistency(matrix).
# 4. Никогда не считать средние, суммы и нормировки самостоятельно.
