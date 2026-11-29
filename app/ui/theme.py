"""Палитры и стили интерфейса Qt."""
from dataclasses import dataclass
from pathlib import Path

from PySide6.QtCore import QSettings
from PySide6.QtGui import QColor, QFont, QPalette
from PySide6.QtWidgets import QApplication


@dataclass(frozen=True)
class Palette:
    background: str
    surface: str
    alternate: str
    ink: str
    muted: str
    border: str
    accent: str
    accent_hover: str
    accent_pressed: str
    accent_soft: str
    on_accent: str


LIGHT = Palette(
    background="#f1f4f9", surface="#ffffff", alternate="#f7f9fc",
    ink="#18243a", muted="#536179", border="#d3dbe9",
    accent="#334eb8", accent_hover="#2b3f9a", accent_pressed="#223177",
    accent_soft="#e8eeff", on_accent="#ffffff",
)

DARK = Palette(
    background="#17171c", surface="#212127", alternate="#272730",
    ink="#f2f0f7", muted="#bfbbcc", border="#42414d",
    accent="#c8b7fa", accent_hover="#dbd0fc", accent_pressed="#b5a0ed",
    accent_soft="#38314e", on_accent="#241936",
)

_mode = "light"
ICON_DIR = Path(__file__).resolve().parents[2] / "assets" / "material"


def palette() -> Palette:
    return DARK if is_dark() else LIGHT


def is_dark() -> bool:
    return _mode == "dark"


def load_mode() -> str:
    return "dark" if QSettings().value("theme", "light") == "dark" else "light"


def apply_theme(app: QApplication, mode_name: str) -> None:
    global _mode
    _mode = mode_name
    app.setStyle("Fusion")
    font = QFont("Segoe UI", 11)
    font.setFamilies(["Segoe UI", "Segoe UI Symbol"])
    app.setFont(font)
    app.setPalette(_qt_palette(palette()))
    app.setStyleSheet(_stylesheet(palette()))


def toggle(app: QApplication) -> None:
    mode = "light" if is_dark() else "dark"
    QSettings().setValue("theme", mode)
    apply_theme(app, mode)


def _qt_palette(p: Palette) -> QPalette:
    result = QPalette()
    for role, color in (
        (QPalette.Window, p.background), (QPalette.WindowText, p.ink),
        (QPalette.Base, p.surface), (QPalette.AlternateBase, p.alternate),
        (QPalette.Text, p.ink), (QPalette.Button, p.surface),
        (QPalette.ButtonText, p.ink), (QPalette.PlaceholderText, p.muted),
        (QPalette.Highlight, p.accent), (QPalette.HighlightedText, p.on_accent),
        (QPalette.ToolTipBase, p.surface), (QPalette.ToolTipText, p.ink),
    ):
        result.setColor(role, QColor(color))
    return result


