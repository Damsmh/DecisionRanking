"""Визуальные токены, светлая и тёмная темы.

Все цвета живут здесь. Виджеты не задают цвета вручную — они помечают себя
objectName/свойствами, а QSS ниже раскрашивает их по текущей палитре.
Поэтому переключение темы не требует правок в экранах.
"""
from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import QSettings
from PySide6.QtGui import QColor, QFont, QPalette
from PySide6.QtWidgets import QApplication, QWidget


@dataclass(frozen=True)
class Palette:
    name: str
    bg: str
    surface: str
    surface_2: str
    surface_3: str
    ink: str
    ink_2: str
    muted: str
    faint: str
    line: str
    line_2: str
    accent: str
    accent_hover: str
    accent_soft: str
    on_accent: str
    ok: str
    ok_bg: str
    ok_fg: str
    warn: str
    warn_bg: str
    warn_fg: str
    bad: str
    bad_bg: str
    bad_fg: str
    bar_track: str
    scroll: str
    mx_hi: str
    mx_hi_border: str
    mx_diag: str
    mx_low: str


LIGHT = Palette(
    name="light",
    bg="#f7f7f7",
    surface="#ffffff",
    surface_2="#f9f9f9",
    surface_3="#eeeeee",
    ink="#202020",
    ink_2="#454545",
    muted="#626262",
    faint="#6c6c6c",
    line="#dddddd",
    line_2="#e8e8e8",
    accent="#a84d32",
    accent_hover="#783c2c",
    accent_soft="#f9efeb",
    on_accent="#ffffff",
    ok="#15803d",
    ok_bg="#e8f2ea",
    ok_fg="#146c35",
    warn="#b45309",
    warn_bg="#fbf0e2",
    warn_fg="#8a4d0a",
    bad="#b91c1c",
    bad_bg="#fbeaea",
    bad_fg="#a32626",
    bar_track="#e8e8e8",
    scroll="#cccccc",
    mx_hi="#ffffff",
    mx_hi_border="#d0d0d0",
    mx_diag="#e8e8e8",
    mx_low="#737373",
)

DARK = Palette(
    name="dark",
    bg="#212121",
    surface="#292929",
    surface_2="#303030",
    surface_3="#383838",
    ink="#eeeeee",
    ink_2="#d4d4d4",
    muted="#b5b5b5",
    faint="#a8a8a8",
    line="#474747",
    line_2="#393939",
    accent="#e39c83",
    accent_hover="#f0ae96",
    accent_soft="#3e302c",
    on_accent="#201713",
    ok="#59c07d",
    ok_bg="#17301f",
    ok_fg="#7fd79b",
    warn="#d3a05c",
    warn_bg="#332719",
    warn_fg="#e0b579",
    bad="#d97f7f",
    bad_bg="#351d1d",
    bad_fg="#e79a9a",
    bar_track="#3d3d3d",
    scroll="#555555",
    mx_hi="#303030",
    mx_hi_border="#525252",
    mx_diag="#282828",
    mx_low="#a0a0a0",
)

FONT_FAMILY = "Segoe UI"
BASE_SIZE = 9

_mode = "light"


def palette() -> Palette:
    return DARK if _mode == "dark" else LIGHT


def mode() -> str:
    return _mode


def is_dark() -> bool:
    return _mode == "dark"


def load_mode() -> str:
    value = QSettings().value("theme", "light")
    return "dark" if str(value) == "dark" else "light"


def apply_theme(app: QApplication, mode_name: str | None = None) -> None:
    global _mode
    if mode_name is not None:
        _mode = "dark" if mode_name == "dark" else "light"
    app.setStyle("Fusion")
    font = QFont(FONT_FAMILY, BASE_SIZE)
    font.setHintingPreference(QFont.PreferFullHinting)
    app.setFont(font)
    app.setPalette(_palette(palette()))
    app.setStyleSheet(build_qss(palette()))


def set_mode(app: QApplication, mode_name: str) -> None:
    global _mode
    _mode = "dark" if mode_name == "dark" else "light"
    QSettings().setValue("theme", _mode)
    apply_theme(app, _mode)


def toggle(app: QApplication) -> str:
    set_mode(app, "light" if _mode == "dark" else "dark")
    return _mode


def c(widget: QWidget, attr: str = "background") -> QColor:
    """Цвет текущей палитры для точечной раскраски (например, ячеек матрицы)."""
    return QColor(getattr(palette(), attr))


def repolish(widget: QWidget) -> None:
    widget.style().unpolish(widget)
    widget.style().polish(widget)
    widget.update()


