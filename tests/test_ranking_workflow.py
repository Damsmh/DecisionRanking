"""Проверка переходов между тремя ролями в реальных Qt-виджетах."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication, QLabel, QPushButton, QTabWidget

from app.core.models import Role
from app.services import store
from app.services.state import AppState
from app.ui.main_window import MainWindow


class RankingWorkflowTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_admin_expert_and_analyst(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "projects.json"
            state = AppState(store.load_or_default(path))
            window = MainWindow(state)
            self.addCleanup(window.close)

            self.assertEqual(window.role, Role.ADMIN)
            self.assertFalse(window.admin.open_expert.isEnabled())
            self.assertEqual([tab.count() for tab in window.findChildren(QTabWidget)], [2, 2])
            with patch("app.ui.views.admin.FormDialog") as dialog:
                dialog.return_value.exec.return_value = True
                for name in ("A", "B", "C"):
                    dialog.return_value.value.return_value = name
                    self._button(window.admin, "Добавить альтернативу").click()
                for name in ("Первый", "Второй"):
                    dialog.return_value.value.side_effect = [name, ""]
                    self._button(window.admin, "Добавить эксперта").click()
            a, b, c = [item.id for item in state.project.alternatives]
            first, second = [expert.id for expert in state.project.experts]
            self.assertEqual(window.admin.alternatives.rowCount(), 3)
            self.assertEqual(window.admin.experts.rowCount(), 2)

            window.admin.open_expert.click()
            expert = window.expert
            self.assertEqual(window.role, Role.EXPERT)
            expert.strict.input.down.click()
            expert.strict.confirm.click()
            self.assertEqual(state.dataset.rankings[first], [b, a, c])

            self._check_placeholder(expert.method_tabs)
            expert.method_tabs.setCurrentWidget(expert.strict)
            expert.experts.setCurrentIndex(1)
            expert.strict.confirm.click()
            expert.strict.results.click()
            analyst = window.analyst
            self.assertEqual(window.role, Role.ANALYST)
            self.assertIs(analyst.method_tabs.currentWidget(), analyst.strict)
            self.assertIn("0,750", analyst.strict.status.text())
            self._check_placeholder(analyst.method_tabs)

            analyst.footer.buttons[Role.ADMIN].click()
            self.assertEqual(window.admin.experts.item(0, 1).text(), "Принята")
            with patch.object(store, "DEFAULT_PATH", path), patch(
                "app.ui.main_window.QMessageBox.information"
            ):
                self._button(window.admin, "Сохранить проект").click()
            saved = store.load(path)[0]
            self.assertEqual(saved.rankings[second], [a, b, c])
            self.assertEqual(saved.tied_rankings, {})

            state.add_alternative("D")
            self.assertFalse(state.ranking_summary().points)

    def _check_placeholder(self, tabs):
        tabs.setCurrentIndex(1)
        self.assertIn("Метод в разработке.", [label.text() for label in tabs.currentWidget().findChildren(QLabel)])
        self.assertFalse(tabs.currentWidget().findChildren(QPushButton))

    @staticmethod
    def _button(page, name):
        return next(button for button in page.findChildren(QPushButton) if button.text() == name)