def _stylesheet(p: Palette) -> str:
    icon_dir = ICON_DIR.as_posix()
    chevron = ICON_DIR.parent.joinpath("selector-chevron.svg").as_posix()
    control_face = p.accent_soft if p is LIGHT else "#a49ab9"
    return f"""
QMainWindow, QWidget#Root, QWidget#Workspace, QDialog {{
    background: {p.background};
}}
QFrame#Rail, QFrame#TopBar {{
    background: {p.surface};
}}
QFrame#Rail {{ border-right: 1px solid {p.border}; }}
QFrame#TopBar {{ border-bottom: 1px solid {p.border}; }}
QFrame#Card {{
    background: {p.surface};
    border: 1px solid {p.border};
    border-radius: 14px;
}}
QFrame#CardHeader {{ border-bottom: 1px solid {p.border}; }}
QFrame#Rule {{ background: {p.border}; border: none; }}

QLabel#BrandMark {{
    background: {p.accent};
    color: {p.on_accent};
    border-radius: 12px;
    font-size: 14pt;
    font-weight: 700;
}}
QLabel#BrandTitle {{ font-size: 13pt; font-weight: 700; }}
QLabel#PageTitle {{ font-size: 20pt; font-weight: 700; }}
QLabel#ResultLeader {{ font-size: 18pt; font-weight: 700; }}
QLabel#CardTitle {{ font-size: 13pt; font-weight: 600; }}
QLabel#Value {{ font-size: 22pt; font-weight: 700; color: {p.accent}; }}
QLabel#Kicker {{ font-size: 9.5pt; font-weight: 600; color: {p.muted}; }}
QLabel#BrandSub, QLabel#StatSub {{ font-size: 9.5pt; color: {p.muted}; }}
QLabel#Muted {{ color: {p.muted}; }}
QLabel#Hint {{
    color: {p.ink};
    background: {p.accent_soft};
    border-radius: 10px;
    padding: 11px 14px;
}}

QPushButton {{
    background: {p.surface};
    color: {p.ink};
    border: 1px solid {p.border};
    border-radius: 9px;
    min-height: 24px;
    padding: 7px 12px;
    font-weight: 600;
}}
QPushButton[role="primary"] {{
    background: {p.accent};
    color: {p.on_accent};
    border-color: {p.accent};
}}
QPushButton[role="ghost"], QPushButton#AccountButton {{
    background: transparent;
    border-color: transparent;
}}
QPushButton#AccountButton {{ text-align: left; padding-left: 12px; }}
QPushButton#AccountButton:checked {{
    background: {p.accent_soft};
    color: {p.accent};
}}
QPushButton:hover, QPushButton[role="ghost"]:hover, QPushButton#AccountButton:hover {{
    background: {p.accent_soft};
    border-color: {p.accent};
}}
QPushButton:pressed, QPushButton[role="ghost"]:pressed, QPushButton#AccountButton:pressed {{
    background: {p.border};
    border-color: {p.accent_pressed};
}}
QPushButton[role="primary"]:hover {{
    background: {p.accent_hover};
    border-color: {p.accent_hover};
}}
QPushButton[role="primary"]:pressed {{
    background: {p.accent_pressed};
    border-color: {p.accent_pressed};
}}
QPushButton:focus {{ border: 2px solid {p.accent}; padding: 6px 11px; }}
QPushButton[role="primary"]:focus {{ border: 2px solid {p.ink}; }}
QPushButton:disabled, QPushButton[role="primary"]:disabled {{
    background: {p.alternate};
    color: {p.muted};
    border-color: {p.border};
}}

QLineEdit, QSpinBox {{
    background: {p.surface};
    color: {p.ink};
    border: 1px solid {p.border};
    border-radius: 8px;
    padding: 6px 9px;
    min-height: 23px;
}}
QLineEdit:focus, QSpinBox:focus, QSpinBox:hover {{ border-color: {p.accent}; }}

QComboBox {{
    combobox-popup: 0;
    background: {p.alternate};
    color: {p.ink};
    border: 1px solid {p.border};
    border-radius: 10px;
    min-height: 26px;
    padding: 8px 34px 8px 12px;
}}
QComboBox:hover {{ background: {p.surface}; border-color: {p.accent}; }}
QComboBox:focus, QComboBox:on {{ border-color: {p.accent}; }}
QComboBox:disabled {{ color: {p.muted}; background: {p.surface}; }}
QComboBox QAbstractItemView {{
    background: {p.surface};
    border: 1px solid {p.border};
    border-radius: 10px;
    padding: 4px;
    color: {p.ink};
    selection-background-color: {p.accent_soft};
    selection-color: {p.ink};
    outline: none;
}}
QComboBox QAbstractItemView::item {{
    min-height: 24px;
    padding: 6px 9px;
    border-radius: 6px;
}}
QComboBox QAbstractItemView::item:hover {{ background: {p.alternate}; }}
QComboBox QAbstractItemView::item:selected {{
    background: {p.accent_soft};
    color: {p.ink};
}}
QComboBox::drop-down {{
    width: 36px;
    border: none;
    background: transparent;
}}
QComboBox::down-arrow {{
    image: url("{chevron}");
    width: 19px;
    height: 19px;
}}
QComboBox::down-arrow:disabled {{ image: none; }}
QSpinBox {{ margin: 2px 5px; padding: 2px 28px 2px 6px; }}
QSpinBox::up-button, QSpinBox::down-button {{
    subcontrol-origin: border;
    width: 24px;
    background: {control_face};
    border-left: 1px solid {p.border};
}}
QSpinBox::up-button {{ subcontrol-position: top right; border-top-right-radius: 7px; }}
QSpinBox::down-button {{ subcontrol-position: bottom right; border-bottom-right-radius: 7px; }}
QSpinBox::up-button:pressed, QSpinBox::down-button:pressed {{ background: {p.border}; }}
QSpinBox::up-arrow {{ image: url("{icon_dir}/arrow_upward.svg"); width: 12px; height: 12px; }}
QSpinBox::down-arrow {{ image: url("{icon_dir}/arrow_downward.svg"); width: 12px; height: 12px; }}

QTableWidget, QListWidget {{
    background: {p.surface};
    alternate-background-color: {p.alternate};
    border: none;
    gridline-color: {p.border};
    selection-background-color: {p.accent_soft};
    selection-color: {p.ink};
}}
QTableWidget::item {{ padding: 5px 8px; }}
QHeaderView::section {{
    background: {p.alternate};
    color: {p.muted};
    border: none;
    border-bottom: 1px solid {p.border};
    padding: 9px 8px;
    font-size: 10pt;
    font-weight: 600;
}}
QListWidget::item {{ padding: 10px 12px; border-radius: 8px; }}
QListWidget::item:hover, QTableWidget::item:hover {{ background: {p.alternate}; }}
QListWidget::item:selected, QTableWidget::item:selected {{
    background: {p.accent_soft};
    color: {p.ink};
}}

QTabWidget::pane {{ border: none; background: transparent; }}
QTabWidget::tab-bar {{ left: 24px; }}
QTabBar::tab {{
    background: {p.surface};
    color: {p.muted};
    padding: 10px 16px;
    margin: 6px 6px 0 0;
    border: 1px solid {p.border};
    border-radius: 9px;
    font-weight: 600;
}}
QTabBar::tab:hover {{ border-color: {p.accent}; color: {p.ink}; }}
QTabBar::tab:selected {{
    background: {p.accent_soft};
    border-color: {p.accent};
    color: {p.accent};
}}
QTabBar::tab:focus {{ border: 2px solid {p.accent}; padding: 9px 15px; }}

QScrollBar:vertical {{ width: 11px; background: {p.alternate}; }}
QScrollBar:horizontal {{ height: 11px; background: {p.alternate}; }}
QScrollBar::handle {{
    background: {p.border};
    border-radius: 5px;
    min-width: 25px;
    min-height: 25px;
}}
QScrollBar::handle:hover {{ background: {p.muted}; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}

QToolTip {{
    background: {p.surface};
    color: {p.ink};
    border: 1px solid {p.border};
    padding: 5px 7px;
}}
"""
