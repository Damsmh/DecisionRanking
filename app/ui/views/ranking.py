"""Редакторы экспертных оценок и таблица итогов."""
from itertools import groupby

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QAbstractItemView, QHeaderView, QHBoxLayout, QLabel, QListWidget, QListWidgetItem,
    QSpinBox, QTableWidget, QTableWidgetItem, QWidget,
)

from ...core.ranking import is_complete_grouping, is_complete_order, points_for_groups
from ..widgets import Card, button, vbox

STRICT_RANKING_TITLE = "Без связанных рангов"
TIED_RANKING_TITLE = "Со связанными рангами"


class OrderInput(QWidget):
    changed = Signal()

    def __init__(self):
        super().__init__()
        layout = vbox(self, spacing=10)
        self.order = QListWidget()
        self.order.setAccessibleName("Альтернативы в порядке предпочтения")
        self.order.setDragDropMode(QAbstractItemView.InternalMove)
        self.order.model().rowsMoved.connect(self._order_changed)
        layout.addWidget(self.order, 1)

        controls = QHBoxLayout()
        self.up = button("Выше", "arrow_upward")
        self.down = button("Ниже", "arrow_downward")
        self.up.clicked.connect(lambda: self._move(-1))
        self.down.clicked.connect(lambda: self._move(1))
        self.order.currentRowChanged.connect(self._update_moves)
        controls.addWidget(self.up)
        controls.addWidget(self.down)
        controls.addStretch(1)
        layout.addLayout(controls)

    def reload(self, alternatives, saved):
        self.order.clear()
        existing = [key for key in saved if isinstance(key, str) and key in alternatives]
        for key in dict.fromkeys(existing + list(alternatives)):
            item = QListWidgetItem()
            item.setData(Qt.UserRole, key)
            item.setData(Qt.UserRole + 1, alternatives[key])
            self.order.addItem(item)
        self.order.setCurrentRow(0 if self.order.count() else -1)
        self._update_moves()
        self._show_ranks()

    def value(self):
        return [self.order.item(row).data(Qt.UserRole) for row in range(self.order.count())]

    def _show_ranks(self):
        count = self.order.count()
        for row in range(count):
            item = self.order.item(row)
            item.setText(f"{count - row}    {item.data(Qt.UserRole + 1)}")

    def _update_moves(self, *_):
        row = self.order.currentRow()
        self.up.setEnabled(row > 0)
        self.down.setEnabled(0 <= row < self.order.count() - 1)

    def _move(self, offset):
        row = self.order.currentRow()
        target = row + offset
        if row >= 0 and 0 <= target < self.order.count():
            self.order.insertItem(target, self.order.takeItem(row))
            self.order.setCurrentRow(target)
            self._order_changed()

    def _order_changed(self, *_):
        self._show_ranks()
        self._update_moves()
        self.changed.emit()


class GroupInput(QWidget):
    changed = Signal()

    def __init__(self):
        super().__init__()
        layout = vbox(self)
        self.table = _table(("Альтернатива", "Группа предпочтения", "Ранг"), stretch_column=0)
        self.table.setAccessibleName("Группы предпочтения и предварительные ранги")
        layout.addWidget(self.table)
        self.spins: dict[str, QSpinBox] = {}

    def reload(self, alternatives, saved):
        # Номер группы в редакторе задаёт порядок. Баллы зависят от числа занятых позиций.
        saved_order = {}
        next_group = 0
        for group in saved:
            if not isinstance(group, list):
                continue
            members = [key for key in group if isinstance(key, str) and key in alternatives]
            if members:
                next_group += 1
                saved_order.update(dict.fromkeys(members, next_group))
        # В новом составе проекта отсутствующие альтернативы ставятся после известных.
        self.spins.clear()
        self.table.setRowCount(0)
        self.table.setRowCount(len(alternatives))
        for row, (key, name) in enumerate(alternatives.items()):
            self.table.setItem(row, 0, _item(name))
            if key not in saved_order:
                next_group += 1
                saved_order[key] = next_group
            spin = QSpinBox()
            spin.setAlignment(Qt.AlignCenter)
            spin.setRange(1, len(alternatives))
            spin.setValue(saved_order[key])
            spin.setAccessibleName(f"Группа для «{name}»")
            spin.valueChanged.connect(self._groups_changed)
            self.table.setCellWidget(row, 1, spin)
            self.spins[key] = spin
        self._preview()

    def value(self):
        ranked = sorted(self.spins, key=lambda key: self.spins[key].value())
        return [list(keys) for _, keys in groupby(ranked, key=lambda key: self.spins[key].value())]

    def _preview(self):
        points = points_for_groups(self.value())
        for row, key in enumerate(self.spins):
            self.table.setItem(row, 2, _item(_number(points[key]), center=True))

    def _groups_changed(self, *_):
        self._preview()
        self.changed.emit()


