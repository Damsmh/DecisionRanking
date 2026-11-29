import json
import tempfile
import unittest
from pathlib import Path

from app.core.models import Alternative, Dataset, Expert, Project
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
            project, rankings={"E": ["B", "A"]}, tied_rankings={"E": [["A", "B"]]},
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

    def test_older_calculation_data_survives_resave(self):
        criterion = {
            "id": "K1", "name": "Цена", "direction": "min", "comment": "Рубли",
        }
        matrix = {
            "kind": "criteria", "row_ids": ["K1"], "values": [[1.0]],
            "expert_id": "E1", "criterion_id": None, "comment": "Старая оценка",
        }
        legacy = {
            "project": {"id": "P1", "name": "Старый проект", "criteria": [criterion]},
            "judgements": [matrix],
            "scores": {"A1": {"K1": 450.0}},
            "priorities": ["K1"],
            "importance": {"K1": 1.0},
            "concessions": {"K1": 20.0},
            "weight_method": "proportional",
        }
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "projects.json"
            path.write_text(json.dumps({"version": 1, "projects": [legacy]}), encoding="utf-8")

            save(path, load(path))

            resaved = json.loads(path.read_text(encoding="utf-8"))["projects"][0]
            self.assertEqual(resaved["project"]["criteria"], [criterion])
            for key in legacy.keys() - {"project"}:
                self.assertEqual(resaved[key], legacy[key], key)
