"""Редакторы экспертных оценок и таблица итогов."""
from PySide6.QtCore import QLocale, Qt, Signal
from PySide6.QtWidgets import (
    QAbstractItemView, QDoubleSpinBox, QHeaderView, QHBoxLayout, QLabel,
    QTableWidget, QTableWidgetItem, QWidget,
)

from ..widgets import Card, button, vbox

STRICT_RANKING_TITLE = "Без связанных рангов"
TIED_RANKING_TITLE = "Со связанными рангами"


class StrictRankingEditor(QWidget):
    save_requested = Signal()
    results_requested = Signal()
    accepted = Signal()

    def __init__(self, state):
        super().__init__()
        self.state = state
        self.expert_id = None
        layout = vbox(self, (24, 16, 24, 24), 14)

        self.input = RankInput()
        card = Card("Ранги альтернатив (без связей)")
        hint = QLabel(
            "Введите целый числовой ранг каждой альтернативы. Больший ранг означает большее предпочтение. "
            "Запрещено ставить одинаковые оценки!"
        )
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
        self.results.clicked.connect(self.results_requested.emit)
        actions.addWidget(self.results)
        self.confirm = button("Принять ранжирование", role="primary")
        self.confirm.clicked.connect(self._accept)
        actions.addWidget(self.confirm)
        layout.addLayout(actions)

    def reload(self, expert_id):
        self.expert_id = expert_id
        alternatives = {a.id: a.name for a in self.state.project.alternatives}
        saved = self.state.saved_strict_ranks(expert_id)
        self.input.reload(alternatives, saved)
        ready = expert_id is not None and len(alternatives) >= 2
        self.input.setEnabled(ready)
        self.confirm.setEnabled(ready)
        if not ready:
            self._set_status("Добавьте в проект минимум две альтернативы и одного эксперта.")
        elif self.state.saved_strict_ranks(expert_id):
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
        values = self.input.value()
        non_zero = [v for v in values.values() if v > 0]

        if len(non_zero) != len(values):
            self._set_status("Ошибка: Заполните все поля!")
            return
        if any(v % 1 != 0 for v in non_zero):
            self._set_status("Ошибка: В этом режиме можно ставить только целые числа!")
            return
        if len(set(non_zero)) != len(non_zero):
            self._set_status("Ошибка: В этом режиме нельзя ставить одинаковые оценки!")
            return

        try:
            self.state.set_strict_ranking(self.expert_id, values)
        except ValueError as error:
            self._set_status(str(error))
            return

        self._show_accepted()
        self.accepted.emit()

class StrictRankingResults(QWidget):
    def __init__(self, state):
        super().__init__()
        self.state = state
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
        self.details = QLabel()
        self.details.setTextFormat(Qt.PlainText)
        self.details.setObjectName("Muted")
        self.details.setWordWrap(True)
        overview.add(self.details)
        layout.addWidget(overview)

        self.table = _table((), stretch_column=1)
        self.table.setAccessibleName("Итоговые места и ранги экспертов (без связей)")
        table_card = Card("Сводная таблица", margins=(0, 0, 0, 0))
        table_card.add(self.table, 1)
        layout.addWidget(table_card, 1)

    def reload(self):
        project = self.state.project
        ballots = self.state.strict_ballots()
        summary = self.state.strict_ranking_summary(ballots)
        self._show_overview(project, summary)

        headers = [
            "Ранг", "Альтернатива", *(e.name for e in project.experts),
            "Сумма рангов", "Результ. ранг", "rᵢ − r̄", "(rᵢ − r̄)²",
        ]
        self.table.setColumnCount(len(headers))
        self.table.setHorizontalHeaderLabels(headers)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)

        # ВАЖНО: Устанавливаем количество строк всегда, даже если summary = None
        self.table.setRowCount(len(project.alternatives))

        for row, alternative in enumerate(project.alternatives):
            points = [_number(ballots.get(e.id, {}).get(alternative.id)) for e in project.experts]

            place = "—"
            statistics = ["—"] * 4

            if summary:
                place = str(summary.places[row])
                statistics = [
                    _number(summary.r_i[row]),
                    _fixed(summary.rr_i[row], 2),
                    _number(summary.r_i[row] - summary.r_mean),
                    _number((summary.r_i[row] - summary.r_mean) ** 2),
                ]

            values = [place, alternative.name, *points, *statistics]
            self._fill_row(row, values)

    def _fill_row(self, row, values):
        for column, value in enumerate(values):
            self.table.setItem(row, column, _item(value, center=column != 1))

    def _show_overview(self, project, summary):
        self.details.setVisible(summary is not None)
        if summary is None:
            self.leader.setText("Ожидаются оценки")
            self.status.setText("Примите ранжирование хотя бы одного эксперта, чтобы увидеть итог.")
            return

        leaders = [a.name for a, place in zip(project.alternatives, summary.places) if place == 1]
        label = "Первое место" if len(leaders) == 1 else "Разделили первое место"
        self.leader.setText(f"{label} · {', '.join(leaders)}")

        text = f"Принято оценок: {summary.d} из {len(project.experts)}"
        if summary.W is not None:
            text += f"   ·   W = {_fixed(summary.W, 6)}"
            text += f"   ·   χ² = {_fixed(summary.chi_square, 5)}"
        elif summary.d < 2:
            text += "   ·   Для W нужны оценки двух экспертов"
        else:
            text += "   ·   W и χ² не определены при нулевом знаменателе"
        self.status.setText(text)

        self.details.setText(
            f"m = {summary.m}   ·   d = {summary.d}   ·   Σrᵢ = {_number(sum(summary.r_i))}"
            f"   ·   r̄ = {_number(summary.r_mean)}   ·   S = {_number(summary.S)}"
        )

