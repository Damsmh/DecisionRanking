"""Экран администратора (вариант D · Split).

Слева — список проектов, справа — выбранный проект и вкладки:
обзор, критерии, объекты ранжирования, эксперты, результаты.
"""
from __future__ import annotations

from typing import Dict

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPushButton,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ...core.models import Direction, Role
from ...services.state import AppState
from ..labels import ROLE_LABELS
from ..results import CheckList, RankingView, WeightsView
from ..widgets import (
    Card,
    FormDialog,
    ProgressBar,
    ProjectRow,
    StatCard,
    Tag,
    clear_layout,
    scroll_area,
    small,
    vbox,
)
from .base import SplitPage


class AdminPage(SplitPage):
    def __init__(self, state: AppState, parent=None):
        super().__init__(state, rail_width=280, parent=parent)
        self._filter = ""
        self._build_rail()
        self._build_main()
        self.finish_rail(Role.ADMIN)
        self.reload()

    # ------------------------------------------------------------- каркас

    def _build_rail(self) -> None:
        self.add_brand()

        search = QLineEdit()
        search.setObjectName("RailSearch")
        search.setPlaceholderText("Поиск проекта…")
        search.textChanged.connect(self._on_search)
        self.rail_v.addWidget(search)
        self.rail_v.addSpacing(12)

        self.projects_caption = self.rail_caption("МОИ ПРОЕКТЫ · 0")
        self.projects_box = QVBoxLayout()
        self.projects_box.setContentsMargins(0, 0, 0, 0)
        self.projects_box.setSpacing(2)
        self.rail_v.addLayout(self.projects_box)
        self.rail_v.addSpacing(6)

        new_button = QPushButton("+  Новый проект")
        small(new_button)
        new_button.setCursor(Qt.PointingHandCursor)
        new_button.clicked.connect(self._new_project)
        self.rail_v.addWidget(new_button)

    def _build_main(self) -> None:
        bar, layout = self.make_topbar()

        titles = QVBoxLayout()
        titles.setSpacing(2)
        title_row = QHBoxLayout()
        title_row.setSpacing(8)
        self.title = QLabel()
        self.title.setObjectName("PageTitle")
        self.status_tag = Tag("черновик", "warn")
        title_row.addWidget(self.title)
        title_row.addWidget(self.status_tag)
        title_row.addStretch(1)
        titles.addLayout(title_row)

        layout.addLayout(titles, 1)

        save = QPushButton("Сохранить")
        small(save)
        save.clicked.connect(self.save_requested.emit)
        layout.addWidget(save)

        calculate = QPushButton("Рассчитать")
        small(calculate, "primary")
        calculate.setCursor(Qt.PointingHandCursor)
        calculate.clicked.connect(self.results_requested.emit)
        layout.addWidget(calculate)

        self.main_v.addWidget(bar)

        self.tabs = QTabWidget()
        self.tabs.addTab(self._tab_overview(), "Обзор")
        self.tabs.addTab(self._tab_criteria(), "Критерии")
        self.tabs.addTab(self._tab_alternatives(), "Объекты")
        self.tabs.addTab(self._tab_experts(), "Эксперты")
        self.tabs.addTab(self._tab_results(), "Результаты")
        self.main_v.addWidget(self.tabs, 1)

    # ------------------------------------------------------------- вкладки

    def _tab_overview(self) -> QWidget:
        page = QWidget()
        layout = vbox(page, (18, 16, 18, 18), 12)

        kpi = QHBoxLayout()
        kpi.setSpacing(10)
        self.kpi_alternatives = StatCard("Объектов")
        self.kpi_criteria = StatCard("Критериев")
        self.kpi_experts = StatCard("Экспертов")
        self.kpi_progress = StatCard("Готовность матриц")
        for card in (self.kpi_alternatives, self.kpi_criteria,
                     self.kpi_experts, self.kpi_progress):
            kpi.addWidget(card, 1)
        layout.addLayout(kpi)

        columns = QHBoxLayout()
        columns.setSpacing(12)

        left = QVBoxLayout()
        left.setSpacing(12)
        experts_card = Card("Готовность экспертов")
        self.experts_box = QVBoxLayout()
        self.experts_box.setSpacing(10)
        experts_card.v.addLayout(self.experts_box)
        left.addWidget(experts_card)

        rating_card = Card("Текущий рейтинг", "предварительный расчёт")
        self.ranking_view = RankingView()
        rating_card.add(self.ranking_view, 1)
        left.addWidget(rating_card, 1)
        columns.addLayout(left, 3)

        right = QVBoxLayout()
        right.setSpacing(12)
        checks_card = Card("Что мешает расчёту")
        self.checks = CheckList()
        checks_card.add(self.checks)
        right.addWidget(checks_card)

        structure_card = Card("Структура проекта")
        self.structure_box = QVBoxLayout()
        self.structure_box.setSpacing(4)
        structure_card.v.addLayout(self.structure_box)
        right.addWidget(structure_card)
        right.addStretch(1)
        columns.addLayout(right, 2)
        layout.addLayout(columns, 1)

        return scroll_area(page)

    def _tab_criteria(self) -> QWidget:
        page = QWidget()
        layout = vbox(page, (18, 16, 18, 18), 10)

        toolbar = QHBoxLayout()
        toolbar.addStretch(1)
        add = QPushButton("Добавить критерий")
        small(add, "primary")
        add.clicked.connect(self._add_criterion)
        remove = QPushButton("Удалить")
        small(remove)
        remove.clicked.connect(self._remove_criterion)
        toolbar.addWidget(add)
        toolbar.addWidget(remove)
        layout.addLayout(toolbar)

        self.criteria_table = _table(["Код", "Название", "Направление", "Вес"], [62, 0, 170, 90])
        layout.addWidget(_table_card(self.criteria_table), 1)
        return scroll_area(page)

    def _tab_alternatives(self) -> QWidget:
        page = QWidget()
        layout = vbox(page, (18, 16, 18, 18), 10)

        toolbar = QHBoxLayout()
        toolbar.addStretch(1)
        add = QPushButton("Добавить объект")
        small(add, "primary")
        add.clicked.connect(self._add_alternative)
        remove = QPushButton("Удалить")
        small(remove)
        remove.clicked.connect(self._remove_alternative)
        toolbar.addWidget(add)
        toolbar.addWidget(remove)
        layout.addLayout(toolbar)

        self.alternatives_table = _table(["Код", "Название", "Итог", "Ранг"], [62, 0, 100, 70])
        layout.addWidget(_table_card(self.alternatives_table), 1)
        return scroll_area(page)

    def _tab_experts(self) -> QWidget:
        page = QWidget()
        layout = vbox(page, (18, 16, 18, 18), 10)

        toolbar = QHBoxLayout()
        self.experts_hint = QLabel()
        self.experts_hint.setObjectName("Muted")
        toolbar.addWidget(self.experts_hint, 1)
        add = QPushButton("Добавить эксперта")
        small(add, "primary")
        add.clicked.connect(self._add_expert)
        remove = QPushButton("Удалить")
        small(remove)
        remove.clicked.connect(self._remove_expert)
        toolbar.addWidget(add)
        toolbar.addWidget(remove)
        layout.addLayout(toolbar)

        self.experts_table = _table(
            ["Код", "Имя", "E-mail", "Готовность"], [62, 0, 230, 190]
        )
        layout.addWidget(_table_card(self.experts_table), 1)
        return scroll_area(page)

    def _tab_results(self) -> QWidget:
        page = QWidget()
        layout = vbox(page, (18, 16, 18, 18), 12)

        columns = QHBoxLayout()
        columns.setSpacing(12)
        ranking_card = Card("Итоговый рейтинг")
        self.admin_ranking = RankingView()
        ranking_card.add(self.admin_ranking, 1)
        columns.addWidget(ranking_card, 3)

        weights_card = Card("Веса критериев")
        self.admin_weights = WeightsView()
        weights_card.add(self.admin_weights, 1)
        columns.addWidget(weights_card, 2)
        layout.addLayout(columns, 1)

        note = QLabel(
            "Расчёт выполняет математический модуль. Экран только показывает "
            "DTO CalculationResult — поэтому смена метода не требует правок UI."
        )
        note.setObjectName("Muted")
        note.setWordWrap(True)
        layout.addWidget(note)
        return scroll_area(page)

    # -------------------------------------------------------------- данные

    def reload(self) -> None:
        self.dirty = False
        project = self.state.project
        self.title.setText(project.name)
        self.tabs.setTabText(2, project.subject_plural.capitalize())

        done, total = self.state.overall_progress()
        if total == 0:
            self.status_tag.setText("черновик")
            self.status_tag.set_kind("warn")
        elif done == total:
            self.status_tag.setText("готово")
            self.status_tag.set_kind("ok")
        else:
            self.status_tag.setText("сбор оценок")
            self.status_tag.set_kind("warn")

        result = _safe_result(self.state)

        self._fill_projects()
        self._fill_overview(project, result)
        self._fill_criteria(result)
        self._fill_alternatives(result)
        self._fill_experts()
        self.ranking_view.set_data(project, result)
        self.admin_ranking.set_data(project, result)
        self.admin_weights.set_data(project, result)

    def _on_search(self, text: str) -> None:
        self._filter = text.strip().lower()
        self._fill_projects()

    def _fill_projects(self) -> None:
        clear_layout(self.projects_box)
        self.projects_caption.setText(f"МОИ ПРОЕКТЫ · {len(self.state.datasets)}")

        for index, dataset in enumerate(self.state.datasets):
            project = dataset.project
            if self._filter and self._filter not in project.name.lower():
                continue
            done, total = _progress_of(self.state, index)
            if total == 0:
                status = "Черновик"
            elif done == total:
                status = "Готово"
            else:
                status = "Сбор оценок"
            row = ProjectRow(
                project.name,
                f"{status} · {project.subject_plural}",
                f"{done}/{total}",
                active=index == self.state.index,
            )
            row.clicked.connect(lambda _=False, i=index: self.project_requested.emit(i))
            self.projects_box.addWidget(row)

    def _fill_overview(self, project, result) -> None:
        done, total = self.state.overall_progress()
        self.kpi_alternatives.update(str(len(project.alternatives)), project.subject_plural)
        self.kpi_criteria.update(str(len(project.criteria)), "заданы вручную")
        self.kpi_experts.update(str(len(project.experts)), "участников")
        percent = int(round(100 * done / total)) if total else 0
        self.kpi_progress.update(f"{percent}%", f"{done} из {total} матриц")

        clear_layout(self.experts_box)
        progress = self.state.progress()
        if not project.experts:
            self.experts_box.addWidget(_muted("Эксперты ещё не добавлены"))
        for expert in project.experts:
            done_e, total_e = progress.get(expert.id, (0, 0))
            self.experts_box.addWidget(_expert_row(expert, done_e, total_e))

        checks: list[tuple[str, str]] = []
        checks.append((
            f"Критериев: {len(project.criteria)}" + ("" if len(project.criteria) >= 2 else " — нужно ≥ 2"),
            "ok" if len(project.criteria) >= 2 else "warn",
        ))
        checks.append((
            f"Объектов: {len(project.alternatives)}" + ("" if len(project.alternatives) >= 2 else " — нужно ≥ 2"),
            "ok" if len(project.alternatives) >= 2 else "warn",
        ))
        checks.append((
            f"Экспертов: {len(project.experts)}",
            "ok" if project.experts else "bad",
        ))
        missing = total - done
        checks.append((
            "Все матрицы заполнены" if missing == 0 else f"Незаполненных матриц: {missing}",
            "ok" if missing == 0 else "warn",
        ))
        if result is not None and result.warnings:
            checks.append((result.warnings[0], "warn"))
        self.checks.set_items(checks)

        clear_layout(self.structure_box)
        self.structure_box.addWidget(_caption("КРИТЕРИИ"))
        if project.criteria:
            for criterion in project.criteria[:4]:
                self.structure_box.addWidget(_line(f"{criterion.id} · {criterion.name}"))
            rest = len(project.criteria) - 4
            if rest > 0:
                self.structure_box.addWidget(_muted(f"ещё {rest}"))
        else:
            self.structure_box.addWidget(_muted("пока не заданы"))
        self.structure_box.addWidget(_caption("ОБЪЕКТЫ"))
        if project.alternatives:
            for alternative in project.alternatives[:4]:
                self.structure_box.addWidget(
                    _line(f"{alternative.id} · {alternative.name}")
                )
            rest = len(project.alternatives) - 4
            if rest > 0:
                self.structure_box.addWidget(_muted(f"ещё {rest}"))
        else:
            self.structure_box.addWidget(_muted("пока не заданы"))
        self.structure_box.addStretch(1)

    def _fill_criteria(self, result) -> None:
        weights: Dict[str, float] = result.weights if result else {}
        criteria = self.state.project.criteria
        self.criteria_table.setRowCount(len(criteria))
        for row, criterion in enumerate(criteria):
            self.criteria_table.setItem(row, 0, _item(criterion.id, muted=True))
            self.criteria_table.setItem(row, 1, _item(criterion.name))
            direction = (
                "больше — лучше"
                if criterion.direction == Direction.MAXIMIZE
                else "меньше — лучше"
            )
            self.criteria_table.setItem(row, 2, _item(direction, muted=True))
            weight = weights.get(criterion.id)
            self.criteria_table.setItem(
                row, 3,
                _item(f"{weight:.3f}".replace(".", ",") if weight is not None else "—",
                      right=True),
            )

    def _fill_alternatives(self, result) -> None:
        scores = {e.alternative_id: e for e in result.ranking} if result else {}
        alternatives = self.state.project.alternatives
        self.alternatives_table.setRowCount(len(alternatives))
        for row, alternative in enumerate(alternatives):
            entry = scores.get(alternative.id)
            self.alternatives_table.setItem(row, 0, _item(alternative.id, muted=True))
            self.alternatives_table.setItem(row, 1, _item(alternative.name))
            self.alternatives_table.setItem(
                row, 2,
                _item(f"{entry.score:.3f}".replace(".", ",") if entry else "—", right=True),
            )
            self.alternatives_table.setItem(
                row, 3, _item(str(entry.rank) if entry else "—", right=True)
            )

    def _fill_experts(self) -> None:
        progress = self.state.progress()
        experts = self.state.project.experts
        self.experts_table.setRowCount(len(experts))
        for row, expert in enumerate(experts):
            done, total = progress.get(expert.id, (0, 0))
            self.experts_table.setItem(row, 0, _item(expert.id, muted=True))
            self.experts_table.setItem(row, 1, _item(expert.name))
            self.experts_table.setItem(row, 2, _item(expert.email, muted=True))
            self.experts_table.setCellWidget(row, 3, _progress_cell(done, total))

        total_done = sum(d for d, _ in progress.values())
        total_all = sum(t for _, t in progress.values())
        percent = int(round(100 * total_done / total_all)) if total_all else 0
        self.experts_hint.setText(f"Средняя готовность — {percent}%")

    # ------------------------------------------------------------ действия

    def _add_criterion(self) -> None:
        dialog = FormDialog(
            "Новый критерий",
            [
                ("Название", "text", ""),
                ("Направление", "choice", ["больше — лучше", "меньше — лучше"]),
            ],
            self,
        )
        if not dialog.exec():
            return
        name = dialog.value("Название")
        if not name:
            return
        direction = (
            Direction.MAXIMIZE
            if dialog.value("Направление").startswith("больше")
            else Direction.MINIMIZE
        )
        self.state.add_criterion(name, direction)
        self.reload()

    def _remove_criterion(self) -> None:
        code = self._selected_code(self.criteria_table)
        if code:
            self.state.remove_criterion(code)
            self.reload()

    def _add_alternative(self) -> None:
        dialog = FormDialog(
            "Новый объект ранжирования",
            [("Название", "text", ""), ("Дополнительный признак", "text", "")],
            self,
        )
        if not dialog.exec():
            return
        name = dialog.value("Название")
        if not name:
            return
        extra = dialog.value("Дополнительный признак")
        self.state.add_alternative(name, {"признак": extra} if extra else {})
        self.reload()

    def _remove_alternative(self) -> None:
        code = self._selected_code(self.alternatives_table)
        if code:
            self.state.remove_alternative(code)
            self.reload()

    def _add_expert(self) -> None:
        dialog = FormDialog(
            "Новый эксперт",
            [("Имя", "text", ""), ("E-mail", "text", "")],
            self,
        )
        if not dialog.exec():
            return
        name = dialog.value("Имя")
        if not name:
            return
        self.state.add_expert(name, dialog.value("E-mail"))
        self.reload()

    def _remove_expert(self) -> None:
        code = self._selected_code(self.experts_table)
        if code:
            self.state.remove_expert(code)
            self.reload()

    def _new_project(self) -> None:
        dialog = FormDialog(
            "Новый проект",
            [
                ("Название", "text", ""),
                ("Что ранжируем — ед. ч.", "text", "объект"),
                ("Что ранжируем — мн. ч.", "text", "объекты"),
                ("Описание", "text", ""),
            ],
            self,
        )
        if not dialog.exec():
            return
        name = dialog.value("Название")
        if not name:
            return
        self.state.add_project(
            name,
            dialog.value("Что ранжируем — ед. ч.") or "объект",
            dialog.value("Что ранжируем — мн. ч.") or "объекты",
            dialog.value("Описание"),
        )
        self.tabs.setCurrentIndex(0)

    def _selected_code(self, table: QTableWidget) -> str | None:
        row = table.currentRow()
        if row < 0:
            return None
        item = table.item(row, 0)
        return item.text() if item else None


