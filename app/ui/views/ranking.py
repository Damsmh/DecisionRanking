"""Ввод порядка предпочтений и сводка экспертных рангов."""
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QAbstractItemView, QHeaderView, QHBoxLayout, QLabel, QListWidget,
    QListWidgetItem, QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from ...core.ranking import summarize

STRICT_RANKING_TITLE = "Ранжирование без связанных рангов"
TIED_RANKING_TITLE = "Ранжирование со связанными рангами"


def tied_ranking_placeholder() -> QLabel:
    label = QLabel("Простое ранжирование со связанными рангами в разработке.")
    label.setAlignment(Qt.AlignTop | Qt.AlignLeft)
    label.setMargin(16)
    label.setWordWrap(True)
    return label


class RankingEditor(QWidget):
    save_requested = Signal()

    def __init__(self, state):
        super().__init__()
        self.state = state
        self.expert_id = None
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(
            "Расположите альтернативы от лучшей к худшей. "
            "Лучшей будет присвоен максимальный ранг, худшей — 1."
        ))
        self.order = QListWidget()
        self.order.setDragDropMode(QAbstractItemView.InternalMove)
        self.order.model().rowsMoved.connect(self._mark_pending)
        layout.addWidget(self.order)
        row = QHBoxLayout()
        for title, step in (("↑ Выше", -1), ("↓ Ниже", 1)):
            button = QPushButton(title)
            button.clicked.connect(lambda checked=False, offset=step: self._move(offset))
            row.addWidget(button)
        self.status = QLabel()
        row.addWidget(self.status, 1)
        self.confirm = QPushButton("Принять порядок")
        self.confirm.setProperty("role", "primary")
        self.confirm.clicked.connect(self._accept)
        row.addWidget(self.confirm)
        save = QPushButton("Сохранить проект")
        save.clicked.connect(self.save_requested.emit)
        row.addWidget(save)
        layout.addLayout(row)

    def reload(self, expert_id):
        self.expert_id = expert_id
        self.order.clear()
        alternatives = {a.id: a.name for a in self.state.project.alternatives}
        saved = self.state.dataset.rankings.get(expert_id, [])
        order = dict.fromkeys([key for key in saved if key in alternatives] + list(alternatives))
        for key in order:
            item = QListWidgetItem(alternatives[key])
            item.setData(Qt.UserRole, key)
            self.order.addItem(item)
        self.confirm.setEnabled(bool(expert_id) and len(order) >= 2)
        self.order.setEnabled(bool(expert_id))
        self.status.setText(
            "Порядок принят" if expert_id and list(order) == saved and len(order) >= 2
            else "Порядок не принят" if expert_id else "Добавьте эксперта в проект."
        )

    def _mark_pending(self, *_args):
        self.status.setText("Порядок не принят")

    def _move(self, offset):
        index = self.order.currentRow()
        target = index + offset
        if self.expert_id and index >= 0 and 0 <= target < self.order.count():
            self.order.insertItem(target, self.order.takeItem(index))
            self.order.setCurrentRow(target)
            self._mark_pending()

    def _accept(self):
        order = [self.order.item(i).data(Qt.UserRole) for i in range(self.order.count())]
        self.state.set_ranking(self.expert_id, order)
        self.status.setText("Порядок принят")


class RankingResults(QWidget):
    def __init__(self, state):
        super().__init__()
        self.state = state
        layout = QVBoxLayout(self)
        self.status = QLabel()
        layout.addWidget(self.status)
        self.table = QTableWidget()
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.verticalHeader().hide()
        layout.addWidget(self.table)

    def reload(self):
        project = self.state.project
        summary = summarize(project, self.state.dataset.rankings)
        self.status.setText(f"Принято ранжирований: {len(summary.points)} из {len(project.experts)}")
        if summary.concordance is not None:
            self.status.setText(
                self.status.text() + f" · Конкордация W = {summary.concordance:.3f}".replace(".", ",")
            )
        headers = [
            "Место", "Альтернатива", *(e.name for e in project.experts),
            "Сумма рангов", "Результирующий ранг",
        ]
        alternatives = sorted(project.alternatives, key=lambda a: -summary.totals[a.id])
        self.table.setColumnCount(len(headers))
        self.table.setHorizontalHeaderLabels(headers)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(len(headers) - 2, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(len(headers) - 1, QHeaderView.ResizeToContents)
        self.table.setRowCount(len(alternatives))
        previous = None
        place = 0
        for row, alternative in enumerate(alternatives):
            total = summary.totals[alternative.id]
            if total != previous:
                place, previous = row + 1, total
            points = [summary.points.get(e.id, {}).get(alternative.id, "—") for e in project.experts]
            normalized = summary.normalized_ranks.get(alternative.id)
            values = [place if summary.points else "—", alternative.name, *points,
                      total if summary.points else "—",
                      f"{normalized:.4f}".replace(".", ",") if normalized is not None else "—"]
            for col, value in enumerate(values):
                self.table.setItem(row, col, QTableWidgetItem(str(value)))
