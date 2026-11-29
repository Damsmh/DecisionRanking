"""Состояние приложения: проекты, оценки, действия администратора.

Это единственное место, где интерфейс меняет данные. Все изменения
проходят через этот объект, поэтому математику легко подключить к тому же
состоянию (сохранение в БД, загрузка оценок и т. п.).
"""
from __future__ import annotations

from typing import List, Optional, Sequence

from PySide6.QtCore import QObject, Signal

from ..core.demo import Dataset, expert_progress
from ..core.engine import DecisionEngine
from ..core.lab3 import LabInputs, LabMethod, LabResult
from ..core.ranking import (
    RankingSummary, is_complete_grouping, is_complete_order, summarize, summarize_with_ties,
)
from ..core.models import (
    Alternative,
    CalculationResult,
    Criterion,
    Direction,
    Expert,
    MatrixKind,
    Method,
    PairwiseMatrix,
    Project,
)


class AppState(QObject):
    changed = Signal()
    project_changed = Signal()

    def __init__(self, datasets: Sequence[Dataset], engine: DecisionEngine, parent=None):
        super().__init__(parent)
        self.datasets: List[Dataset] = list(datasets)
        self.engine = engine
        self._index = 0

    # ------------------------------------------------------------- проекты

    @property
    def dataset(self) -> Dataset:
        return self.datasets[self._index]

    @property
    def index(self) -> int:
        return self._index

    @property
    def project(self) -> Project:
        return self.dataset.project

    @property
    def judgements(self) -> List[PairwiseMatrix]:
        return self.dataset.judgements

    def select(self, index: int) -> None:
        if index == self._index or not (0 <= index < len(self.datasets)):
            return
        self._index = index
        self.project_changed.emit()

    def notify(self) -> None:
        """Данные изменились (например, эксперт поправил матрицу)."""
        self.changed.emit()

    def add_project(self, name: str, subject_label: str, subject_plural: str,
                    description: str = "") -> int:
        """Новый пустой проект. Критерии и объекты администратор добавит сам."""
        used = {dataset.project.id for dataset in self.datasets}
        number = len(self.datasets) + 1
        while f"P{number}" in used:
            number += 1
        project = Project(
            id=f"P{number}",
            name=name,
            description=description,
            subject_label=subject_label,
            subject_plural=subject_plural,
        )
        self.datasets.append(Dataset(project, []))
        self._index = len(self.datasets) - 1
        self.project_changed.emit()
        return self._index

    # ------------------------------------------------------- критерии (админ)

    def add_criterion(self, name: str, direction: Direction = Direction.MAXIMIZE) -> Criterion:
        criterion = Criterion(self._next_id("K"), name, direction)
        self.project.criteria.append(criterion)
        for expert in self.project.experts:
            self.judgements.append(
                PairwiseMatrix.empty(
                    MatrixKind.ALTERNATIVES,
                    [a.id for a in self.project.alternatives],
                    expert.id,
                    criterion.id,
                )
            )
        self.changed.emit()
        return criterion

    def remove_criterion(self, criterion_id: str) -> None:
        self.dataset.priorities = [key for key in self.dataset.priorities if key != criterion_id]
        self.dataset.importance.pop(criterion_id, None)
        self.dataset.concessions.pop(criterion_id, None)
        for scores in self.dataset.scores.values():
            scores.pop(criterion_id, None)
        self.project.criteria = [c for c in self.project.criteria if c.id != criterion_id]
        self.dataset.judgements = [
            m for m in self.judgements
            if not (m.kind == MatrixKind.ALTERNATIVES and m.criterion_id == criterion_id)
        ]
        self.changed.emit()

    def rename_criterion(self, criterion_id: str, name: str, direction: Direction) -> None:
        for i, criterion in enumerate(self.project.criteria):
            if criterion.id == criterion_id:
                self.project.criteria[i] = Criterion(criterion_id, name, direction)
                break
        self.changed.emit()

    # --------------------------------------------------- альтернативы (админ)

    def add_alternative(self, name: str, meta: Optional[dict] = None) -> Alternative:
        alternative = Alternative(self._next_id("A"), name, meta or {})
        self.project.alternatives.append(alternative)
        for matrix in self.judgements:
            if matrix.kind == MatrixKind.ALTERNATIVES:
                _append_vector(matrix, alternative.id)
        self.changed.emit()
        return alternative

    def remove_alternative(self, alternative_id: str) -> None:
        self.dataset.scores.pop(alternative_id, None)
        for ranking in self.dataset.rankings.values():
            if alternative_id in ranking:
                ranking.remove(alternative_id)
        for expert_id, groups in self.dataset.tied_rankings.items():
            remaining = [[key for key in group if key != alternative_id] for group in groups]
            self.dataset.tied_rankings[expert_id] = [group for group in remaining if group]
        self.project.alternatives = [
            a for a in self.project.alternatives if a.id != alternative_id
        ]
        for matrix in self.judgements:
            if matrix.kind == MatrixKind.ALTERNATIVES:
                _drop_vector(matrix, alternative_id)
        self.changed.emit()

    # --------------------------------------------------------- эксперты (админ)

    def add_expert(self, name: str, email: str = "") -> Expert:
        expert = Expert(self._next_id("E"), name, email)
        self.project.experts.append(expert)
        alt_ids = [a.id for a in self.project.alternatives]
        self.judgements.append(
            PairwiseMatrix.empty(
                MatrixKind.CRITERIA, [c.id for c in self.project.criteria], expert.id
            )
        )
        for criterion in self.project.criteria:
            self.judgements.append(
                PairwiseMatrix.empty(
                    MatrixKind.ALTERNATIVES, alt_ids, expert.id, criterion.id
                )
            )
        self.changed.emit()
        return expert

    def remove_expert(self, expert_id: str) -> None:
        self.dataset.rankings.pop(expert_id, None)
        self.dataset.tied_rankings.pop(expert_id, None)
        self.project.experts = [e for e in self.project.experts if e.id != expert_id]
        self.dataset.judgements = [
            m for m in self.judgements if m.expert_id != expert_id
        ]
        self.changed.emit()

    # ------------------------------------------------------------- оценки

    def set_ranking(self, expert_id: str, order: list[str]) -> None:
        ids = {alternative.id for alternative in self.project.alternatives}
        if not any(expert.id == expert_id for expert in self.project.experts) or not is_complete_order(order, ids):
            raise ValueError("Укажите порядок всех альтернатив для выбранного эксперта.")
        self.dataset.rankings[expert_id] = list(order)
        self.notify()

    def set_tied_ranking(self, expert_id: str, groups: list[list[str]]) -> None:
        ids = {alternative.id for alternative in self.project.alternatives}
        if not any(expert.id == expert_id for expert in self.project.experts) or not is_complete_grouping(groups, ids):
            raise ValueError("Укажите группу для каждой альтернативы выбранного эксперта.")
        self.dataset.tied_rankings[expert_id] = [group.copy() for group in groups]
        self.notify()

    def ranking_summary(self, tied: bool = False) -> RankingSummary:
        if tied:
            return summarize_with_ties(self.project, self.dataset.tied_rankings)
        return summarize(self.project, self.dataset.rankings)

    def set_score(self, alternative_id: str, criterion_id: str, value: float | None) -> None:
        row = self.dataset.scores.setdefault(alternative_id, {})
        if value is None:
            row.pop(criterion_id, None)
        else:
            row[criterion_id] = value
        self.notify()

    def set_lab_preferences(self, order, importance, concessions, weight_method) -> None:
        self.dataset.priorities = order
        self.dataset.importance = importance
        self.dataset.concessions = concessions
        self.dataset.weight_method = weight_method
        self.notify()

    def matrix_of(self, expert_id: str, criterion_id: Optional[str]) -> Optional[PairwiseMatrix]:
        """criterion_id=None → матрица критериев."""
        for matrix in self.judgements:
            if matrix.expert_id != expert_id:
                continue
            if criterion_id is None:
                if matrix.kind == MatrixKind.CRITERIA:
                    return matrix
            elif matrix.kind == MatrixKind.ALTERNATIVES and matrix.criterion_id == criterion_id:
                return matrix
        return None

    def set_comparison(self, matrix: PairwiseMatrix, i: int, j: int, value: float) -> None:
        matrix.values[i][j] = value
        matrix.values[j][i] = 1.0 / value if value else 0.0
        self.changed.emit()

    def progress(self) -> dict[str, tuple[int, int]]:
        return expert_progress(self.judgements, self.project)

    def overall_progress(self) -> tuple[int, int]:
        progress = self.progress()
        done = sum(d for d, _ in progress.values())
        total = sum(t for _, t in progress.values())
        return done, total

    # ------------------------------------------------------------- расчёт

    def result(self, method: Method = Method.AHP) -> CalculationResult:
        return self.engine.calculate(self.project, list(self.judgements), method)

    def lab_result(self, method: LabMethod) -> LabResult:
        calculate = getattr(self.engine, "calculate_lab3", None)
        if calculate is None:
            raise NotImplementedError("Математический модуль ЛР № 3 ещё не подключён.")
        ds = self.dataset
        inputs = LabInputs(
            {key: row.copy() for key, row in ds.scores.items()},
            list(ds.priorities), ds.importance.copy(), ds.concessions.copy(), ds.weight_method,
        )
        return calculate(self.project, inputs, method)

    # ------------------------------------------------------------- служебное

    def _next_id(self, prefix: str) -> str:
        used = set()
        used.update(c.id for c in self.project.criteria)
        used.update(a.id for a in self.project.alternatives)
        used.update(e.id for e in self.project.experts)
        number = 1
        while f"{prefix}{number}" in used:
            number += 1
        return f"{prefix}{number}"


def _append_vector(matrix: PairwiseMatrix, new_id: str) -> None:
    """Добавить альтернативу в матрицу: новые сравнения пока не заполнены (0)."""
    matrix.row_ids.append(new_id)
    for row in matrix.values:
        row.append(0.0)
    matrix.values.append([0.0] * (len(matrix.row_ids) - 1) + [1.0])


def _drop_vector(matrix: PairwiseMatrix, drop_id: str) -> None:
    if drop_id not in matrix.row_ids:
        return
    index = matrix.row_ids.index(drop_id)
    matrix.row_ids.pop(index)
    matrix.values.pop(index)
    for row in matrix.values:
        row.pop(index)
