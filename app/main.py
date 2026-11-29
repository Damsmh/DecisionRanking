"""Точка входа приложения экспертного ранжирования."""
from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from .services.state import AppState
from .services.store import load_or_default
from .ui import theme
from .ui.main_window import MainWindow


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
    state = AppState(datasets)
    window = MainWindow(state)
    window.show()
    if smoke_test:
        app.processEvents()
        window.close()
        return 0
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
