"""Переиспользуемые виджеты: карточки, метки, полосы, переключатель аккаунта.

Никакой бизнес-логики — только оформление и сигналы.
"""
from __future__ import annotations

from typing import Sequence

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QButtonGroup,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from ..core.models import Role
from .labels import ROLE_LABELS, ROLE_ORDER
from .theme import repolish


# --------------------------------------------------------------------- база


class Card(QFrame):
    """Карточка: необязательная шапка (38 px) и тело с отступами."""

    def __init__(self, title: str = "", subtitle: str = "", parent=None,
                 margins: tuple[int, int, int, int] = (13, 11, 13, 12),
                 spacing: int = 8):
        super().__init__(parent)
        self.setObjectName("Card")
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        self.title_label: QLabel | None = None
        self.header = None
        if title:
            head = QFrame()
            head.setObjectName("CardHeader")
            head.setFixedHeight(38)
            row = QHBoxLayout(head)
            row.setContentsMargins(13, 0, 13, 0)
            row.setSpacing(8)
            self.title_label = QLabel(title)
            self.title_label.setObjectName("CardTitle")
            row.addWidget(self.title_label)
            if subtitle:
                sub = QLabel(subtitle)
                sub.setObjectName("Tiny")
                row.addWidget(sub)
            row.addStretch(1)
            self.header = row
            outer.addWidget(head)

        body = QWidget()
        body.setObjectName("CardBody")
        self.v = QVBoxLayout(body)
        self.v.setContentsMargins(*margins)
        self.v.setSpacing(spacing)
        outer.addWidget(body, 1)

    def add(self, widget: QWidget, stretch: int = 0) -> QWidget:
        self.v.addWidget(widget, stretch)
        return widget

    def add_header_widget(self, widget: QWidget) -> QWidget:
        if self.header is not None:
            self.header.addWidget(widget)
        return widget


class StatCard(Card):
    def __init__(self, caption: str, value: str = "—", note: str = "", parent=None):
        super().__init__(parent=parent, margins=(12, 10, 12, 11), spacing=2)
        self.caption = QLabel(caption)
        self.caption.setObjectName("Kicker")
        self.value = QLabel(value)
        self.value.setObjectName("Value")
        self.note = QLabel(note)
        self.note.setObjectName("StatSub")
        self.v.addWidget(self.caption)
        self.v.addWidget(self.value)
        self.v.addWidget(self.note)

    def update(self, value: str, note: str | None = None) -> None:
        self.value.setText(value)
        if note is not None:
            self.note.setText(note)


class Tag(QLabel):
    """Компактная метка: kind = "", "ok", "warn", "bad", "acc"."""

    def __init__(self, text: str = "", kind: str = "", parent=None):
        super().__init__(text, parent)
        self.setObjectName("Tag")
        self.setAlignment(Qt.AlignCenter)
        self.setFixedHeight(20)
        self.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Fixed)
        self.set_kind(kind)

    def set_kind(self, kind: str) -> None:
        self.setProperty("kind", kind)
        repolish(self)


class Dot(QFrame):
    def __init__(self, tone: str = "", parent=None):
        super().__init__(parent)
        self.setObjectName("Dot")
        self.setFixedSize(6, 6)
        self.set_tone(tone)

    def set_tone(self, tone: str) -> None:
        self.setProperty("tone", tone)
        repolish(self)


class RankBadge(QLabel):
    def __init__(self, rank: int, first: bool = False, parent=None):
        super().__init__(str(rank), parent)
        self.setObjectName("RankBadge")
        self.setAlignment(Qt.AlignCenter)
        self.setFixedSize(20, 20)
        self.setProperty("tone", "first" if first else "")
        repolish(self)


