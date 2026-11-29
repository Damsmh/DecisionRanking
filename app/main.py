"""Точка входа приложения.

Запуск из корня проекта:
    .\\.venv\\Scripts\\python.exe -m app.main

Математический модуль подключается здесь одной строкой. Пока используется
временная демо-реализация, чтобы интерфейс можно было проверять. Модуль
товарища подставляется вместо неё без изменений в UI:

    from .core.your_module import YourEngine
    state = AppState(datasets, YourEngine())
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from .core.reference import ReferenceAHP
from .core.template import TemplateEngine
from .services.state import AppState
from .services.store import load_or_default
from .ui import theme
from .ui.main_window import MainWindow


def build_engine():
    """DR_ENGINE=template запускает приложение с пустым шаблоном математики."""
    if os.environ.get("DR_ENGINE") == "template":
        return TemplateEngine()
    return ReferenceAHP()  # временная демонстрационная реализация


def main(*, smoke_test: bool = False) -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("DecisionRanking")
    app.setOrganizationName("MAI")
    assets = Path(__file__).resolve().parents[1] / "assets"
    icon = assets / ("decision-ranking.ico" if getattr(sys, "frozen", False)
                     else "decision-ranking.svg")
    app.setWindowIcon(QIcon(str(icon)))
    theme.apply_theme(app, theme.load_mode())

    datasets = load_or_default()
    state = AppState(datasets, build_engine())
    window = MainWindow(state)
    window.show()
    if smoke_test:
        app.processEvents()
        window.close()
        return 0
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