class RankingEditor(QWidget):
    save_requested = Signal()
    results_requested = Signal(bool)
    accepted = Signal()

    def __init__(self, state, tied: bool = False):
        super().__init__()
        self.state = state
        self.tied = tied
        self.expert_id = None
        layout = vbox(self, (24, 16, 24, 24), 14)

        if tied:
            description = (
                "Присвойте одинаковый номер группы равноценным альтернативам. "
                "Группа 1 — лучшая. Ранги пересчитываются автоматически."
            )
            self.input = GroupInput()
        else:
            description = (
                "Расположите альтернативы от лучшей к худшей. "
                "Перетащите строку или используйте кнопки «Выше» и «Ниже»."
            )
            self.input = OrderInput()
        card = Card("Порядок предпочтений")
        hint = QLabel(description)
        hint.setObjectName("Muted")
        hint.setWordWrap(True)
        card.add(hint)
        card.add(self.input, 1)
        self.input.changed.connect(self._mark_pending)
        layout.addWidget(card, 1)

        self.status = QLabel()
        self.status.setObjectName("Hint")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)

        actions = QHBoxLayout()
        actions.addStretch(1)
        self.save = button("Сохранить проект", "save")
        self.save.clicked.connect(self.save_requested.emit)
        actions.addWidget(self.save)
        self.results = button("Смотреть итоги", "bar_chart")
        self.results.clicked.connect(lambda: self.results_requested.emit(self.tied))
        actions.addWidget(self.results)
        self.confirm = button("Принять ранжирование", role="primary")
        self.confirm.clicked.connect(self._accept)
        actions.addWidget(self.confirm)
        layout.addLayout(actions)

    def reload(self, expert_id):
        self.expert_id = expert_id
        alternatives = {a.id: a.name for a in self.state.project.alternatives}
        dataset = self.state.dataset
        if self.tied:
            saved = dataset.tied_rankings.get(expert_id, [])
            accepted = is_complete_grouping(saved, set(alternatives))
        else:
            saved = dataset.rankings.get(expert_id, [])
            accepted = is_complete_order(saved, set(alternatives))
        self.input.reload(alternatives, saved if isinstance(saved, list) else [])
        ready = expert_id is not None and len(alternatives) >= 2
        self.input.setEnabled(ready)
        self.confirm.setEnabled(ready)
        if not ready:
            self._set_status("Добавьте в проект минимум две альтернативы и одного эксперта.")
        elif accepted:
            self._show_accepted()
        else:
            self._mark_pending()

    def _set_status(self, text, accepted=False):
        self.status.setText(text)
        self.results.setEnabled(accepted)
        self.save.setEnabled(accepted)

    def _mark_pending(self):
        self._set_status("Примите ранжирование, чтобы оно появилось в итогах.")

    def _show_accepted(self):
        self._set_status("Ранжирование принято. Итоги обновлены.", accepted=True)

    def _accept(self):
        try:
            if self.tied:
                self.state.set_tied_ranking(self.expert_id, self.input.value())
            else:
                self.state.set_ranking(self.expert_id, self.input.value())
        except ValueError as error:
            self._set_status(str(error))
            return
        self._show_accepted()
        self.accepted.emit()


