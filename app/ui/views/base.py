"""Общая основа экранов D · Split: своя левая панель + рабочая область.

Каждый экран сам наполняет левую панель, а внизу ставит общий блок:
переключатель темы и три безымянных аккаунта.
"""
from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from ...core.models import Role
from ...services.state import AppState
from .. import theme
from ..widgets import Brand, RailFooter


class SplitPage(QWidget):
    role_requested = Signal(object)
    project_requested = Signal(int)
    theme_requested = Signal()
    save_requested = Signal()
    results_requested = Signal(bool)

    def __init__(self, state: AppState, parent=None):
        super().__init__(parent)
        self.state = state
        self.dirty = False
        self.role = Role.ADMIN
        self._dark = theme.is_dark()
        self.project_box: QComboBox | None = None
        self.footer: RailFooter | None = None

        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        self.rail = QFrame()
        self.rail.setObjectName("Rail")
        self.rail.setFixedWidth(274)
        self.rail_v = QVBoxLayout(self.rail)
        self.rail_v.setContentsMargins(17, 18, 17, 16)
        self.rail_v.setSpacing(6)

        self.main = QWidget()
        self.main.setObjectName("Workspace")
        self.main_v = QVBoxLayout(self.main)
        self.main_v.setContentsMargins(0, 0, 0, 0)
        self.main_v.setSpacing(0)

        root.addWidget(self.rail)
        root.addWidget(self.main, 1)

    # ------------------------------------------------------- элементы рельса

    def add_brand(self) -> None:
        self.rail_v.addWidget(Brand())
        self.rail_v.addSpacing(18)

    def rail_caption(self, text: str) -> QLabel:
        label = QLabel(text)
        label.setObjectName("Kicker")
        self.rail_v.addWidget(label)
        self.rail_v.addSpacing(4)
        return label

    def add_project_selector(self) -> None:
        caption = self.rail_caption("ПРОЕКТ")
        self.project_box = QComboBox()
        caption.setBuddy(self.project_box)
        self.project_box.currentIndexChanged.connect(self._project_picked)
        self.rail_v.addWidget(self.project_box)
        self.rail_v.addSpacing(12)
        self.sync_project_box()

    def sync_project_box(self) -> None:
        if self.project_box is None:
            return
        self.project_box.blockSignals(True)
        self.project_box.clear()
        for dataset in self.state.datasets:
            self.project_box.addItem(dataset.project.name)
        self.project_box.setCurrentIndex(self.state.index)
        self.project_box.blockSignals(False)

    def _project_picked(self, index: int) -> None:
        if index >= 0 and index != self.state.index:
            self.project_requested.emit(index)

    def finish_rail(self, role: Role) -> None:
        self.role = role
        self.rail_v.addStretch(1)
        self.footer = RailFooter(role, self._dark)
        self.footer.role_selected.connect(self.role_requested.emit)
        self.footer.theme_toggled.connect(self.theme_requested.emit)
        self.rail_v.addWidget(self.footer)

    # ------------------------------------------------------------- сервис

    def set_dark(self, dark: bool) -> None:
        self._dark = dark
        if self.footer is not None:
            self.footer.set_theme(dark)

    def set_active_role(self, role: Role) -> None:
        self.role = role
        if self.footer is not None:
            self.footer.set_current(role)

    def reload(self) -> None:  # переопределяется экранами
        self.dirty = False

    # -------------------------------------------------------- шапка экрана

    def make_topbar(self) -> tuple[QFrame, QHBoxLayout]:
        bar = QFrame()
        bar.setObjectName("TopBar")
        layout = QHBoxLayout(bar)
        layout.setContentsMargins(24, 14, 24, 14)
        layout.setSpacing(12)
        return bar, layout