class RankInput(QWidget):
    changed = Signal()

    def __init__(self):
        super().__init__()
        layout = vbox(self)
        self.table = _table(("Альтернатива", "Ранг"), stretch_column=0)
        self.table.setAccessibleName("Числовые ранги альтернатив")
        layout.addWidget(self.table)
        self.inputs: dict[str, QDoubleSpinBox] = {}

    def reload(self, alternatives, saved):
        self.inputs.clear()
        self.table.setRowCount(0)
        self.table.setRowCount(len(alternatives))
        for row, (key, name) in enumerate(alternatives.items()):
            self.table.setItem(row, 0, _item(name))
            rank_input = QDoubleSpinBox()
            rank_input.setLocale(QLocale(QLocale.Russian, QLocale.Russia))
            rank_input.setDecimals(1)
            rank_input.setSingleStep(0.5)
            # Ноль используется только в редакторе и обозначает пустое поле.
            rank_input.setRange(0, len(alternatives))
            rank_input.setSpecialValueText("—")
            rank_input.setAlignment(Qt.AlignCenter)
            rank_input.setAccessibleName(f"Ранг для «{name}»")
            rank = saved.get(key, 0)
            if type(rank) in (int, float) and 1 <= rank <= len(alternatives):
                rank_input.setValue(rank)
            rank_input.valueChanged.connect(lambda _: self.changed.emit())
            self.table.setCellWidget(row, 1, rank_input)
            self.inputs[key] = rank_input

    def value(self):
        return {key: rank_input.value() for key, rank_input in self.inputs.items()}


class RankingEditor(QWidget):
    save_requested = Signal()
    results_requested = Signal()
    accepted = Signal()

    def __init__(self, state):
        super().__init__()
        self.state = state
        self.expert_id = None
        layout = vbox(self, (24, 16, 24, 24), 14)

        self.input = RankInput()
        card = Card("Ранги альтернатив")
        hint = QLabel(
            "Введите числовой ранг каждой альтернативы. Больший ранг означает большее "
            "предпочтение. Для равноценных альтернатив укажите одинаковые ранги."
        )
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
        self.results.clicked.connect(self.results_requested.emit)
        actions.addWidget(self.results)
        self.confirm = button("Принять ранжирование", role="primary")
        self.confirm.clicked.connect(self._accept)
        actions.addWidget(self.confirm)
        layout.addLayout(actions)

    def reload(self, expert_id):
        self.expert_id = expert_id
        alternatives = {a.id: a.name for a in self.state.project.alternatives}
        ballots = self.state.tied_ballots()
        saved = self.state.saved_tied_ranks(expert_id)
        self.input.reload(alternatives, saved)
        ready = expert_id is not None and len(alternatives) >= 2
        self.input.setEnabled(ready)
        self.confirm.setEnabled(ready)
        if not ready:
            self._set_status("Добавьте в проект минимум две альтернативы и одного эксперта.")
        elif expert_id in ballots:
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
            self.state.set_tied_ranking(self.expert_id, self.input.value())
        except ValueError as error:
            self._set_status(str(error))
            return
        self._show_accepted()
        self.accepted.emit()


