"""Карточки, кнопки, навигация по ролям и формы."""
from functools import lru_cache

from PySide6.QtCore import QEasingCurve, QPropertyAnimation, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (
    QButtonGroup, QDialog, QDialogButtonBox, QFormLayout, QFrame,
    QGraphicsOpacityEffect, QHBoxLayout, QLabel, QLineEdit, QPushButton,
    QStyle, QTabWidget, QVBoxLayout, QWidget,
)

from ..core.models import Role
from . import theme

ROLE_BUTTONS = {
    Role.ADMIN: ("Администратор", "settings"),
    Role.EXPERT: ("Эксперт", "person"),
    Role.ANALYST: ("Аналитик", "bar_chart"),
}


class Card(QFrame):
    def __init__(self, title="", margins=(16, 14, 16, 16)):
        super().__init__()
        self.setObjectName("Card")
        outer = vbox(self, spacing=0)
        if title:
            header = QFrame()
            header.setObjectName("CardHeader")
            row = QHBoxLayout(header)
            row.setContentsMargins(16, 10, 16, 10)
            label = QLabel(title)
            label.setObjectName("CardTitle")
            row.addWidget(label)
            outer.addWidget(header)
        contents = QWidget()
        self.v = vbox(contents, margins)
        outer.addWidget(contents, 1)

    def add(self, widget, stretch=0):
        self.v.addWidget(widget, stretch)


class StatCard(Card):
    def __init__(self, caption):
        super().__init__()
        heading = QLabel(caption)
        heading.setObjectName("CardTitle")
        self.value = QLabel()
        self.value.setObjectName("Value")
        self.note = QLabel()
        self.note.setObjectName("StatSub")
        for widget in (heading, self.value, self.note):
            self.add(widget)

    def set_value(self, value, note):
        self.value.setText(value)
        self.note.setText(note)


class Brand(QWidget):
    def __init__(self):
        super().__init__()
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(12)
        mark = QLabel("DR")
        mark.setObjectName("BrandMark")
        mark.setFixedSize(48, 48)
        mark.setAlignment(Qt.AlignCenter)
        row.addWidget(mark)
        titles = QVBoxLayout()
        titles.setSpacing(0)
        title = QLabel("DecisionRanking")
        title.setObjectName("BrandTitle")
        subtitle = QLabel("Экспертное ранжирование")
        subtitle.setObjectName("BrandSub")
        titles.addWidget(title)
        titles.addWidget(subtitle)
        row.addLayout(titles, 1)


class RailFooter(QWidget):
    role_selected = Signal(object)
    theme_toggled = Signal()

    def __init__(self, current, dark):
        super().__init__()
        layout = vbox(self, spacing=8)
        self.theme_button = button("", role="ghost")
        self.theme_button.clicked.connect(self.theme_toggled.emit)
        self.set_theme(dark)
        layout.addWidget(self.theme_button)

        rule = QFrame()
        rule.setObjectName("Rule")
        rule.setFixedHeight(1)
        layout.addWidget(rule)
        caption = QLabel("РОЛЬ")
        caption.setObjectName("Kicker")
        layout.addWidget(caption)

        self.group = QButtonGroup(self)
        self.buttons = {}
        for role, (label, icon) in ROLE_BUTTONS.items():
            account = button(label, icon)
            account.setObjectName("AccountButton")
            account.setCheckable(True)
            account.clicked.connect(lambda checked=False, selected=role: self.role_selected.emit(selected))
            self.group.addButton(account)
            self.buttons[role] = account
            layout.addWidget(account)
        self.set_current(current)

    def set_theme(self, dark):
        self.theme_button.setText("Светлая тема" if dark else "Тёмная тема")
        _set_button_icon(self.theme_button, "light_mode" if dark else "dark_mode")

    def set_current(self, role):
        self.buttons[role].setChecked(True)


class AnimatedTabs(QTabWidget):
    def __init__(self):
        super().__init__()
        self.currentChanged.connect(self._animate_selection)

    def _animate_selection(self, _index):
        widget = self.currentWidget()
        if widget is not None:
            fade_in(widget)


def fade_in(widget):
    if not widget.isVisible() or not widget.style().styleHint(QStyle.SH_Widget_Animate):
        return
    # Вложенные эффекты прозрачности могут рисовать один и тот же холст Qt.
    parent = widget
    while parent is not None:
        if parent.graphicsEffect() is not None:
            return
        parent = parent.parentWidget()
    if widget.findChildren(QGraphicsOpacityEffect):
        return

    effect = QGraphicsOpacityEffect(widget)
    effect.setOpacity(0.78)
    widget.setGraphicsEffect(effect)
    animation = QPropertyAnimation(effect, b"opacity", widget)
    animation.setDuration(170)
    animation.setStartValue(0.78)
    animation.setEndValue(1.0)
    animation.setEasingCurve(QEasingCurve.OutCubic)

    def finish():
        widget.setGraphicsEffect(None)
        animation.deleteLater()

    animation.finished.connect(finish)
    animation.start()


def button(label, icon=None, role=None):
    control = QPushButton(label)
    control.setCursor(Qt.PointingHandCursor)
    if role:
        control.setProperty("role", role)
    if icon:
        _set_button_icon(control, icon)
    return control


def refresh_icons(root):
    for control in root.findChildren(QPushButton):
        if name := control.property("materialIcon"):
            _set_button_icon(control, name)


def _set_button_icon(control, name):
    control.setProperty("materialIcon", name)
    colors = theme.palette()
    foreground = colors.on_accent if control.property("role") == "primary" else colors.ink
    control.setIcon(_material_icon(name, foreground, colors.muted))
    control.setIconSize(QSize(22, 22))


@lru_cache
def _material_icon(name, foreground, muted):
    renderer = QSvgRenderer(str(theme.ICON_DIR / f"{name}.svg"))
    icon = QIcon()
    for mode, color in ((QIcon.Normal, foreground), (QIcon.Disabled, muted)):
        pixmap = QPixmap(48, 48)
        pixmap.setDevicePixelRatio(2)
        pixmap.fill(Qt.transparent)
        painter = QPainter(pixmap)
        bounds = QRectF(0, 0, 24, 24)
        renderer.render(painter, bounds)
        # Меняем цвет SVG по палитре, сохраняя его прозрачность.
        painter.setCompositionMode(QPainter.CompositionMode_SourceIn)
        painter.fillRect(bounds, QColor(color))
        painter.end()
        icon.addPixmap(pixmap, mode)
    return icon


def vbox(widget, margins=(0, 0, 0, 0), spacing=10):
    layout = QVBoxLayout(widget)
    layout.setContentsMargins(*margins)
    layout.setSpacing(spacing)
    return layout


class FormDialog(QDialog):
    def __init__(self, title, fields, parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setMinimumWidth(430)
        self.fields = {}
        layout = vbox(self, (22, 22, 22, 22), 16)
        form = QFormLayout()
        form.setSpacing(12)
        for caption, default in fields:
            field = QLineEdit(default)
            self.fields[caption] = field
            form.addRow(caption, field)
        layout.addLayout(form)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Ok).setText("Сохранить")
        buttons.button(QDialogButtonBox.Ok).setProperty("role", "primary")
        buttons.button(QDialogButtonBox.Cancel).setText("Отмена")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def value(self, caption):
        return self.fields[caption].text().strip()