def _palette(p: Palette) -> QPalette:
    pal = QPalette()
    pal.setColor(QPalette.Window, QColor(p.bg))
    pal.setColor(QPalette.WindowText, QColor(p.ink))
    pal.setColor(QPalette.Base, QColor(p.surface))
    pal.setColor(QPalette.AlternateBase, QColor(p.surface_2))
    pal.setColor(QPalette.Text, QColor(p.ink))
    pal.setColor(QPalette.Button, QColor(p.surface))
    pal.setColor(QPalette.ButtonText, QColor(p.ink_2))
    pal.setColor(QPalette.PlaceholderText, QColor(p.muted))
    pal.setColor(QPalette.Highlight, QColor(p.accent))
    pal.setColor(QPalette.HighlightedText, QColor(p.on_accent))
    pal.setColor(QPalette.ToolTipBase, QColor(p.surface))
    pal.setColor(QPalette.ToolTipText, QColor(p.ink))
    return pal


def build_qss(p: Palette) -> str:
    return f"""
QWidget {{
    color: {p.ink};
}}
QMainWindow, QWidget#Root {{
    background: {p.bg};
}}
QDialog {{
    background: {p.bg};
}}
QFrame#Rail {{
    background: {p.surface};
    border-right: 1px solid {p.line};
}}
QFrame#TopBar {{
    background: {p.surface};
    border-bottom: 1px solid {p.line};
}}
QFrame#Card {{
    background: {p.surface};
    border: 1px solid {p.line};
    border-radius: 8px;
}}
QFrame#CardHeader {{
    background: transparent;
    border-bottom: 1px solid {p.line_2};
}}
QFrame#Rule {{
    background: {p.line_2};
    max-height: 1px;
    border: none;
}}
QFrame#RailCard {{
    background: {p.surface_3};
    border: none;
    border-radius: 6px;
}}

QLabel#BrandMark {{
    background: {p.accent};
    color: {p.on_accent};
    border-radius: 6px;
    font-weight: 700;
    font-size: 9pt;
}}
QLabel#BrandTitle {{ font-weight: 600; font-size: 9.5pt; }}
QLabel#BrandSub {{ color: {p.muted}; font-size: 8pt; }}
QLabel#PageTitle {{ font-size: 11pt; font-weight: 600; }}
QLabel#CardTitle {{ font-weight: 600; font-size: 9pt; }}
QLabel#Muted {{ color: {p.muted}; }}
QLabel#Tiny {{ color: {p.muted}; font-size: 8pt; }}
QLabel#Faint {{ color: {p.faint}; font-size: 8pt; }}
QLabel#Value {{ font-size: 15pt; font-weight: 600; }}
QLabel#Kicker {{ color: {p.faint}; font-size: 7.5pt; font-weight: 600; }}
QLabel#WarnText {{ color: {p.warn}; }}
QLabel#OkText {{ color: {p.ok}; }}
QLabel#Hint {{
    color: {p.ink_2};
    background: {p.surface_2};
    border: 1px solid {p.line_2};
    border-radius: 6px;
    padding: 7px 9px;
}}
QLabel#Tag {{
    background: {p.surface_3};
    color: {p.ink_2};
    border-radius: 4px;
    padding: 1px 6px;
    font-size: 8pt;
    font-weight: 600;
}}
QLabel#Tag[kind="ok"] {{ background: {p.ok_bg}; color: {p.ok_fg}; }}
QLabel#Tag[kind="warn"] {{ background: {p.warn_bg}; color: {p.warn_fg}; }}
QLabel#Tag[kind="bad"] {{ background: {p.bad_bg}; color: {p.bad_fg}; }}
QLabel#Tag[kind="acc"] {{ background: {p.accent_soft}; color: {p.accent}; }}

QLabel#RankBadge {{
    background: {p.surface_3};
    color: {p.ink_2};
    border-radius: 10px;
    font-size: 8pt;
    font-weight: 600;
}}
QLabel#RankBadge[tone="first"] {{
    background: {p.accent};
    color: {p.on_accent};
}}

QFrame#Dot {{
    background: {p.faint};
    border-radius: 3px;
}}
QFrame#Dot[tone="ok"] {{ background: {p.ok}; }}
QFrame#Dot[tone="warn"] {{ background: {p.warn}; }}
QFrame#Dot[tone="bad"] {{ background: {p.bad}; }}
QFrame#Dot[tone="acc"] {{ background: {p.accent}; }}

QPushButton {{
    background: {p.surface};
    border: 1px solid {p.line};
    border-radius: 6px;
    padding: 5px 10px;
    color: {p.ink_2};
    font-size: 9pt;
}}
QPushButton:hover {{ background: {p.surface_2}; }}
QPushButton:pressed {{ background: {p.surface_3}; }}
QPushButton[role="primary"] {{
    background: {p.accent};
    border: 1px solid {p.accent};
    color: {p.on_accent};
    font-weight: 600;
}}
QPushButton[role="primary"]:hover {{ background: {p.accent_hover}; border-color: {p.accent_hover}; }}
QPushButton[role="primary"]:disabled {{ background: {p.surface_3}; border-color: {p.line}; color: {p.muted}; }}
QPushButton[role="ghost"] {{
    background: transparent;
    border-color: transparent;
    color: {p.ink_2};
}}
QPushButton[role="ghost"]:hover {{ background: {p.surface_3}; }}
QPushButton[size="small"] {{
    padding: 3px 8px;
    font-size: 8.5pt;
}}
QPushButton#AccountButton {{
    text-align: left;
    padding: 6px 9px;
    border: 1px solid transparent;
    background: transparent;
    color: {p.ink_2};
    border-radius: 6px;
}}
QPushButton#AccountButton:hover {{ background: {p.surface_2}; }}
QPushButton#AccountButton:checked {{
    background: {p.accent_soft};
    border-color: {p.accent_soft};
    color: {p.accent};
    font-weight: 600;
}}
QPushButton#Scale {{
    padding: 0;
    min-width: 28px;
    min-height: 26px;
    font-size: 8.5pt;
}}
QPushButton#Scale:checked {{
    background: {p.accent};
    border-color: {p.accent};
    color: {p.on_accent};
    font-weight: 600;
}}
QPushButton#ProjectRow {{
    text-align: left;
    padding: 8px 9px;
    border: 1px solid transparent;
    background: transparent;
    border-radius: 7px;
}}
QPushButton#ProjectRow:hover {{ background: {p.surface_2}; }}
QPushButton#ProjectRow:checked {{
    background: {p.accent_soft};
    border-color: {p.accent_soft};
}}

QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox {{
    background: {p.surface};
    border: 1px solid {p.line};
    border-radius: 6px;
    padding: 4px 8px;
    color: {p.ink};
    selection-background-color: {p.accent};
    selection-color: {p.on_accent};
    min-height: 20px;
}}
QLineEdit:focus, QComboBox:focus {{ border-color: {p.accent}; }}
QComboBox::drop-down {{ border: none; width: 18px; }}
QComboBox QAbstractItemView {{
    background: {p.surface};
    border: 1px solid {p.line};
    selection-background-color: {p.accent_soft};
    selection-color: {p.accent};
    outline: none;
}}
QLineEdit#RailSearch {{ background: {p.surface_2}; }}

QTableWidget, QTableView {{
    background: {p.surface};
    border: none;
    gridline-color: {p.line_2};
    selection-background-color: {p.accent_soft};
    selection-color: {p.ink};
    outline: none;
}}
QTableWidget::item {{ padding: 4px 6px; }}
QHeaderView::section {{
    background: {p.surface_2};
    color: {p.muted};
    border: none;
    border-bottom: 1px solid {p.line};
    padding: 6px 8px;
    font-size: 7.5pt;
    font-weight: 600;
}}
QTableCornerButton::section {{ background: {p.surface_2}; border: none; }}

QTabWidget::pane {{ border: none; background: transparent; }}
QTabBar {{ background: transparent; }}
QTabBar::tab {{
    background: transparent;
    color: {p.muted};
    padding: 7px 10px;
    border: none;
    border-bottom: 2px solid transparent;
    font-size: 8.5pt;
}}
QTabBar::tab:hover {{ color: {p.ink_2}; }}
QTabBar::tab:selected {{
    color: {p.ink};
    font-weight: 600;
    border-bottom: 2px solid {p.accent};
}}

QProgressBar {{
    background: {p.bar_track};
    border: none;
    border-radius: 3px;
    text-align: center;
    color: transparent;
}}
QProgressBar::chunk {{ background: {p.accent}; border-radius: 3px; }}
QProgressBar[tone="warn"]::chunk {{ background: {p.warn}; }}

QListWidget {{
    background: {p.surface};
    border: none;
    outline: none;
}}
QListWidget::item {{
    padding: 7px 9px;
    border-radius: 6px;
    color: {p.ink_2};
}}
QListWidget::item:selected {{
    background: {p.accent_soft};
    color: {p.accent};
}}

QScrollArea {{ border: none; background: transparent; }}
QScrollArea > QWidget > QWidget {{ background: transparent; }}
QScrollBar:vertical {{ background: transparent; width: 10px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: {p.scroll}; border-radius: 5px; min-height: 24px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; }}
QScrollBar:horizontal {{ background: transparent; height: 10px; margin: 2px; }}
QScrollBar::handle:horizontal {{ background: {p.scroll}; border-radius: 5px; min-width: 24px; }}

QToolTip {{
    background: {p.surface};
    color: {p.ink};
    border: 1px solid {p.line};
    padding: 4px 6px;
}}
"""
