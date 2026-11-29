"""Общие блоки результата: рейтинг, веса, согласованность.

Используются и на экране администратора (вкладка «Результаты»), и на экране
аналитика. Виджеты ничего не считают — только рисуют DTO.
"""
from __future__ import annotations

from typing import Iterable

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ..core.models import CalculationResult, MatrixKind, Project
from ..services.state import AppState
from .widgets import Dot, ProgressBar, RankBadge, Rule, clear_layout


class RankingView(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._box = QVBoxLayout(self)
        self._box.setContentsMargins(0, 0, 0, 0)
        self._box.setSpacing(0)

    def set_data(self, project: Project, result: CalculationResult | None) -> None:
        clear_layout(self._box)
        if result is None or not result.ranking:
            self._box.addWidget(_placeholder("Недостаточно данных для расчёта"))
            return

        best = max((entry.score for entry in result.ranking), default=1.0) or 1.0
        for index, entry in enumerate(result.ranking):
            if index:
                self._box.addWidget(Rule())
            self._box.addWidget(_RankingRow(project, entry, best))
        self._box.addStretch(1)


class _RankingRow(QWidget):
    def __init__(self, project: Project, entry, best: float, parent=None):
        super().__init__(parent)
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 7, 0, 7)
        row.setSpacing(10)

        row.addWidget(RankBadge(entry.rank, first=entry.rank == 1))

        name = QLabel(entry.name)
        name.setToolTip(f"{entry.alternative_id} · {entry.name}")
        name.setMinimumWidth(90)
        row.addWidget(name, 1)

        bar = ProgressBar(height=4)
        bar.set_fraction(entry.score / best if best else 0)
        bar.setFixedWidth(104)
        row.addWidget(bar)

        score = QLabel(_num(entry.score))
        score.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        score.setFixedWidth(46)
        score.setStyleSheet("font-weight:600;")
        row.addWidget(score)


