"""Управление проектами, альтернативами и участниками."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView, QHeaderView, QHBoxLayout, QLabel, QMessageBox,
    QSizePolicy, QTableWidget, QTableWidgetItem, QWidget,
)

from ...core.models import Role
from ..widgets import Card, FormDialog, StatCard, button, vbox
from .base import SplitPage


class AdminPage(SplitPage):
    def __init__(self, state, parent=None):
        super().__init__(state, parent=parent)
        self.add_brand()
        self.add_project_selector()
        self.finish_rail(Role.ADMIN)

        bar, header = self.make_topbar()
        self.title = QLabel()
        self.title.setTextFormat(Qt.PlainText)
        self.title.setObjectName("PageTitle")
        self.title.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        header.addWidget(self.title, 1)
        new_project = button("Новый проект", "add")
        new_project.clicked.connect(self._new_project)
        header.addWidget(new_project)
        save = button("Сохранить проект", "save")
        save.clicked.connect(self.save_requested.emit)
        header.addWidget(save)
        self.main_v.addWidget(bar)

        content = QWidget()
        layout = vbox(content, (24, 22, 24, 24), 16)
        self.guide = QLabel()
        self.guide.setObjectName("Muted")
        self.guide.setWordWrap(True)
        layout.addWidget(self.guide)

        stats = QHBoxLayout()
        stats.setSpacing(14)
        self.strict_progress = StatCard("Без связанных рангов")
        self.tied_progress = StatCard("Со связанными рангами")
        stats.addWidget(self.strict_progress, 1)
        stats.addWidget(self.tied_progress, 1)
        layout.addLayout(stats)

        tables = QHBoxLayout()
        tables.setSpacing(14)
        alternatives, self.alternatives = self._manage_card(
            "Альтернативы", ("Название",),
            "Добавить альтернативу", self._add_alternative, self.state.remove_alternative,
        )
        experts, self.experts = self._manage_card(
            "Эксперты", ("Имя", "Принято оценок"),
            "Добавить эксперта", self._add_expert, self.state.remove_expert,
        )
        tables.addWidget(alternatives, 1)
        tables.addWidget(experts, 1)
        layout.addLayout(tables, 1)

        self.open_expert = button("К вводу оценок", "arrow_forward", role="primary")
        self.open_expert.clicked.connect(lambda: self.role_requested.emit(Role.EXPERT))
        self.open_results = button("Открыть итоги", "bar_chart")
        self.open_results.clicked.connect(lambda: self.results_requested.emit(False))
        actions = QHBoxLayout()
        actions.addStretch(1)
        actions.addWidget(self.open_results)
        actions.addWidget(self.open_expert)
        layout.addLayout(actions)
        self.main_v.addWidget(content, 1)
        self.reload()

    def _manage_card(self, title, headers, add_label, add, remove):
        card = Card(title)
        table = QTableWidget(0, len(headers))
        table.setHorizontalHeaderLabels(headers)
        table.setSelectionBehavior(QAbstractItemView.SelectRows)
        table.setSelectionMode(QAbstractItemView.SingleSelection)
        table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        table.setAlternatingRowColors(True)
        table.verticalHeader().hide()
        table.verticalHeader().setDefaultSectionSize(46)
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        card.add(table, 1)

        actions = QHBoxLayout()
        add_button = button(add_label, "add")
        add_button.clicked.connect(add)
        actions.addWidget(add_button, 1)
        delete_button = button("Удалить", "delete_outline")
        delete_button.setEnabled(False)
        table.itemSelectionChanged.connect(
            lambda: delete_button.setEnabled(bool(table.selectedItems()))
        )
        delete_button.clicked.connect(lambda: self._remove_selected(table, remove))
        actions.addWidget(delete_button)
        card.v.addLayout(actions)
        return card, table

    def reload(self):
        super().reload()
        self.sync_project_box()
        project = self.state.project
        self.title.setText(project.name)
        self.title.setToolTip(project.name)
        if len(project.alternatives) < 2 or not project.experts:
            self.guide.setText("Для начала добавьте минимум две альтернативы и одного эксперта.")
        else:
            self.guide.setText("Перейдите к вводу оценок и примите ранжирование каждого эксперта.")
        strict = self.state.ranking_summary().points
        tied = self.state.ranking_summary(tied=True).points
        self.strict_progress.set_value(f"{len(strict)} / {len(project.experts)}", "экспертов с оценкой")
        self.tied_progress.set_value(f"{len(tied)} / {len(project.experts)}", "экспертов с оценкой")
        self.open_expert.setEnabled(len(project.alternatives) >= 2 and bool(project.experts))
        self._fill_table(self.alternatives, [(a.id, a.name) for a in project.alternatives])
        self._fill_table(self.experts, [
            (e.id, e.name, f"{int(e.id in strict) + int(e.id in tied)} / 2")
            for e in project.experts
        ])

    @staticmethod
    def _fill_table(table, rows):
        table.clearSelection()
        table.setRowCount(len(rows))
        for row, (key, *values) in enumerate(rows):
            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                item.setToolTip(value)
                if column == 0:
                    item.setData(Qt.UserRole, key)
                table.setItem(row, column, item)

    def _remove_selected(self, table, remove):
        selected = table.selectedIndexes()
        if not selected:
            return
        item = table.item(selected[0].row(), 0)
        reply = QMessageBox.question(
            self, "Удалить запись?", "Запись будет удалена из проекта и его оценок.",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
        )
        if reply == QMessageBox.Yes:
            remove(item.data(Qt.UserRole))
            self.reload()

    def _add_alternative(self):
        dialog = FormDialog("Новая альтернатива", [("Название", "")], self)
        if dialog.exec() and (name := dialog.value("Название")):
            self.state.add_alternative(name)
            self.reload()

    def _add_expert(self):
        dialog = FormDialog("Новый эксперт", [("Имя", ""), ("E-mail", "")], self)
        if dialog.exec() and (name := dialog.value("Имя")):
            self.state.add_expert(name, dialog.value("E-mail"))
            self.reload()

    def _new_project(self):
        dialog = FormDialog(
            "Новый проект", [("Название", ""), ("Описание", "")], self,
        )
        if dialog.exec() and (name := dialog.value("Название")):
            self.state.add_project(name, description=dialog.value("Описание"))