class Rule(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("Rule")
        self.setFixedHeight(1)


class Brand(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        row = QHBoxLayout(self)
        row.setContentsMargins(4, 0, 4, 0)
        row.setSpacing(9)
        mark = QLabel("DR")
        mark.setObjectName("BrandMark")
        mark.setFixedSize(24, 24)
        mark.setAlignment(Qt.AlignCenter)
        row.addWidget(mark)
        titles = QVBoxLayout()
        titles.setSpacing(0)
        title = QLabel("DecisionRanking")
        title.setObjectName("BrandTitle")
        sub = QLabel("ранжирование · парные сравнения")
        sub.setObjectName("BrandSub")
        titles.addWidget(title)
        titles.addWidget(sub)
        row.addLayout(titles)
        row.addStretch(1)


class BarRow(QWidget):
    """Строка «подпись — полоса — значение»."""

    def __init__(self, label: str, value: float, maximum: float = 1.0,
                 width: int = 0, show_value: bool = True, integer: bool = False,
                 tone: str = "", height: int = 6, parent=None):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 2, 0, 2)
        layout.setSpacing(8)

        self._integer = integer
        self.label = QLabel(label)
        if width:
            self.label.setFixedWidth(width)
        else:
            self.label.setMinimumWidth(0)
        self.bar = QProgressBar()
        self.bar.setRange(0, 1000)
        self.bar.setTextVisible(False)
        self.bar.setFixedHeight(height)
        if tone:
            self.bar.setProperty("tone", tone)
        self.value = QLabel()
        self.value.setMinimumWidth(36)
        self.value.setAlignment(Qt.AlignRight | Qt.AlignVCenter)

        layout.addWidget(self.label, 1 if not width else 0)
        layout.addWidget(self.bar, 1)
        if show_value:
            layout.addWidget(self.value)
        else:
            self.value.hide()
        self.set_value(value, maximum)

    def set_value(self, value: float, maximum: float = 1.0) -> None:
        self.bar.setValue(int(round(1000 * value / maximum)) if maximum else 0)
        text = f"{value:.0f}" if self._integer else f"{value:.3f}".replace(".", ",")
        self.value.setText(text)


class ProgressBar(QProgressBar):
    def __init__(self, height: int = 6, tone: str = "", parent=None):
        super().__init__(parent)
        self.setRange(0, 1000)
        self.setTextVisible(False)
        self.setFixedHeight(height)
        if tone:
            self.setProperty("tone", tone)

    def set_fraction(self, fraction: float) -> None:
        self.setValue(int(round(1000 * max(0.0, min(1.0, fraction)))))


# --------------------------------------------------------------- аккаунты


class AccountSwitch(QWidget):
    """Три безымянных аккаунта: администратор, эксперт, аналитик."""

    role_selected = Signal(object)

    def __init__(self, current: Role = Role.ADMIN, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2)

        self.group = QButtonGroup(self)
        self.group.setExclusive(True)
        self.buttons: dict[Role, QPushButton] = {}
        for role in ROLE_ORDER:
            button = QPushButton(ROLE_LABELS[role])
            button.setObjectName("AccountButton")
            button.setCheckable(True)
            button.setCursor(Qt.PointingHandCursor)
            button.setProperty("account", role.value)
            button.clicked.connect(lambda _=False, r=role: self._pick(r))
            self.group.addButton(button)
            layout.addWidget(button)
            self.buttons[role] = button
        self.set_current(current)

    def _pick(self, role: Role) -> None:
        self.set_current(role)
        self.role_selected.emit(role)

    def set_current(self, role: Role) -> None:
        button = self.buttons.get(role)
        if button is not None and not button.isChecked():
            button.setChecked(True)


class RailFooter(QWidget):
    """Низ боковой панели: тема + аккаунты. Одинаков для всех ролей."""

    role_selected = Signal(object)
    theme_toggled = Signal()

    def __init__(self, current: Role, dark: bool = False, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(7)

        self.theme_button = QPushButton()
        self.theme_button.setProperty("role", "ghost")
        self.theme_button.setProperty("size", "small")
        self.theme_button.setCursor(Qt.PointingHandCursor)
        self.theme_button.setToolTip("Переключить светлую и тёмную тему")
        self.theme_button.clicked.connect(self.theme_toggled.emit)
        self.set_theme(dark)
        layout.addWidget(self.theme_button)

        layout.addWidget(Rule())

        caption = QLabel("АККАУНТ")
        caption.setObjectName("Kicker")
        layout.addWidget(caption)
        layout.addSpacing(1)

        self.accounts = AccountSwitch(current)
        self.accounts.role_selected.connect(self.role_selected.emit)
        layout.addWidget(self.accounts)

    def set_theme(self, dark: bool) -> None:
        self.theme_button.setText("☀  Светлая тема" if dark else "☾  Тёмная тема")

    def set_current(self, role: Role) -> None:
        self.accounts.set_current(role)


class ProjectRow(QPushButton):
    """Строка проекта в левой панели администратора."""

    def __init__(self, name: str, status: str, progress: str, active: bool,
                 parent=None):
        super().__init__(parent)
        self.setObjectName("ProjectRow")
        self.setCheckable(True)
        self.setChecked(active)
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedHeight(48)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(9, 5, 9, 5)
        layout.setSpacing(1)

        top = QHBoxLayout()
        top.setSpacing(6)
        top.addWidget(Dot("acc" if active else ""))
        title = QLabel(name)
        title.setStyleSheet("font-size:9pt; font-weight:600;" if active else "font-size:9pt;")
        top.addWidget(title, 1)
        counter = QLabel(progress)
        counter.setObjectName("Faint")
        top.addWidget(counter)
        layout.addLayout(top)

        bottom = QLabel(status)
        bottom.setObjectName("Tiny")
        bottom.setContentsMargins(12, 0, 0, 0)
        layout.addWidget(bottom)


# --------------------------------------------------------------------- утилиты


def scroll_area(widget: QWidget) -> QScrollArea:
    area = QScrollArea()
    area.setWidgetResizable(True)
    area.setFrameShape(QFrame.NoFrame)
    area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    area.setWidget(widget)
    return area


def clear_layout(layout) -> None:
    while layout.count():
        item = layout.takeAt(0)
        child_layout = item.layout()
        if child_layout is not None:
            clear_layout(child_layout)
            child_layout.deleteLater()
            continue
        widget = item.widget()
        if widget is not None:
            # Сразу убираем с экрана: deleteLater обработается позже, и без
            # этого старые строки успевают «мигнуть» поверх новых.
            widget.setParent(None)
            widget.deleteLater()


def vbox(widget: QWidget, margins=(0, 0, 0, 0), spacing: int = 8) -> QVBoxLayout:
    layout = QVBoxLayout(widget)
    layout.setContentsMargins(*margins)
    layout.setSpacing(spacing)
    return layout


def hbox(widget: QWidget, margins=(0, 0, 0, 0), spacing: int = 8) -> QHBoxLayout:
    layout = QHBoxLayout(widget)
    layout.setContentsMargins(*margins)
    layout.setSpacing(spacing)
    return layout


def small(button: QPushButton, role: str | None = None) -> QPushButton:
    button.setProperty("size", "small")
    if role:
        button.setProperty("role", role)
    return button


# ---------------------------------------------------------------------- формы


class FormDialog(QDialog):
    """Простой диалог формы: текстовые поля и выпадающие списки."""

    def __init__(self, title: str, fields: Sequence[tuple], parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setMinimumWidth(380)
        self._widgets: dict[str, QWidget] = {}

        form = QFormLayout()
        form.setContentsMargins(18, 18, 18, 8)
        form.setSpacing(10)

        for caption, kind, default in fields:
            if kind == "choice":
                widget = QComboBox()
                widget.addItems(list(default))
            else:
                widget = QLineEdit()
                widget.setText(str(default))
            self._widgets[caption] = widget
            form.addRow(caption, widget)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Ok).setText("Сохранить")
        buttons.button(QDialogButtonBox.Ok).setProperty("role", "primary")
        buttons.button(QDialogButtonBox.Cancel).setText("Отмена")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 14)
        layout.addLayout(form)
        layout.addWidget(buttons)

    def value(self, caption: str) -> str:
        widget = self._widgets[caption]
        if isinstance(widget, QComboBox):
            return widget.currentText()
        return widget.text().strip()
