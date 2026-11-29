"""Проверка переходов между тремя ролями в реальных Qt-виджетах."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication, QPushButton, QTabWidget

from app.core.models import Role
from app.services import store
from app.services.state import AppState
from app.ui.main_window import MainWindow


class RankingWorkflowTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_admin_expert_and_analyst_for_both_methods(self):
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

            expert.method_tabs.setCurrentWidget(expert.tied)
            expert.tied.input.spins[b].setValue(1)
            self.assertEqual(expert.tied.input.table.item(1, 2).text(), "2,5")
            expert.tied.confirm.click()
            self.assertEqual(state.dataset.tied_rankings[first], [[a, b], [c]])

            expert.experts.setCurrentIndex(1)
            expert.strict.confirm.click()
            expert.tied.confirm.click()
            expert.tied.results.click()
            analyst = window.analyst
            self.assertEqual(window.role, Role.ANALYST)
            self.assertIs(analyst.method_tabs.currentWidget(), analyst.tied)
            self.assertEqual(analyst.tied.table.item(0, 4).text(), "5,5")
            self.assertIn("0,929", analyst.tied.status.text())
            analyst.method_tabs.setCurrentWidget(analyst.strict)
            self.assertIn("0,750", analyst.strict.status.text())

            analyst.footer.accounts.buttons[Role.ADMIN].click()
            self.assertEqual(window.admin.experts.item(0, 1).text(), "2 / 2")
            with patch.object(store, "DEFAULT_PATH", path), patch(
                "app.ui.main_window.QMessageBox.information"
            ):
                self._button(window.admin, "Сохранить проект").click()
            saved = store.load(path)[0]
            self.assertEqual(saved.rankings[second], [a, b, c])
            self.assertEqual(saved.tied_rankings[first], [[a, b], [c]])

            state.add_alternative("D")
            self.assertFalse(state.ranking_summary().points)
            self.assertFalse(state.ranking_summary(tied=True).points)

    @staticmethod
    def _button(page, name):
        return next(button for button in page.findChildren(QPushButton) if button.text() == name)
