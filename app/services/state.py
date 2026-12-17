"""Состояние проектов и принятых экспертных оценок."""
from collections.abc import Sequence

from PySide6.QtCore import QObject, Signal

from ..core.models import Alternative, Dataset, Expert, MatrixKind, PairwiseMatrix, Project
from ..core.ranking import TiedRankingSummary, StrictRankingSummary, is_valid_rank, summarize_with_ties, summarize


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
        self.datasets.append(Dataset(project))
        self.select(len(self.datasets) - 1)
        return self._index

    def remove_current_project(self) -> None:
        del self.datasets[self._index]
        if not self.datasets:
            self.datasets.append(Dataset(Project("P1", "Новый проект")))
        self._index = min(self._index, len(self.datasets) - 1)
        self.project_changed.emit()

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
        for ranks in dataset.tied_ranks.values():
            ranks.pop(alternative_id, None)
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
        dataset.tied_ranks.pop(expert_id, None)
        self.project.experts = [e for e in self.project.experts if e.id != expert_id]
        dataset.judgements = [m for m in dataset.judgements if m.expert_id != expert_id]
        self.changed.emit()

    def set_tied_ranking(self, expert_id: str, ranks: dict[str, float]) -> None:
        if not any(expert.id == expert_id for expert in self.project.experts):
            raise ValueError("Выберите эксперта для ввода оценки.")
        if not self._is_complete_ballot(ranks):
            raise ValueError("Заполните все ранги от 1 до числа альтернатив с шагом 0,5.")
        self.dataset.tied_ranks[expert_id] = ranks.copy()
        self.changed.emit()

    def saved_tied_ranks(self, expert_id: str | None) -> dict[str, float]:
        dataset = self.dataset
        if expert_id in dataset.tied_ranks:
            ranks = dataset.tied_ranks[expert_id]
            return ranks.copy() if isinstance(ranks, dict) else {}

        # Старый JSON хранил группы от лучших к худшим. Восстанавливаем ранги
        # как среднее баллов занятых внутри группы позиций.
        ids = {alternative.id for alternative in self.project.alternatives}
        groups = dataset.tied_rankings.get(expert_id, [])
        if not isinstance(groups, list):
            return {}
        filtered_groups = []
        seen = set()
        for group in groups:
            if not isinstance(group, list):
                continue
            members = []
            for key in group:
                if isinstance(key, str) and key in ids and key not in seen:
                    members.append(key)
                    seen.add(key)
            if members:
                filtered_groups.append(members)

        ranks = {}
        next_rank = len(seen)
        for group in filtered_groups:
            rank = next_rank - (len(group) - 1) / 2
            ranks.update(dict.fromkeys(group, rank))
            next_rank -= len(group)
        return ranks

    def tied_ballots(self) -> dict[str, dict[str, float]]:
        ballots = {}
        for expert in self.project.experts:
            ranks = self.saved_tied_ranks(expert.id)
            if self._is_complete_ballot(ranks):
                ballots[expert.id] = ranks
        return ballots

    def ranking_summary(
        self, ballots: dict[str, dict[str, float]]
    ) -> TiedRankingSummary | None:
        if not ballots:
            return None
        r_is = [
            [ranks[alternative.id] for ranks in ballots.values()]
            for alternative in self.project.alternatives
        ]
        return summarize_with_ties(r_is)

    def _is_complete_ballot(self, ranks: dict[str, float]) -> bool:
        ids = {alternative.id for alternative in self.project.alternatives}
        return len(ids) >= 2 and ranks.keys() == ids and all(
            is_valid_rank(rank, len(ids)) for rank in ranks.values()
        )

    def set_strict_ranking(self, expert_id: str, ranks: dict[str, int]) -> None:
        if not any(expert.id == expert_id for expert in self.project.experts):
            raise ValueError("Выберите эксперта для ввода оценки.")

        if not self._is_complete_strict_ballot(ranks):
            raise ValueError("Заполните все целые ранги от 1 до числа альтернатив (без повторов).")

        self.dataset.rankings[expert_id] = ranks.copy()
        self.changed.emit()

    def saved_strict_ranks(self, expert_id: str | None) -> dict[str, int]:
        if expert_id is None:
            return {}
        dataset = self.dataset
        ranks = dataset.rankings.get(expert_id, {})

        ids = {alternative.id for alternative in self.project.alternatives}
        if isinstance(ranks, dict) and ranks.keys() == ids:
            return ranks.copy()
        return {}

    def strict_ballots(self) -> dict[str, dict[str, int]]:
        ballots = {}
        for expert in self.project.experts:
            ranks = self.saved_strict_ranks(expert.id)
            if self._is_complete_strict_ballot(ranks):
                ballots[expert.id] = ranks
        return ballots

    def strict_ranking_summary(
            self, ballots: dict[str, dict[str, int]]
    ) -> StrictRankingSummary | None:
        if not ballots:
            return None

        active_experts = [e for e in self.project.experts if e.id in ballots]

        r_is = [
            [ballots[e.id][alternative.id] for e in active_experts]
            for alternative in self.project.alternatives
        ]
        return summarize(r_is)

    def _is_complete_strict_ballot(self, ranks: dict[str, int]) -> bool:
        ids = {alternative.id for alternative in self.project.alternatives}
        if len(ids) < 2 or ranks.keys() != ids:
            return False

        values = list(ranks.values())
        if not all(type(v) in (int, float) and v % 1 == 0 for v in values):
            return False

        if len(set(values)) != len(values):
            return False

        return sorted(values) == list(range(1, len(ids) + 1))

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