class RankingResults(QWidget):
    def __init__(self, state, tied: bool = False):
        super().__init__()
        self.state = state
        self.tied = tied
        layout = vbox(self, (24, 16, 24, 24), 14)

        self.leader = QLabel()
        self.leader.setTextFormat(Qt.PlainText)
        self.leader.setObjectName("ResultLeader")
        self.leader.setWordWrap(True)
        self.status = QLabel()
        self.status.setObjectName("Muted")
        self.status.setWordWrap(True)
        overview = Card()
        overview.add(self.leader)
        overview.add(self.status)
        layout.addWidget(overview)

        self.table = _table((), stretch_column=1)
        self.table.setAccessibleName("Итоговые места и ранги экспертов")
        table_card = Card("Сводная таблица", margins=(0, 0, 0, 0))
        table_card.add(self.table, 1)
        layout.addWidget(table_card, 1)

    def reload(self):
        project = self.state.project
        summary = self.state.ranking_summary(self.tied)
        experts = len(summary.points)
        self._show_overview(project, summary, experts)
        headers = ["Место", "Альтернатива", *(e.name for e in project.experts), "Сумма", "Норм. ранг"]
        self.table.setColumnCount(len(headers))
        self.table.setHorizontalHeaderLabels(headers)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        alternatives = sorted(project.alternatives, key=lambda a: -summary.totals[a.id])
        self.table.setRowCount(len(alternatives))
        previous = None
        place = 0
        for row, alternative in enumerate(alternatives):
            key = alternative.id
            total = summary.totals[key]
            # При одинаковых суммах участники делят место: 1, 2, 2, 4.
            if total != previous:
                place, previous = row + 1, total
            points = [_number(summary.points.get(e.id, {}).get(key)) for e in project.experts]
            normalized = summary.normalized_ranks.get(key)
            values = [
                str(place) if experts else "—", alternative.name, *points,
                _number(total) if experts else "—",
                f"{normalized:.4f}".replace(".", ",") if normalized is not None else "—",
            ]
            for column, value in enumerate(values):
                self.table.setItem(row, column, _item(value, center=column != 1))

    def _show_overview(self, project, summary, experts):
        if not experts:
            self.leader.setText("Ожидаются оценки")
            self.status.setText("Примите ранжирование хотя бы одного эксперта, чтобы увидеть итог.")
            return

        best = max(summary.totals.values())
        leaders = [a.name for a in project.alternatives if summary.totals[a.id] == best]
        label = "Первое место" if len(leaders) == 1 else "Разделили первое место"
        self.leader.setText(f"{label} · {', '.join(leaders)}")
        text = f"Принято оценок: {experts} из {len(project.experts)}"
        if summary.concordance is not None:
            w = f"{summary.concordance:.3f}".replace(".", ",")
            text += f"   ·   Конкордация W = {w}"
        elif experts < 2:
            text += "   ·   Для W нужны оценки двух экспертов"
        else:
            text += "   ·   W не определён при полностью совпадающих рангах внутри каждой оценки"
        self.status.setText(text)


def _table(headers, stretch_column):
    table = QTableWidget(0, len(headers))
    table.setHorizontalHeaderLabels(headers)
    table.setEditTriggers(QAbstractItemView.NoEditTriggers)
    table.setSelectionBehavior(QAbstractItemView.SelectRows)
    table.setAlternatingRowColors(True)
    table.verticalHeader().hide()
    table.verticalHeader().setDefaultSectionSize(46)
    header = table.horizontalHeader()
    header.setSectionResizeMode(QHeaderView.ResizeToContents)
    header.setMinimumSectionSize(70)
    if headers:
        header.setSectionResizeMode(stretch_column, QHeaderView.Stretch)
    return table


def _item(value, center=False):
    item = QTableWidgetItem(value)
    item.setToolTip(value)
    if center:
        item.setTextAlignment(Qt.AlignCenter)
    return item


def _number(value):
    return "—" if value is None else f"{value:g}".replace(".", ",")
