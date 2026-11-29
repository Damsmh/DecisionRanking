import tempfile
import unittest
from pathlib import Path

from app.core.demo import Dataset
from app.core.models import Alternative, Expert, Project
from app.services.store import load, load_or_default, save


class ProjectStoreTest(unittest.TestCase):
    def test_missing_file_opens_empty_project(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "projects.json"

            datasets = load_or_default(path)

            self.assertEqual(len(datasets), 1)
            self.assertEqual(datasets[0].project.alternatives, [])
            self.assertEqual(datasets[0].project.experts, [])
            self.assertEqual(datasets[0].judgements, [])
            self.assertEqual(datasets[0].rankings, {})
            self.assertFalse(path.exists())

    def test_saved_project_keeps_expert_order(self):
        project = Project(
            "P1", "Проект",
            alternatives=[Alternative("A", "A"), Alternative("B", "B")],
            experts=[Expert("E", "Эксперт")],
        )
        dataset = Dataset(
            project, [], rankings={"E": ["B", "A"]}, tied_rankings={"E": [["A", "B"]]},
        )
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "projects.json"
            save(path, [dataset])

            self.assertEqual(load_or_default(path), [dataset])

    def test_legacy_projects_have_empty_tied_rankings(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "projects.json"
            path.write_text(
                '{"projects": [{"project": {"id": "P1", "name": "Legacy"}, '
                '"rankings": {"E": ["A", "B"]}}]}',
                encoding="utf-8",
            )
            dataset = load(path)[0]
            self.assertEqual(dataset.rankings, {"E": ["A", "B"]})
            self.assertEqual(dataset.tied_rankings, {})