# ------------------------------------------------------------------ утилиты


def _table(headers: list[str], widths: list[int] | None = None) -> QTableWidget:
    table = QTableWidget(0, len(headers))
    table.setHorizontalHeaderLabels(headers)
    table.verticalHeader().setVisible(False)
    table.setSelectionBehavior(QAbstractItemView.SelectRows)
    table.setSelectionMode(QAbstractItemView.SingleSelection)
    table.setEditTriggers(QAbstractItemView.NoEditTriggers)
    table.setAlternatingRowColors(False)
    table.setShowGrid(False)
    table.verticalHeader().setDefaultSectionSize(32)
    header = table.horizontalHeader()
    header.setStretchLastSection(False)
    if widths:
        for column, width in enumerate(widths):
            if width > 0:
                header.setSectionResizeMode(column, QHeaderView.Fixed)
                table.setColumnWidth(column, width)
            else:
                header.setSectionResizeMode(column, QHeaderView.Stretch)
    return table


def _table_card(table: QTableWidget) -> Card:
    card = Card(margins=(0, 0, 0, 0))
    card.add(table, 1)
    return card


def _item(text: str, muted: bool = False, right: bool = False) -> QTableWidgetItem:
    item = QTableWidgetItem(text)
    if muted:
        item.setForeground(Qt.gray)
    if right:
        item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
    return item