class RankingResults(QWidget):
    def __init__(self, state):
        super().__init__()
        self.state = state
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
        self.details = QLabel()
        self.details.setTextFormat(Qt.PlainText)
        self.details.setObjectName("Muted")
        self.details.setWordWrap(True)
        overview.add(self.details)
        layout.addWidget(overview)

        self.table = _table((), stretch_column=1)
        self.table.setAccessibleName("Итоговые места и ранги экспертов")
        table_card = Card("Сводная таблица", margins=(0, 0, 0, 0))
        table_card.add(self.table, 1)
        layout.addWidget(table_card, 1)

    def reload(self):
        project = self.state.project
        ballots = self.state.tied_ballots()
        summary = self.state.ranking_summary(ballots)
        self._show_overview(project, summary)
        headers = [
            "Ранг", "Альтернатива", *(e.name for e in project.experts),
            "Сумма рангов", "Результ. ранг", "rᵢ − r̄", "(rᵢ − r̄)²",
        ]
        self.table.setColumnCount(len(headers))
        self.table.setHorizontalHeaderLabels(headers)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        correction_rows = []
        if summary:
            correction_rows = [
                ("Hₛ — число групп", [str(count) for count in summary.H_s]),
                ("hₖ — размеры групп", [", ".join(map(str, sizes)) or "—" for sizes in summary.h_k]),
                ("Tₛ — показатель связанных рангов", [str(T_s) for T_s in summary.T_s]),
            ]
        self.table.setRowCount(len(project.alternatives) + len(correction_rows))
        # Строки идут в порядке проекта, как в исходной таблице задания.
        for row, alternative in enumerate(project.alternatives):
            points = [_number(ballots.get(e.id, {}).get(alternative.id)) for e in project.experts]
            place = "—"
            statistics = ["—"] * 4
            if summary:
                place = str(summary.places[row])
                statistics = [
                    _number(summary.r_i[row]), _fixed(summary.rr_i_rounded[row], 2),
                    _number(summary.deviations[row]), _number(summary.squared_deviations[row]),
                ]
            values = [place, alternative.name, *points, *statistics]
            self._fill_row(row, values)

        for row, (label, values) in enumerate(correction_rows, start=len(project.alternatives)):
            by_expert = dict(zip(ballots, values))
            cells = ["", label, *(by_expert.get(e.id, "—") for e in project.experts)]
            self._fill_row(row, cells + [""] * 4)

    def _fill_row(self, row, values):
        for column, value in enumerate(values):
            self.table.setItem(row, column, _item(value, center=column != 1))

    def _show_overview(self, project, summary):
        self.details.setVisible(summary is not None)
        if summary is None:
            self.leader.setText("Ожидаются оценки")
            self.status.setText("Примите ранжирование хотя бы одного эксперта, чтобы увидеть итог.")
            return

        leaders = [a.name for a, place in zip(project.alternatives, summary.places) if place == 1]
        label = "Первое место" if len(leaders) == 1 else "Разделили первое место"
        self.leader.setText(f"{label} · {', '.join(leaders)}")
        text = f"Принято оценок: {summary.d} из {len(project.experts)}"
        if summary.W is not None:
            text += f"   ·   W = {_fixed(summary.W, 6)}"
            text += f"   ·   χ² = {_fixed(summary.chi_square, 5)}"
        elif summary.d < 2:
            text += "   ·   Для W нужны оценки двух экспертов"
        else:
            text += "   ·   W и χ² не определены при нулевом знаменателе"
        self.status.setText(text)
        self.details.setText(
            f"m = {summary.m}   ·   d = {summary.d}   ·   Σrᵢ = {_number(summary.r_total)}"
            f"   ·   r̄ = {_number(summary.r_mean)}   ·   S = {_number(summary.S)}"
            f"   ·   ΣTₛ = {summary.T_total}"
        )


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
    return "—" if value is None else f"{value:.3g}".replace(".", ",")


def _fixed(value, digits):
    return f"{value:.{digits}f}".replace(".", ",")
