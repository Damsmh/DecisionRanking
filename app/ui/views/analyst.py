"""Экран аналитика.

Экран показывает результат, который возвращает математический модуль.
"""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QFileDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from ...core.models import CalculationResult, Method, Role
from ...services import report as report_service
from ...services import store
from ...services.state import AppState
from ..results import (
    CheckList,
    MatrixConsistencyTable,
    RankingView,
    WeightsView,
)
from ..widgets import Card, scroll_area, small, vbox
from .base import SplitPage
from .ranking import RankingResults, STRICT_RANKING_TITLE, TIED_RANKING_TITLE, tied_ranking_placeholder


class AnalystPage(SplitPage):
    def __init__(self, state: AppState, parent=None):
        super().__init__(state, rail_width=264, parent=parent)
        # Временный адаптер к текущему ядру. Набор методов ЛР № 3 будет
        # подключён математическим модулем без выбора AHP в интерфейсе.
        self.method = Method.AHP
        self.result: CalculationResult | None = None
        self.error: str | None = None
        self._build_rail()
        self._build_main()
        self.finish_rail(Role.ANALYST)
        self.reload()

    # ------------------------------------------------------------- каркас

    def _build_rail(self) -> None:
        self.add_brand()
        self.add_project_selector()

        recount = QPushButton("Пересчитать")
        small(recount)
        recount.setCursor(Qt.PointingHandCursor)
        recount.clicked.connect(self.reload)
        self.rail_v.addWidget(recount)

    def _build_main(self) -> None:
        bar, layout = self.make_topbar()
        titles = QVBoxLayout()
        titles.setSpacing(2)
        title_row = QHBoxLayout()
        title_row.setSpacing(8)
        self.title = QLabel("Расчёт")
        self.title.setObjectName("PageTitle")
        title_row.addWidget(self.title)
        title_row.addStretch(1)
        titles.addLayout(title_row)
        layout.addLayout(titles, 1)

        export = QPushButton("Экспорт отчёта")
        small(export, "primary")
        export.setCursor(Qt.PointingHandCursor)
        export.clicked.connect(self._export)
        layout.addWidget(export)

        self.main_v.addWidget(bar)

        self.tabs = QTabWidget()
        self.tabs.addTab(self._tab_ranking(), "Рейтинг")
        self.tabs.addTab(self._tab_weights(), "Веса критериев")
        self.tabs.addTab(self._tab_consistency(), "Согласованность")
        self.method_tabs = QTabWidget()
        self.method_tabs.addTab(self.tabs, "Парные сравнения")
        self.simple_results = RankingResults(self.state)
        self.method_tabs.addTab(self.simple_results, STRICT_RANKING_TITLE)
        self.method_tabs.addTab(tied_ranking_placeholder(), TIED_RANKING_TITLE)
        self.method_tabs.currentChanged.connect(lambda index: bar.setVisible(index == 0))
        self.method_tabs.setCurrentWidget(self.simple_results)
        self.main_v.addWidget(self.method_tabs, 1)

    # ------------------------------------------------------------- вкладки

    def _tab_ranking(self) -> QWidget:
        page = QWidget()
        layout = vbox(page, (18, 16, 18, 18), 12)
        columns = QHBoxLayout()
        columns.setSpacing(12)

        ranking_card = Card("Итоговый рейтинг")
        self.ranking_view = RankingView()
        ranking_card.add(self.ranking_view, 1)
        columns.addWidget(ranking_card, 3)

        right = QVBoxLayout()
        right.setSpacing(12)
        weights_card = Card("Веса критериев")
        self.weights_view = WeightsView()
        weights_card.add(self.weights_view)
        right.addWidget(weights_card)

        checks_card = Card("Проверка оценок")
        self.checks = CheckList()
        checks_card.add(self.checks)
        self.checks_note = QLabel()
        self.checks_note.setObjectName("Tiny")
        self.checks_note.setWordWrap(True)
        checks_card.add(self.checks_note)
        right.addWidget(checks_card)
        right.addStretch(1)

        holder = QWidget()
        holder.setLayout(right)
        columns.addWidget(holder, 2)
        layout.addLayout(columns, 1)
        return scroll_area(page)

    def _tab_weights(self) -> QWidget:
        page = QWidget()
        layout = vbox(page, (18, 16, 18, 18), 12)
        columns = QHBoxLayout()
        columns.setSpacing(12)

        weights_card = Card("Распределение весов")
        self.weights_full = WeightsView()
        weights_card.add(self.weights_full, 1)
        columns.addWidget(weights_card, 2)

        table_card = Card("Критерии проекта")
        self.weights_table = QTableWidget(0, 4)
        self.weights_table.setHorizontalHeaderLabels(
            ["Код", "Критерий", "Направление", "Вес"]
        )
        self.weights_table.verticalHeader().setVisible(False)
        self.weights_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.weights_table.setSelectionMode(QAbstractItemView.NoSelection)
        self.weights_table.setShowGrid(False)
        header = self.weights_table.horizontalHeader()
        header.setStretchLastSection(False)
        header.setSectionResizeMode(1, QHeaderView.Stretch)
        self.weights_table.setColumnWidth(0, 56)
        self.weights_table.setColumnWidth(2, 140)
        self.weights_table.setColumnWidth(3, 80)
        self.weights_table.verticalHeader().setDefaultSectionSize(32)
        table_card.add(self.weights_table, 1)
        columns.addWidget(table_card, 3)
        layout.addLayout(columns, 1)
        return scroll_area(page)

    def _tab_consistency(self) -> QWidget:
        page = QWidget()
        layout = vbox(page, (18, 16, 18, 18), 12)

        summary = Card("Согласованность матрицы критериев")
        self.criteria_consistency = QLabel("—")
        self.criteria_consistency.setStyleSheet("font-weight:600;")
        self.criteria_note = QLabel()
        self.criteria_note.setObjectName("Tiny")
        self.criteria_note.setWordWrap(True)
        summary.add(self.criteria_consistency)
        summary.add(self.criteria_note)
        layout.addWidget(summary)

        table_card = Card("Все матрицы проекта")
        self.consistency_table = MatrixConsistencyTable()
        table_card.add(self.consistency_table, 1)
        layout.addWidget(table_card, 1)
        return scroll_area(page)

    # -------------------------------------------------------------- данные

    def reload(self) -> None:
        self.dirty = False
        self.simple_results.reload()
        self.sync_project_box()
        project = self.state.project
        self.result = None
        self.error = None
        try:
            self.result = self.state.result(self.method)
        except NotImplementedError as exc:
            self.error = (
                f"Метод «{self.method.value}» ещё не реализован в математическом "
                f"модуле. {exc}"
            )
        except Exception as exc:
            self.error = f"Расчёт невозможен: {exc}"

        self.title.setText(f"Результаты · {project.name}")

        self.ranking_view.set_data(project, self.result)
        self.weights_view.set_data(project, self.result)
        self.weights_full.set_data(project, self.result)
        self._fill_weights_table(project)
        self._fill_checks(project)
        self._fill_consistency(project)
        self.consistency_table.set_data(project, self.state)

    def _fill_weights_table(self, project) -> None:
        weights = self.result.weights if self.result else {}
        self.weights_table.setRowCount(len(project.criteria))
        for row, criterion in enumerate(project.criteria):
            self.weights_table.setItem(row, 0, _item(criterion.id, muted=True))
            self.weights_table.setItem(row, 1, _item(criterion.name))
            direction = "больше — лучше" if criterion.direction.value == "max" \
                else "меньше — лучше"
            self.weights_table.setItem(row, 2, _item(direction, muted=True))
            weight = weights.get(criterion.id)
            self.weights_table.setItem(
                row, 3,
                _item(f"{weight:.3f}".replace(".", ",") if weight is not None else "—",
                      right=True),
            )

    def _fill_checks(self, project) -> None:
        checks: list[tuple[str, str]] = []
        if self.error:
            checks.append((self.error, "bad"))
        if self.result is not None:
            if self.result.warnings:
                checks.extend((warning, "warn") for warning in self.result.warnings)
            else:
                checks.append(("Все матрицы согласованы, оценки полные", "ok"))
            report = self.result.criteria_consistency
            if report is not None:
                checks.append((
                    "Согласованность критериев в норме"
                    if report.is_acceptable
                    else "Согласованность критериев выше порога",
                    "ok" if report.is_acceptable else "warn",
                ))
        elif not self.error:
            checks.append(("Расчёт ещё не выполнялся", "warn"))
        self.checks.set_items(checks)

        done, total = self.state.overall_progress()
        self.checks_note.setText(f"Заполнено матриц: {done} из {total}")

    def _fill_consistency(self, project) -> None:
        report = self.result.criteria_consistency if self.result else None
        if report is None:
            self.criteria_consistency.setText("Матрица критериев не рассчитана")
            self.criteria_consistency.setStyleSheet("")
            self.criteria_note.setText(
                "Заполните матрицу критериев — или проверьте сообщение об ошибке."
            )
            return
        verdict = "согласована" if report.is_acceptable else "требует правки"
        self.criteria_consistency.setText(
            f"ОС = {report.cr:.3f}".replace(".", ",") + f"   ·   {verdict}"
        )
        self.criteria_note.setText(
            f"λmax = {report.lambda_max:.4f} · ИС = {report.ci:.4f} · "
            f"порог ОС ≤ 0,10 · критериев: {report.n}"
        )

    # ------------------------------------------------------------- экспорт

    def _export(self) -> None:
        if self.result is None:
            QMessageBox.warning(
                self, "Нет результата",
                self.error or "Сначала выполните расчёт."
            )
            return
        project = self.state.project
        safe_name = "".join(
            ch if ch.isalnum() or ch in " -_" else "_" for ch in project.name
        ).strip() or "report"
        default = str(store.DEFAULT_PATH.parent / f"{safe_name}.md")
        path, _ = QFileDialog.getSaveFileName(
            self, "Сохранить отчёт", default, "Markdown (*.md);;Все файлы (*)"
        )
        if not path:
            return
        text = report_service.build_markdown(self.state, self.result)
        try:
            Path(path).write_text(text, encoding="utf-8")
        except OSError as exc:
            QMessageBox.warning(self, "Не удалось сохранить", str(exc))
            return
        QMessageBox.information(self, "Отчёт сохранён", path)

    def show_tab(self, index: int) -> None:
        if 0 <= index < self.tabs.count():
            self.method_tabs.setCurrentWidget(self.tabs)
            self.tabs.setCurrentIndex(index)


def _item(text: str, muted: bool = False, right: bool = False) -> QTableWidgetItem:
    item = QTableWidgetItem(text)
    if muted:
        item.setForeground(Qt.gray)
    if right:
        item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
    return item
