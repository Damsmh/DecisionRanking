"""Состояние проектов и принятых экспертных оценок."""
from collections.abc import Sequence

from PySide6.QtCore import QObject, Signal

from ..core.demo import Dataset
from ..core.models import Alternative, Expert, MatrixKind, PairwiseMatrix, Project
from ..core.ranking import (
    RankingSummary, is_complete_grouping, is_complete_order, summarize, summarize_with_ties,
)


class AppState(QObject):
    changed = Signal()
    project_changed = Signal()

    def __init__(self, datasets: Sequence[Dataset], parent=None):
        super().__init__(parent)
        self.datasets = list(datasets)
        self._index = 0

    @property
    def dataset(self) -> Dataset:
        return self.datasets[self._index]

    @property
    def index(self) -> int:
        return self._index

    @property
    def project(self) -> Project:
        return self.dataset.project

    def select(self, index: int) -> None:
        if index != self._index and 0 <= index < len(self.datasets):
            self._index = index
            self.project_changed.emit()

    def add_project(self, name: str, subject_label: str = "альтернатива",
                    subject_plural: str = "альтернативы", description: str = "") -> int:
        used = {dataset.project.id for dataset in self.datasets}
        number = len(self.datasets) + 1
        while f"P{number}" in used:
            number += 1
        project = Project(
            id=f"P{number}", name=name, description=description,
            subject_label=subject_label, subject_plural=subject_plural,
        )
        self.datasets.append(Dataset(project, []))
        self.select(len(self.datasets) - 1)
        return self._index

    def add_alternative(self, name: str, meta: dict | None = None) -> Alternative:
        alternative = Alternative(self._next_id("A"), name, meta or {})
        self.project.alternatives.append(alternative)
        self.changed.emit()
        return alternative

    def remove_alternative(self, alternative_id: str) -> None:
        dataset = self.dataset
        dataset.scores.pop(alternative_id, None)
        for ranking in dataset.rankings.values():
            if alternative_id in ranking:
                ranking.remove(alternative_id)
        for expert_id, groups in dataset.tied_rankings.items():
            remaining = [[key for key in group if key != alternative_id] for group in groups]
            dataset.tied_rankings[expert_id] = [group for group in remaining if group]
        self.project.alternatives = [
            a for a in self.project.alternatives if a.id != alternative_id
        ]
        # Старые JSON сохраняют матрицы, поэтому удаляем ссылку и из них.
        for matrix in dataset.judgements:
            if matrix.kind == MatrixKind.ALTERNATIVES:
                _drop_vector(matrix, alternative_id)
        self.changed.emit()

    def add_expert(self, name: str, email: str = "") -> Expert:
        expert = Expert(self._next_id("E"), name, email)
        self.project.experts.append(expert)
        self.changed.emit()
        return expert

    def remove_expert(self, expert_id: str) -> None:
        dataset = self.dataset
        dataset.rankings.pop(expert_id, None)
        dataset.tied_rankings.pop(expert_id, None)
        self.project.experts = [e for e in self.project.experts if e.id != expert_id]
        dataset.judgements = [m for m in dataset.judgements if m.expert_id != expert_id]
        self.changed.emit()

    def set_ranking(self, expert_id: str, order: list[str]) -> None:
        ids = self._ballot_alternatives(expert_id)
        if not is_complete_order(order, ids):
            raise ValueError("Укажите порядок всех альтернатив.")
        self.dataset.rankings[expert_id] = order.copy()
        self.changed.emit()

    def set_tied_ranking(self, expert_id: str, groups: list[list[str]]) -> None:
        ids = self._ballot_alternatives(expert_id)
        if not is_complete_grouping(groups, ids):
            raise ValueError("Укажите группу для каждой альтернативы.")
        self.dataset.tied_rankings[expert_id] = [group.copy() for group in groups]
        self.changed.emit()

    def ranking_summary(self, tied: bool = False) -> RankingSummary:
        if tied:
            return summarize_with_ties(self.project, self.dataset.tied_rankings)
        return summarize(self.project, self.dataset.rankings)

    def _ballot_alternatives(self, expert_id: str) -> set[str]:
        if not any(expert.id == expert_id for expert in self.project.experts):
            raise ValueError("Выберите эксперта для ввода оценки.")
        return {alternative.id for alternative in self.project.alternatives}

    def _next_id(self, prefix: str) -> str:
        used = {entry.id for entry in (
            *self.project.alternatives, *self.project.experts, *self.project.criteria,
        )}
        number = 1
        while f"{prefix}{number}" in used:
            number += 1
        return f"{prefix}{number}"


def _drop_vector(matrix: PairwiseMatrix, alternative_id: str) -> None:
    if alternative_id not in matrix.row_ids:
        return
    index = matrix.row_ids.index(alternative_id)
    matrix.row_ids.pop(index)
    matrix.values.pop(index)
    for row in matrix.values:
        row.pop(index)
