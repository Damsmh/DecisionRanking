"""Экран эксперта (вариант D · Split).

Слева — проект, эксперт, прогресс и список матриц. Справа — матрица
парных сравнений и живая согласованность. Редактируется только верхний
треугольник, нижний считается автоматически.
"""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ...core.models import MatrixKind, PairwiseMatrix, Role
from ...services.state import AppState
from .. import theme
from ..widgets import (
    Card,
    Dot,
    ProgressBar,
    Rule,
    Tag,
    clear_layout,
    scroll_area,
    small,
)
from .base import SplitPage
from .ranking import RankingEditor, STRICT_RANKING_TITLE, TIED_RANKING_TITLE, tied_ranking_placeholder
from PySide6.QtWidgets import QTabWidget

SAATY = [1, 2, 3, 4, 5, 6, 7, 8, 9]
SCALE_ROWS = [
    ("1", "равная важность"),
    ("3", "умеренное превосходство"),
    ("5", "сильное превосходство"),
    ("7", "очень сильное"),
    ("9", "абсолютное"),
]


class ExpertPage(SplitPage):
    def __init__(self, state: AppState, parent=None):
        super().__init__(state, rail_width=272, parent=parent)
        self._matrix: PairwiseMatrix | None = None
        self._active: tuple[int, int] | None = None
        self._loading = False
        self._items: list[_MatrixItem] = []
        self._build_rail()
        self._build_main()
        self.finish_rail(Role.EXPERT)
        self.reload()

    # ------------------------------------------------------------- каркас

    def _build_rail(self) -> None:
        self.add_brand()
        self.add_project_selector()

        self.expert_caption = self.rail_caption("ЭКСПЕРТ")
        self.expert_box = QComboBox()
        self.expert_box.currentIndexChanged.connect(self._expert_changed)
        self.rail_v.addWidget(self.expert_box)
        self.rail_v.addSpacing(12)

        self.pair_rail = QWidget()
        self.pair_rail_layout = QVBoxLayout(self.pair_rail)
        self.pair_rail_layout.setContentsMargins(0, 0, 0, 0)
        self.rail_v.addWidget(self.pair_rail)
        self.progress_card = QFrame()
        self.progress_card.setObjectName("RailCard")
        progress_layout = QVBoxLayout(self.progress_card)
        progress_layout.setContentsMargins(9, 8, 9, 9)
        progress_layout.setSpacing(5)
        top = QHBoxLayout()
        top.setSpacing(6)
        caption = QLabel("Мой прогресс")
        caption.setObjectName("Muted")
        self.progress_value = QLabel("0 / 0")
        self.progress_value.setStyleSheet("font-weight:600;")
        top.addWidget(caption)
        top.addStretch(1)
        top.addWidget(self.progress_value)
        progress_layout.addLayout(top)
        self.progress_bar = ProgressBar(height=6)
        progress_layout.addWidget(self.progress_bar)
        self.pair_rail_layout.addWidget(self.progress_card)

        self.weights_caption = QLabel("ВЕСА КРИТЕРИЕВ", objectName="Kicker")
        self.pair_rail_layout.addWidget(self.weights_caption)
        self.weights_box = QVBoxLayout()
        self.weights_box.setContentsMargins(0, 0, 0, 0)
        self.weights_box.setSpacing(2)
        self.pair_rail_layout.addLayout(self.weights_box)

        self.criteria_caption = QLabel("ПО КРИТЕРИЯМ", objectName="Kicker")
        self.pair_rail_layout.addWidget(self.criteria_caption)
        self.criteria_box = QVBoxLayout()
        self.criteria_box.setContentsMargins(0, 0, 0, 0)
        self.criteria_box.setSpacing(2)
        self.pair_rail_layout.addLayout(self.criteria_box)

    def _build_main(self) -> None:
        bar, layout = self.make_topbar()
        titles = QVBoxLayout()
        titles.setSpacing(2)
        title_row = QHBoxLayout()
        title_row.setSpacing(8)
        self.title = QLabel("Матрица")
        self.title.setObjectName("PageTitle")
        self.status_tag = Tag("не заполнено", "warn")
        title_row.addWidget(self.title)
        title_row.addWidget(self.status_tag)
        title_row.addStretch(1)
        titles.addLayout(title_row)
        layout.addLayout(titles, 1)

        help_button = QPushButton("Как сравнивать")
        small(help_button)
        help_button.clicked.connect(self._show_help)
        layout.addWidget(help_button)

        save = QPushButton("Сохранить")
        small(save)
        save.clicked.connect(self.save_requested.emit)
        layout.addWidget(save)

        pair_page = QWidget()
        pair_layout = QVBoxLayout(pair_page)
        pair_layout.setContentsMargins(0, 0, 0, 0)
        pair_layout.addWidget(bar)

        page = QWidget()
        body = QVBoxLayout(page)
        body.setContentsMargins(18, 16, 18, 18)
        body.setSpacing(12)

        columns = QHBoxLayout()
        columns.setSpacing(14)

        left = QVBoxLayout()
        left.setSpacing(10)

        progress_row = QHBoxLayout()
        progress_row.setSpacing(10)
        self.filled_label = QLabel("Заполнено 0 из 0")
        self.filled_label.setObjectName("Kicker")
        progress_row.addWidget(self.filled_label)
        self.fill_bar = ProgressBar(height=5)
        self.fill_bar.setFixedWidth(170)
        progress_row.addWidget(self.fill_bar)
        progress_row.addStretch(1)
        left.addLayout(progress_row)

        matrix_card = Card(margins=(16, 14, 16, 14), spacing=10)
        self.matrix_holder = QHBoxLayout()
        self.matrix_holder.setSpacing(0)
        self.matrix_holder.addStretch(1)
        self.matrix_table = QTableWidget()
        self.matrix_table.setShowGrid(True)
        self.matrix_table.setGridStyle(Qt.SolidLine)
        self.matrix_table.setFrameShape(QFrame.NoFrame)
        self.matrix_table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.matrix_table.setEditTriggers(
            QAbstractItemView.DoubleClicked | QAbstractItemView.EditKeyPressed
        )
        self.matrix_table.horizontalHeader().setSectionResizeMode(QHeaderView.Fixed)
        self.matrix_table.horizontalHeader().setDefaultSectionSize(64)
        self.matrix_table.verticalHeader().setDefaultSectionSize(38)
        self.matrix_table.verticalHeader().setFixedWidth(172)
        self.matrix_table.verticalHeader().setDefaultAlignment(
            Qt.AlignLeft | Qt.AlignVCenter
        )
        self.matrix_table.itemChanged.connect(self._cell_changed)
        self.matrix_table.currentCellChanged.connect(self._cell_selected)
        self.matrix_holder.addWidget(self.matrix_table)
        self.matrix_holder.addStretch(1)
        matrix_card.v.addLayout(self.matrix_holder)

        matrix_card.v.addWidget(Rule())

        pair_row = QHBoxLayout()
        pair_row.setSpacing(6)
        pair_titles = QVBoxLayout()
        pair_titles.setSpacing(1)
        pair_caption = QLabel("Выбрана пара")
        pair_caption.setObjectName("Tiny")
        self.pair_label = QLabel("—")
        self.pair_label.setStyleSheet("font-weight:600;")
        self.pair_label.setWordWrap(True)
        self.pair_label.setMinimumWidth(0)
        pair_titles.addWidget(pair_caption)
        pair_titles.addWidget(self.pair_label)
        pair_row.addLayout(pair_titles, 1)
        pair_row.addWidget(QLabel("Оценка:"))
        self.scale_buttons = []
        for value in SAATY:
            button = QPushButton(str(value))
            button.setObjectName("Scale")
            button.setCheckable(True)
            button.setCursor(Qt.PointingHandCursor)
            button.setFixedSize(28, 26)
            button.clicked.connect(lambda _=False, v=value: self._apply_scale(v))
            self.scale_buttons.append(button)
            pair_row.addWidget(button)
        clear = QPushButton("Очистить")
        small(clear, "ghost")
        clear.clicked.connect(self._clear_matrix)
        pair_row.addWidget(clear)
        matrix_card.v.addLayout(pair_row)

        left.addWidget(matrix_card)

        note = QLabel(
            "Сравнение взаимное: если A важнее B в 3 раза, то B важнее A в 1/3. "
            "Нижний треугольник заполняется сам."
        )
        note.setObjectName("Tiny")
        note.setWordWrap(True)
        left.addWidget(note)
        left.addStretch(1)
        columns.addLayout(left, 1)

        right = QVBoxLayout()
        right.setSpacing(12)

        scale_card = Card("Шкала Саати")
        for value, text in SCALE_ROWS:
            row = QHBoxLayout()
            row.setSpacing(8)
            number = QLabel(value)
            number.setObjectName("Faint")
            number.setFixedWidth(14)
            row.addWidget(number)
            caption = QLabel(text)
            caption.setObjectName("Muted")
            row.addWidget(caption, 1)
            scale_card.v.addLayout(row)
        right.addWidget(scale_card)

        self.consistency_card = Card("Согласованность")
        self.consistency_value = QLabel("—")
        self.consistency_value.setStyleSheet("font-weight:600;")
        self.consistency_bar = ProgressBar(height=5)
        self.consistency_note = QLabel()
        self.consistency_note.setObjectName("Tiny")
        self.consistency_note.setWordWrap(True)
        self.consistency_card.add(self.consistency_value)
        self.consistency_card.add(self.consistency_bar)
        self.consistency_card.add(self.consistency_note)
        right.addWidget(self.consistency_card)

        objects_card = Card("Объекты сравнения")
        self.objects_box = QVBoxLayout()
        self.objects_box.setSpacing(3)
        objects_card.v.addLayout(self.objects_box)
        right.addWidget(objects_card)
        right.addStretch(1)

        right_holder = QWidget()
        right_holder.setFixedWidth(252)
        right_holder.setLayout(right)
        columns.addWidget(right_holder)
        body.addLayout(columns, 1)

        pair_layout.addWidget(scroll_area(page), 1)
        self.method_tabs = QTabWidget()
        self.method_tabs.addTab(pair_page, "Парные сравнения")
        self.ranking_editor = RankingEditor(self.state)
        self.ranking_editor.save_requested.connect(self.save_requested.emit)
        self.method_tabs.addTab(self.ranking_editor, STRICT_RANKING_TITLE)
        self.method_tabs.addTab(tied_ranking_placeholder(), TIED_RANKING_TITLE)
        self.method_tabs.currentChanged.connect(lambda index: self.pair_rail.setVisible(index == 0))
        self.method_tabs.setCurrentWidget(self.ranking_editor)
        self.main_v.addWidget(self.method_tabs, 1)

    # ------------------------------------------------------------- данные

    def reload(self) -> None:
        self.dirty = False
        self.sync_project_box()
        project = self.state.project

        current_expert = self.expert_box.currentData()
        self.expert_box.blockSignals(True)
        self.expert_box.clear()
        for expert in project.experts:
            self.expert_box.addItem(expert.name, expert.id)
        if current_expert:
            index = self.expert_box.findData(current_expert)
            if index >= 0:
                self.expert_box.setCurrentIndex(index)
        self.expert_box.blockSignals(False)

        has_experts = bool(project.experts)
        self.expert_caption.setVisible(has_experts)
        self.expert_box.setVisible(has_experts)
        self.ranking_editor.reload(self.expert_box.currentData())
        self._rebuild_list()

        if not has_experts:
            self.title.setText("Нет экспертов")
            self.status_tag.setText("черновик")
            self.status_tag.set_kind("warn")
            self.matrix_table.clear()
            self.matrix_table.setRowCount(0)
            self.matrix_table.setColumnCount(0)
            self._matrix = None
            self._update_progress()
            return

        self._update_progress()

    def _expert_changed(self, _index: int) -> None:
        self.ranking_editor.reload(self.expert_box.currentData())
        self._rebuild_list()

    def _rebuild_list(self) -> None:
        clear_layout(self.weights_box)
        clear_layout(self.criteria_box)
        self._items.clear()

        project = self.state.project
        expert_id = self.expert_box.currentData()
        if not expert_id:
            self._matrix = None
            self._update_progress()
            return

        criteria_matrix = self.state.matrix_of(expert_id, None)
        if criteria_matrix is not None:
            item = self._add_item("Критерии × критерии", criteria_matrix, None)
            self.weights_box.addWidget(item)

        for criterion in project.criteria:
            matrix = self.state.matrix_of(expert_id, criterion.id)
            if matrix is None:
                continue
            label = f"{criterion.id} · {criterion.name}"
            item = self._add_item(label, matrix, criterion.id)
            self.criteria_box.addWidget(item)

        if self._items:
            self._select(self._items[0])
        else:
            self._matrix = None
            self.matrix_table.clear()
            self.matrix_table.setRowCount(0)
            self.matrix_table.setColumnCount(0)

    def _add_item(self, label: str, matrix: PairwiseMatrix,
                  criterion_id: str | None) -> "_MatrixItem":
        item = _MatrixItem(label, matrix, criterion_id, self.state)
        item.clicked.connect(lambda _=False, it=item: self._select(it))
        self._items.append(item)
        return item

    def _select(self, item: "_MatrixItem") -> None:
        for other in self._items:
            other.setChecked(other is item)
        self._matrix = item.matrix
        self._active = None
        self._render_matrix()

    # ------------------------------------------------------------- матрица

    def _render_matrix(self) -> None:
        matrix = self._matrix
        if matrix is None:
            return
        project = self.state.project
        palette = theme.palette()

        if matrix.kind == MatrixKind.CRITERIA:
            title = "Веса критериев"
            subtitle = "Сравните важность критериев между собой"
        else:
            criterion = project.criterion(matrix.criterion_id or "")
            title = f"{criterion.id} · {criterion.name}" if criterion else "Матрица"
            subtitle = f"Сравните {project.subject_plural} по этому критерию"
        self.title.setText(title)
        complete = matrix.is_complete()
        self.status_tag.setText("заполнено" if complete else "не заполнено")
        self.status_tag.set_kind("ok" if complete else "warn")

        names = (
            {c.id: c.name for c in project.criteria}
            if matrix.kind == MatrixKind.CRITERIA
            else {a.id: a.name for a in project.alternatives}
        )

        self._loading = True
        n = matrix.size
        self.matrix_table.clear()
        self.matrix_table.setRowCount(n)
        self.matrix_table.setColumnCount(n)
        self.matrix_table.setHorizontalHeaderLabels(matrix.row_ids)
        self.matrix_table.setVerticalHeaderLabels(
            [f"{rid} · {names.get(rid, rid)}" for rid in matrix.row_ids]
        )
        self.matrix_table.setFixedHeight(
            n * 38 + self.matrix_table.horizontalHeader().sizeHint().height() + 2
        )
        self.matrix_table.setFixedWidth(172 + n * 64 + 2)

        for i in range(n):
            for j in range(n):
                value = matrix.values[i][j]
                cell = QTableWidgetItem(_format(value) if value else "")
                cell.setTextAlignment(Qt.AlignCenter)
                if i == j:
                    cell.setFlags(Qt.ItemIsEnabled)
                    cell.setBackground(QColor(palette.mx_diag))
                    cell.setForeground(QColor(palette.faint))
                elif j < i:
                    cell.setFlags(Qt.ItemIsEnabled)
                    cell.setForeground(QColor(palette.mx_low))
                    font = QFont()
                    font.setItalic(True)
                    cell.setFont(font)
                    cell.setBackground(QColor(0, 0, 0, 0))
                else:
                    cell.setFlags(
                        Qt.ItemIsEnabled | Qt.ItemIsEditable | Qt.ItemIsSelectable
                    )
                    cell.setBackground(QColor(palette.mx_hi))
                    cell.setForeground(QColor(palette.ink))
                    if value:
                        font = QFont()
                        font.setWeight(QFont.DemiBold)
                        cell.setFont(font)
                self.matrix_table.setItem(i, j, cell)
        self._loading = False

        self._update_objects(matrix, names)
        self._update_consistency()
        if n > 1:
            self.matrix_table.setCurrentCell(0, 1)
            self._cell_selected(0, 1, -1, -1)
        else:
            self.pair_label.setText("—")

    def _cell_selected(self, row: int, column: int, _prev_row: int, _prev_column: int) -> None:
        matrix = self._matrix
        if matrix is None or row < 0 or column < 0:
            return
        if row == column:
            return
        i, j = min(row, column), max(row, column)
        self._set_active(i, j)

    def _set_active(self, i: int, j: int) -> None:
        matrix = self._matrix
        if matrix is None or not (0 <= i < matrix.size and 0 <= j < matrix.size):
            return
        palette = theme.palette()
        if self._active is not None:
            old_i, old_j = self._active
            cell = self.matrix_table.item(old_i, old_j)
            if cell is not None:
                cell.setBackground(QColor(palette.mx_hi))
                cell.setForeground(QColor(palette.ink))
                font = QFont()
                font.setWeight(QFont.DemiBold if matrix.values[old_i][old_j] else QFont.Normal)
                cell.setFont(font)
        self._active = (i, j)
        cell = self.matrix_table.item(i, j)
        if cell is not None:
            cell.setBackground(QColor(palette.accent))
            cell.setForeground(QColor(palette.on_accent))
            font = QFont()
            font.setWeight(QFont.DemiBold)
            cell.setFont(font)

        project = self.state.project
        names = (
            {c.id: c.name for c in project.criteria}
            if matrix.kind == MatrixKind.CRITERIA
            else {a.id: a.name for a in project.alternatives}
        )
        left = f"{matrix.row_ids[i]} · {names.get(matrix.row_ids[i], '')}"
        right = f"{matrix.row_ids[j]} · {names.get(matrix.row_ids[j], '')}"
        self.pair_label.setText(f"{left}  —  {right}")
        value = matrix.values[i][j]
        active = int(round(value)) if value >= 1 else None
        for button, number in zip(self.scale_buttons, SAATY):
            button.setChecked(number == active)

    def _cell_changed(self, item: QTableWidgetItem) -> None:
        if self._loading or self._matrix is None:
            return
        i, j = item.row(), item.column()
        if j <= i:
            return
        value = _parse(item.text())
        if value is None:
            self._loading = True
            item.setText(_format(self._matrix.values[i][j]))
            self._loading = False
            return
        self._loading = True
        self.state.set_comparison(self._matrix, i, j, value)
        self._write_cells(i, j, value)
        self._loading = False
        self._after_change()

    def _apply_scale(self, value: int) -> None:
        if self._matrix is None or self._active is None:
            return
        i, j = self._active
        self._loading = True
        self.state.set_comparison(self._matrix, i, j, float(value))
        self._write_cells(i, j, float(value))
        self._loading = False
        self._set_active(i, j)
        self._after_change()

    def _write_cells(self, i: int, j: int, value: float) -> None:
        matrix = self._matrix
        if matrix is None:
            return
        matrix.values[i][j] = value
        matrix.values[j][i] = 1.0 / value if value else 0.0
        upper = self.matrix_table.item(i, j)
        lower = self.matrix_table.item(j, i)
        if upper is not None:
            upper.setText(_format(value))
        if lower is not None:
            lower.setText(_format(1.0 / value) if value else "")

    def _after_change(self) -> None:
        matrix = self._matrix
        if matrix is None:
            return
        self._refresh_item_status(matrix)
        self._update_consistency()
        self._update_progress()
        complete = matrix.is_complete()
        self.status_tag.setText("заполнено" if complete else "не заполнено")
        self.status_tag.set_kind("ok" if complete else "warn")

    def _clear_matrix(self) -> None:
        matrix = self._matrix
        if matrix is None:
            return
        n = matrix.size
        for i in range(n):
            for j in range(n):
                matrix.values[i][j] = 1.0 if i == j else 0.0
        self.state.notify()
        self._render_matrix()
        self._refresh_item_status(matrix)
        self._update_progress()

    # --------------------------------------------------------- вспомогательное

    def _refresh_item_status(self, matrix: PairwiseMatrix) -> None:
        for item in self._items:
            if item.matrix is matrix:
                item.refresh()
                break

    def _update_progress(self) -> None:
        expert_id = self.expert_box.currentData()
        done, total = self.state.progress().get(expert_id, (0, 0))
        self.progress_value.setText(f"{done} / {total}")
        self.progress_bar.set_fraction(done / total if total else 0)
        self.filled_label.setText(f"Заполнено {done} из {total} матриц")

    def _update_consistency(self) -> None:
        matrix = self._matrix
        if matrix is None:
            return
        if not matrix.is_complete():
            self.consistency_value.setText(
                f"Заполнено {matrix.filled_count()} из {matrix.total_count()} сравнений"
            )
            self.consistency_value.setStyleSheet(f"color:{theme.palette().muted};")
            self.consistency_bar.set_fraction(
                matrix.filled_count() / matrix.total_count()
                if matrix.total_count() else 0
            )
            self.consistency_note.setText(
                "Отношение согласованности появится после заполнения всей матрицы."
            )
            return
        try:
            report = self.state.engine.consistency(matrix)
        except Exception as exc:
            self.consistency_value.setText("Ошибка расчёта")
            self.consistency_note.setText(str(exc))
            return
        palette = theme.palette()
        self.consistency_value.setText(
            f"ОС = {report.cr:.3f}".replace(".", ",")
            + ("   ·   согласовано" if report.is_acceptable else "   ·   требует правки")
        )
        self.consistency_value.setStyleSheet(
            f"font-weight:600; color:{palette.ok if report.is_acceptable else palette.warn};"
        )
        self.consistency_bar.set_fraction(min(1.0, report.cr / 0.20))
        if report.cr > 0.10:
            self.consistency_bar.setProperty("tone", "warn")
            theme.repolish(self.consistency_bar)
        else:
            self.consistency_bar.setProperty("tone", "")
            theme.repolish(self.consistency_bar)
        self.consistency_note.setText(
            f"λmax = {report.lambda_max:.3f} · ИС = {report.ci:.4f} · порог ОС ≤ 0,10. "
            + ("Оценки можно оставить."
               if report.is_acceptable
               else "Пересмотрите самые противоречивые пары.")
        )

    def _update_objects(self, matrix: PairwiseMatrix, names: dict[str, str]) -> None:
        clear_layout(self.objects_box)
        for obj_id in matrix.row_ids:
            row = QLabel(f"{obj_id} · {names.get(obj_id, obj_id)}")
            row.setObjectName("Muted")
            row.setToolTip(names.get(obj_id, obj_id))
            self.objects_box.addWidget(row)

    def _show_help(self) -> None:
        QMessageBox.information(
            self,
            "Как сравнивать",
            "Сравнивайте объекты попарно: во сколько раз один важнее другого.\n\n"
            "1 — равная важность\n"
            "3 — умеренное превосходство\n"
            "5 — сильное превосходство\n"
            "7 — очень сильное\n"
            "9 — абсолютное\n\n"
            "Промежуточные значения 2, 4, 6, 8 тоже допустимы.\n"
            "Заполняйте только верхний треугольник — обратные значения "
            "подставятся автоматически.",
        )