def _progress_cell(done: int, total: int) -> QWidget:
    holder = QWidget()
    layout = QHBoxLayout(holder)
    layout.setContentsMargins(4, 0, 4, 0)
    layout.setSpacing(8)
    bar = ProgressBar(height=5, tone="warn" if done < total else "")
    bar.set_fraction(done / total if total else 0)
    layout.addWidget(bar, 1)
    label = QLabel(f"{done}/{total}")
    label.setObjectName("Tiny")
    layout.addWidget(label)
    return holder


def _expert_row(expert, done: int, total: int) -> QWidget:
    holder = QWidget()
    layout = QVBoxLayout(holder)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(4)

    top = QHBoxLayout()
    top.setSpacing(6)
    name = QLabel(expert.name)
    name.setStyleSheet("font-weight:600;")
    top.addWidget(name)
    email = QLabel(expert.email)
    email.setObjectName("Faint")
    top.addWidget(email)
    top.addStretch(1)
    counter = QLabel(f"{done} / {total}")
    counter.setObjectName("Tiny")
    top.addWidget(counter)
    layout.addLayout(top)

    bar = ProgressBar(height=5, tone="warn" if done < total else "")
    bar.set_fraction(done / total if total else 0)
    layout.addWidget(bar)
    return holder


def _progress_of(state: AppState, index: int) -> tuple[int, int]:
    if index == state.index:
        return state.overall_progress()
    dataset = state.datasets[index]
    from ...core.demo import expert_progress

    progress = expert_progress(dataset.judgements, dataset.project)
    return sum(d for d, _ in progress.values()), sum(t for _, t in progress.values())


def _safe_result(state: AppState):
    try:
        return state.result()
    except Exception:
        return None


def _caption(text: str) -> QLabel:
    label = QLabel(text)
    label.setObjectName("Kicker")
    return label


def _line(text: str) -> QLabel:
    label = QLabel(text)
    label.setObjectName("Muted")
    return label


def _muted(text: str) -> QLabel:
    label = QLabel(text)
    label.setObjectName("Tiny")
    label.setWordWrap(True)
    return label
