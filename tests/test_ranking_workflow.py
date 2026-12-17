"""Проверка переходов между тремя ролями в реальных Qt-виджетах."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication, QLabel, QMessageBox, QPushButton, QTabWidget
from PySide6.QtTest import QTest

from app.core.models import Role
from app.services import store
from app.services.state import AppState
from app.ui.main_window import MainWindow


class RankingWorkflowTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_delete_project(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "projects.json"
            state = AppState(store.load_or_default(path))
            window = MainWindow(state)
            self.addCleanup(window.close)
            state.add_project("Второй")
            second = state.dataset
            state.select(0)
            with patch.object(QMessageBox, "exec", side_effect=[QMessageBox.No, QMessageBox.Yes, QMessageBox.Yes]):
                window.admin.delete_project.click()
                self.assertEqual(len(state.datasets), 2)
                window.admin.delete_project.click()
                self.assertIs(state.dataset, second)
                self.assertEqual(window.admin.project_box.currentText(), "Второй")
                store.save(path, state.datasets)
                self.assertEqual(store.load(path), [second])
                window.admin.delete_project.click()
                self.assertEqual(window.admin.project_box.count(), 1)
                self.assertEqual(state.project.name, "Новый проект")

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
            self.assertEqual(expert.method_tabs.tabText(0), "Со связанными рангами")
            expert.tied.confirm.click()
            self.assertEqual(state.dataset.tied_ranks, {})
            input_a = expert.tied.input.inputs[a]
            input_a.selectAll()
            QTest.keyClicks(input_a, "2,5")
            input_a.interpretText()
            for key, rank in zip((b, c), (2.5, 1)):
                expert.tied.input.inputs[key].setValue(rank)
            expert.tied.confirm.click()
            self.assertEqual(state.dataset.tied_ranks[first], {a: 2.5, b: 2.5, c: 1})
            self.assertTrue(expert.tied.results.isEnabled())
            expert.tied.input.inputs[a].setValue(3)
            self.assertFalse(expert.tied.results.isEnabled())

            expert.method_tabs.setCurrentIndex(1)
            self.assertEqual(expert.method_tabs.tabText(1), "Без связанных рангов")
            self.assertTrue(any(b.text() == "Принять ранжирование" for b in expert.method_tabs.currentWidget().findChildren(QPushButton)))
            expert.method_tabs.setCurrentWidget(expert.tied)
            expert.experts.setCurrentIndex(1)
            for key, rank in zip((a, b, c), (3, 2, 1)):
                expert.tied.input.inputs[key].setValue(rank)
            expert.tied.confirm.click()
            expert.tied.results.click()
            analyst = window.analyst
            self.assertEqual(window.role, Role.ANALYST)
            self.assertIs(analyst.method_tabs.currentWidget(), analyst.tied)
            self.assertEqual(
                analyst.tied.status.text(),
                "Принято оценок: 2 из 2   ·   W = 0,928571   ·   χ² = 3,71429",
            )
            self.assertEqual(analyst.tied.table.item(0, 2).text(), "2,5")
            self.assertEqual(analyst.tied.table.item(5, 2).text(), "6")
            self.assertEqual(analyst.tied.table.item(5, 3).text(), "0")

            analyst.method_tabs.setCurrentIndex(1)
            self.assertEqual(analyst.method_tabs.tabText(1), "Без связанных рангов")
            self.assertTrue(analyst.method_tabs.currentWidget().findChildren(QLabel))

            analyst.footer.buttons[Role.ADMIN].click()
            self.assertEqual(window.admin.experts.item(0, 1).text(), "Принята")
            with patch.object(store, "DEFAULT_PATH", path), patch(
                "app.ui.main_window.QMessageBox.information"
            ):
                self._button(window.admin, "Сохранить проект").click()
            saved = store.load(path)[0]
            self.assertEqual(saved.tied_ranks[second], {a: 3, b: 2, c: 1})
            self.assertEqual(saved.rankings, {})

            state.add_alternative("D")
            self.assertEqual(state.tied_ballots(), {})

    def test_existing_groups_restore_as_numeric_ranks(self):
        state = AppState(store.load_or_default(Path("nonexistent-projects.json")))
        a = state.add_alternative("A").id
        b = state.add_alternative("B").id
        c = state.add_alternative("C").id
        expert_id = state.add_expert("Эксперт").id
        state.dataset.tied_rankings[expert_id] = [[a, b], [c]]
        self.assertEqual(state.tied_ballots(), {expert_id: {a: 2.5, b: 2.5, c: 1}})
        state.set_tied_ranking(expert_id, {a: 2, b: 2, c: 1})
        state.remove_alternative(c)
        self.assertEqual(state.tied_ballots(), {expert_id: {a: 2, b: 2}})
        state.remove_expert(expert_id)
        self.assertEqual(state.dataset.tied_ranks, {})

    @staticmethod
    def _button(page, name):
        return next(button for button in page.findChildren(QPushButton) if button.text() == name)