class WeightsView(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._box = QVBoxLayout(self)
        self._box.setContentsMargins(0, 0, 0, 0)
        self._box.setSpacing(7)

    def set_data(self, project: Project, result: CalculationResult | None) -> None:
        clear_layout(self._box)
        weights = result.weights if result else {}
        known = [w for w in weights.values() if w is not None]
        if not known:
            self._box.addWidget(_placeholder("Веса ещё не рассчитаны"))
            return
        maximum = max(known) or 1.0
        for criterion in project.criteria:
            weight = weights.get(criterion.id)
            row = QWidget()
            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(0, 0, 0, 0)
            row_layout.setSpacing(8)

            code = QLabel(criterion.id)
            code.setObjectName("Faint")
            code.setFixedWidth(24)
            row_layout.addWidget(code)

            name = QLabel(criterion.name)
            name.setToolTip(criterion.name)
            name.setFixedWidth(112)
            row_layout.addWidget(name)

            if weight is None:
                row_layout.addWidget(_placeholder("нет оценок", small=True), 1)
                value = QLabel("—")
                value.setObjectName("Muted")
                value.setFixedWidth(36)
                value.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
                row_layout.addWidget(value)
            else:
                bar = ProgressBar(height=6)
                bar.set_fraction(weight / maximum if maximum else 0)
                row_layout.addWidget(bar, 1)
                value = QLabel(_num(weight))
                value.setFixedWidth(36)
                value.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
                value.setStyleSheet("font-size:8.5pt;")
                row_layout.addWidget(value)
            self._box.addWidget(row)
        self._box.addStretch(1)


class MatrixConsistencyTable(QTableWidget):
    HEADERS = ["Эксперт", "Матрица", "Размер", "Заполнено", "λmax", "ИС", "ОС", "Вердикт"]

    def __init__(self, parent=None):
        super().__init__(0, len(self.HEADERS), parent)
        self.setHorizontalHeaderLabels(self.HEADERS)
        self.verticalHeader().setVisible(False)
        self.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.setSelectionMode(QAbstractItemView.NoSelection)
        self.setShowGrid(False)
        header = self.horizontalHeader()
        header.setStretchLastSection(False)
        header.setSectionResizeMode(1, QHeaderView.Stretch)
        header.setSectionResizeMode(7, QHeaderView.ResizeToContents)
        self.setColumnWidth(0, 150)
        self.setColumnWidth(2, 70)
        self.setColumnWidth(3, 90)
        self.setColumnWidth(4, 70)
        self.setColumnWidth(5, 70)
        self.setColumnWidth(6, 70)
        self.verticalHeader().setDefaultSectionSize(30)

    def set_data(self, project: Project, state: AppState) -> None:
        names = {c.id: c.name for c in project.criteria}
        experts = {e.id: e.name for e in project.experts}
        rows: list[tuple] = []
        for expert in project.experts:
            for matrix in state.judgements:
                if matrix.expert_id != expert.id:
                    continue
                if matrix.kind == MatrixKind.CRITERIA:
                    label = "Критерии × критерии"
                else:
                    cid = matrix.criterion_id or ""
                    label = f"{cid} · {names.get(cid, cid)}"
                rows.append((expert.name, label, matrix))

        self.setRowCount(len(rows))
        for row, (expert_name, label, matrix) in enumerate(rows):
            self.setItem(row, 0, _cell(expert_name))
            self.setItem(row, 1, _cell(label))
            self.setItem(row, 2, _cell(f"{matrix.size}×{matrix.size}", right=True))
            done, total = matrix.filled_count(), matrix.total_count()
            self.setItem(row, 3, _cell(f"{done} / {total}", right=True))

            report = None
            if matrix.is_complete() and matrix.size >= 3:
                try:
                    report = state.engine.consistency(matrix)
                except Exception:
                    report = None
            if report is not None:
                self.setItem(row, 4, _cell(_num(report.lambda_max), right=True))
                self.setItem(row, 5, _cell(_num(report.ci, 4), right=True))
                self.setItem(row, 6, _cell(_num(report.cr), right=True))
                verdict = _verdict(report.is_acceptable)
            elif matrix.is_complete():
                verdict = _verdict(True, text="мало объектов")
            else:
                verdict = _verdict(False, text="не заполнена")
            self.setCellWidget(row, 7, verdict)


def _verdict(ok: bool, text: str | None = None):
    holder = QWidget()
    layout = QHBoxLayout(holder)
    layout.setContentsMargins(4, 0, 4, 0)
    layout.setSpacing(6)
    layout.addWidget(Dot("ok" if ok else "warn"))
    label = QLabel(text or ("согласована" if ok else "выше порога"))
    label.setObjectName("Tiny" if not ok else "Muted")
    layout.addWidget(label)
    layout.addStretch(1)
    return holder


class CheckList(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._box = QVBoxLayout(self)
        self._box.setContentsMargins(0, 0, 0, 0)
        self._box.setSpacing(7)

    def set_items(self, items: Iterable[tuple[str, str]]) -> None:
        clear_layout(self._box)
        for text, tone in items:
            row = QWidget()
            layout = QHBoxLayout(row)
            layout.setContentsMargins(0, 0, 0, 0)
            layout.setSpacing(7)
            layout.addWidget(Dot(tone))
            label = QLabel(text)
            label.setWordWrap(True)
            label.setObjectName("WarnText" if tone in ("warn", "bad") else "Muted")
            layout.addWidget(label, 1)
            self._box.addWidget(row)
        self._box.addStretch(1)


def _placeholder(text: str, small: bool = False) -> QLabel:
    label = QLabel(text)
    label.setObjectName("Tiny" if small else "Muted")
    label.setWordWrap(True)
    return label


def _cell(text: str, right: bool = False) -> QTableWidgetItem:
    item = QTableWidgetItem(text)
    if right:
        item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
    return item


def _num(value: float, digits: int = 3) -> str:
    return f"{value:.{digits}f}".replace(".", ",")