class _MatrixItem(QPushButton):
    def __init__(self, label: str, matrix: PairwiseMatrix,
                 criterion_id: str | None, state: AppState, parent=None):
        super().__init__(parent)
        self.matrix = matrix
        self.criterion_id = criterion_id
        self.state = state
        self.setObjectName("ProjectRow")
        self.setCheckable(True)
        self.setAutoExclusive(True)
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedHeight(34)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(9, 0, 9, 0)
        layout.setSpacing(7)
        self.dot = Dot()
        layout.addWidget(self.dot)
        self.label = QLabel(label)
        self.label.setStyleSheet("font-size:9pt;")
        layout.addWidget(self.label, 1)
        self.status = QLabel()
        self.status.setObjectName("Faint")
        layout.addWidget(self.status)
        self.refresh()

    def refresh(self) -> None:
        matrix = self.matrix
        if not matrix.is_complete():
            self.dot.set_tone("")
            self.status.setText(f"{matrix.filled_count()}/{matrix.total_count()}")
            return
        report = None
        try:
            report = self.state.engine.consistency(matrix)
        except Exception:
            report = None
        if report is None:
            self.dot.set_tone("ok")
            self.status.setText("✓")
        else:
            self.dot.set_tone("ok" if report.is_acceptable else "warn")
            self.status.setText(f"ОС {report.cr:.3f}".replace(".", ","))


# ------------------------------------------------------------------ числа


def _format(value: float) -> str:
    if value <= 0:
        return ""
    if value >= 1:
        return f"{value:g}"
    inverse = 1.0 / value
    return f"1/{inverse:g}"


def _parse(text: str) -> float | None:
    text = text.strip().replace(",", ".").replace(" ", "")
    if not text:
        return None
    try:
        if "/" in text:
            numerator, denominator = text.split("/", 1)
            value = float(numerator) / float(denominator)
        else:
            value = float(text)
    except (ValueError, ZeroDivisionError):
        return None
    if value <= 0 or value > 9 or value < 1 / 9:
        return None
    if value >= 1:
        return float(min(9, max(1, round(value))))
    return 1.0 / min(9, max(1, round(1.0 / value)))
