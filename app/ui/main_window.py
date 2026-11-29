"""Каркас: один QStackedWidget на три аккаунта, без авторизации.

Роль — это просто выбранный аккаунт. Она меняет только доступный экран.
"""
from __future__ import annotations

from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QMainWindow,
    QMessageBox,
    QStackedWidget,
    QTabWidget,
    QWidget,
)

from ..core.models import Role
from ..services import store
from ..services.state import AppState
from . import theme
from .views.admin import AdminPage
from .views.analyst import AnalystPage
from .views.expert import ExpertPage
from .views.lab3 import LabPage


class MainWindow(QMainWindow):
    def __init__(self, state: AppState, parent=None):
        super().__init__(parent)
        self.state = state
        self.role = Role.ADMIN

        self.setWindowTitle("DecisionRanking")
        self.resize(1320, 860)
        self.setMinimumSize(1120, 700)

        root = QWidget()
        root.setObjectName("Root")
        self.setCentralWidget(root)
        layout = QHBoxLayout(root)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.stack = QStackedWidget()
        sections = QTabWidget()
        sections.addTab(self.stack, "Экспертная оценка")
        self.lab = LabPage(state, self.save_data)
        sections.addTab(self.lab, "Многокритериальный выбор · ЛР № 3")
        sections.currentChanged.connect(lambda index: self.lab.refresh_structure() if index == 1 else None)
        layout.addWidget(sections)

        self.admin = AdminPage(state)
        self.expert = ExpertPage(state)
        self.analyst = AnalystPage(state)
        self.pages: dict[Role, QWidget] = {
            Role.ADMIN: self.admin,
            Role.EXPERT: self.expert,
            Role.ANALYST: self.analyst,
        }

        for page in self.pages.values():
            page.role_requested.connect(self.switch_role)
            page.project_requested.connect(self.switch_project)
            page.theme_requested.connect(self.toggle_theme)
            page.save_requested.connect(self.save_data)
            page.results_requested.connect(self.show_results)
            self.stack.addWidget(page)

        state.changed.connect(self._mark_dirty)
        state.project_changed.connect(self._project_changed)

        self.switch_role(Role.ADMIN, force=True)

    # ----------------------------------------------------------- навигация

    def switch_role(self, role: Role, force: bool = False) -> None:
        if not isinstance(role, Role):
            try:
                role = Role(str(role))
            except ValueError:
                return
        page = self.pages[role]
        self.role = role
        page.set_active_role(role)
        if page.dirty or force or self.stack.currentWidget() is not page:
            page.reload()
        self.stack.setCurrentWidget(page)

    def switch_project(self, index: int) -> None:
        self.state.select(index)

    def show_results(self) -> None:
        self.switch_role(Role.ANALYST, force=True)
        self.analyst.show_tab(0)

    # ------------------------------------------------------------- данные

    def save_data(self) -> None:
        try:
            store.save(store.DEFAULT_PATH, self.state.datasets)
        except OSError as exc:
            QMessageBox.warning(self, "Не удалось сохранить", str(exc))
            return
        QMessageBox.information(
            self, "Сохранено", f"Данные записаны в\n{store.DEFAULT_PATH}"
        )

    def _mark_dirty(self) -> None:
        for page in self.pages.values():
            page.dirty = True

    def _project_changed(self) -> None:
        for page in self.pages.values():
            page.reload()

    # --------------------------------------------------------------- тема

    def toggle_theme(self) -> None:
        app = QApplication.instance()
        theme.toggle(app)
        dark = theme.is_dark()
        for page in self.pages.values():
            page.set_dark(dark)
            page.reload()
