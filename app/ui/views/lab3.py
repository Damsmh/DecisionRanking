"""Исходные данные и результаты многокритериального выбора."""
from math import isfinite

from PySide6.QtCore import QSignalBlocker, Qt
from PySide6.QtWidgets import (
    QAbstractItemView, QComboBox, QHBoxLayout, QLabel, QPushButton,
    QTableWidget, QTableWidgetItem, QTabWidget, QVBoxLayout, QWidget,
)

from ...core.lab3 import LabMethod
from ...core.models import Direction


class LabPage(QWidget):
    def __init__(self, state, save_project):
        super().__init__()
        self.state = state
        layout = QVBoxLayout(self)
        toolbar = QHBoxLayout()
        toolbar.addWidget(QLabel("Проект"))
        self.projects = QComboBox()
        self.projects.currentIndexChanged.connect(state.select)
        toolbar.addWidget(self.projects, 1)
        save = QPushButton("Сохранить проект")
        save.clicked.connect(lambda: self._save(save_project))
        toolbar.addWidget(save)
        layout.addLayout(toolbar)
        self.tabs = QTabWidget()
        layout.addWidget(self.tabs, 1)
        self.scores = QTableWidget()
        self.scores.cellChanged.connect(self._score_changed)
        self.tabs.addTab(self.scores, "Оценки")

        inputs = QWidget()
        form = QVBoxLayout(inputs)
        self.weights = QComboBox()
        self.weights.addItem("Простое ранжирование", "rank")
        self.weights.addItem("Пропорциональный метод", "proportional")
        form.addWidget(QLabel("Метод определения весов"))
        form.addWidget(self.weights)
        self.criteria = QTableWidget()
        form.addWidget(self.criteria)
        self.tabs.addTab(inputs, "Критерии и уступки")

        results = QWidget()
        results_layout = QVBoxLayout(results)
        actions = QHBoxLayout()
        self.method = QComboBox()
        for method in LabMethod:
            self.method.addItem(method.value, method.value)
        self.method.currentIndexChanged.connect(self._clear_result)
        actions.addWidget(self.method, 1)
        run = QPushButton("Рассчитать")
        run.setProperty("role", "primary")
        run.clicked.connect(self._calculate)
        actions.addWidget(run)
        results_layout.addLayout(actions)
        self.result = QTableWidget()
        self.result.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.result.verticalHeader().hide()
        results_layout.addWidget(self.result)
        self.tabs.addTab(results, "Результаты")
        self.status = QLabel()
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.criteria.cellChanged.connect(self._clear_result)
        self.weights.currentIndexChanged.connect(self._clear_result)
        state.project_changed.connect(self.reload)
        self.reload()

    def refresh_structure(self):
        if self._structure != self._project_structure():
            self.reload()

    def _project_structure(self):
        project = self.state.project
        return (
            project.id, tuple(project.criteria),
            tuple((a.id, a.name) for a in project.alternatives),
        )

    def reload(self):
        project, data = self.state.project, self.state.dataset
        self._structure = self._project_structure()
        with QSignalBlocker(self.projects), QSignalBlocker(self.scores):
            self.projects.clear()
            self.projects.addItems([ds.project.name for ds in self.state.datasets])
            self.projects.setCurrentIndex(self.state.index)
            self.scores.setRowCount(len(project.alternatives))
            self.scores.setColumnCount(len(project.criteria))
            self.scores.setVerticalHeaderLabels([a.name for a in project.alternatives])
            self.scores.setHorizontalHeaderLabels([_criterion_name(c) for c in project.criteria])
            for row, alternative in enumerate(project.alternatives):
                for col, criterion in enumerate(project.criteria):
                    value = data.scores.get(alternative.id, {}).get(criterion.id)
                    self.scores.setItem(row, col, _item(value))
            self.scores.resizeColumnsToContents()
        self.criteria.setRowCount(len(project.criteria))
        self.criteria.setColumnCount(4)
        self.criteria.setHorizontalHeaderLabels(
            ["Критерий", "Место по важности", "Коэффициент важности", "Допустимая уступка"]
        )
        self.criteria.verticalHeader().hide()
        order = list(dict.fromkeys(data.priorities + [c.id for c in project.criteria]))
        for row, criterion in enumerate(project.criteria):
            values = (_criterion_name(criterion), order.index(criterion.id) + 1,
                      data.importance.get(criterion.id), data.concessions.get(criterion.id))
            for col, value in enumerate(values):
                item = _item(value)
                if col == 0:
                    item.setFlags(item.flags() & ~Qt.ItemIsEditable)
                self.criteria.setItem(row, col, item)
        self.criteria.resizeColumnsToContents()
        self.weights.setCurrentIndex(max(0, self.weights.findData(data.weight_method)))
        self._clear_result()

    def _score_changed(self, row, col):
        project = self.state.project
        alternative, criterion = project.alternatives[row], project.criteria[col]
        item = self.scores.item(row, col)
        try:
            value = _number(item.text())
        except ValueError:
            old = self.state.dataset.scores.get(alternative.id, {}).get(criterion.id)
            with QSignalBlocker(self.scores):
                item.setText("" if old is None else str(old))
            self.status.setText("Введите конечное число или оставьте ячейку пустой.")
            return
        self.state.set_score(alternative.id, criterion.id, value)
        self._clear_result()

    def _save_preferences(self):
        priorities, importance, concessions = {}, {}, {}
        criteria = self.state.project.criteria
        for row, criterion in enumerate(criteria):
            rank = int(self.criteria.item(row, 1).text())
            if not 1 <= rank <= len(criteria) or rank in priorities:
                raise ValueError("Укажите уникальные места критериев от 1 до их общего числа.")
            priorities[rank] = criterion.id
            for col, target in ((2, importance), (3, concessions)):
                value = _number(self.criteria.item(row, col).text())
                if value is None:
                    continue
                if (col == 2 and value <= 0) or (col == 3 and value < 0):
                    raise ValueError("Коэффициенты должны быть положительными, уступки — неотрицательными.")
                target[criterion.id] = value
        order = [priorities[i] for i in sorted(priorities)]
        self.state.set_lab_preferences(order, importance, concessions, self.weights.currentData())

    def _save(self, save_project):
        try:
            self._save_preferences()
        except ValueError as exc:
            self.status.setText(str(exc))
            return
        save_project()

    def _clear_result(self, *_args):
        self.result.setRowCount(0)
        self.result.setColumnCount(0)
        self.status.clear()

    def _calculate(self):
        self._clear_result()
        try:
            method = LabMethod(self.method.currentData())
            if method is not LabMethod.PARETO:
                self._save_preferences()
            result = self.state.lab_result(method)
        except (ValueError, NotImplementedError) as exc:
            self.status.setText(str(exc))
            return
        self.result.setColumnCount(len(result.headers))
        self.result.setHorizontalHeaderLabels(result.headers)
        self.result.setRowCount(len(result.rows))
        for row, values in enumerate(result.rows):
            for col, value in enumerate(values):
                self.result.setItem(row, col, _item(value))
        self.result.resizeColumnsToContents()


def _item(value):
    return QTableWidgetItem("" if value is None else str(value))


def _number(text):
    if not text.strip():
        return None
    value = float(text.replace(",", "."))
    if not isfinite(value):
        raise ValueError("Введите конечное число.")
    return value


def _criterion_name(criterion):
    direction = "↑" if criterion.direction == Direction.MAXIMIZE else "↓"
    return f"{criterion.name} {direction}"
