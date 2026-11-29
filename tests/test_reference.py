"""Проверки математического ядра. Запуск: python -m unittest discover -s tests"""
from __future__ import annotations

import unittest

from app.core.demo import demo_datasets
from app.core.models import MatrixKind, Method, PairwiseMatrix, Project
from app.core.reference import IncompleteMatrixError, ReferenceAHP


def matrix(values, ids=None, kind=MatrixKind.CRITERIA, expert="E1", criterion=None):
    ids = ids or [f"K{i + 1}" for i in range(len(values))]
    return PairwiseMatrix(
        kind=kind,
        row_ids=ids,
        values=[list(row) for row in values],
        expert_id=expert,
        criterion_id=criterion,
    )


class LocalWeightsTest(unittest.TestCase):
    def setUp(self):
        self.engine = ReferenceAHP()

    def test_consistent_matrix(self):
        m = matrix([[1, 2, 4], [1 / 2, 1, 2], [1 / 4, 1 / 2, 1]])
        weights = self.engine.local_weights(m)
        self.assertAlmostEqual(weights["K1"], 4 / 7, places=4)
        self.assertAlmostEqual(sum(weights.values()), 1.0, places=9)

    def test_incomplete_matrix_raises(self):
        m = PairwiseMatrix.empty(MatrixKind.CRITERIA, ["K1", "K2"], "E1")
        with self.assertRaises(IncompleteMatrixError):
            self.engine.local_weights(m)

    def test_single_criterion(self):
        m = matrix([[1]])
        self.assertEqual(self.engine.local_weights(m), {"K1": 1.0})


class ConsistencyTest(unittest.TestCase):
    def setUp(self):
        self.engine = ReferenceAHP()

    def test_saaty_reference_example(self):
        # классический пример Саати: λmax = 3.0387, ИС = 0.0193, ОС = 0.0332
        m = matrix([[1, 3, 5], [1 / 3, 1, 3], [1 / 5, 1 / 3, 1]])
        report = self.engine.consistency(m)
        self.assertAlmostEqual(report.lambda_max, 3.0387, places=3)
        self.assertAlmostEqual(report.cr, 0.0332, places=3)
        self.assertTrue(report.is_acceptable)

    def test_inconsistent_matrix_is_flagged(self):
        m = matrix([[1, 9, 1 / 9], [1 / 9, 1, 9], [9, 1 / 9, 1]])
        report = self.engine.consistency(m)
        self.assertFalse(report.is_acceptable)
        self.assertGreater(report.cr, 0.10)


class AggregateTest(unittest.TestCase):
    def test_geometric_mean(self):
        engine = ReferenceAHP()
        a = matrix([[1, 4], [1 / 4, 1]], expert="E1")
        b = matrix([[1, 1], [1, 1]], expert="E2")
        merged = engine.aggregate([a, b])
        self.assertAlmostEqual(merged.values[0][1], 2.0, places=6)
        self.assertAlmostEqual(merged.values[1][0], 0.5, places=6)


class FullCalculationTest(unittest.TestCase):
    def test_demo_rankings(self):
        engine = ReferenceAHP()
        for dataset in demo_datasets():
            result = engine.calculate(
                dataset.project, dataset.judgements, Method.AHP
            )
            self.assertEqual(len(result.ranking), len(dataset.project.alternatives))
            self.assertAlmostEqual(sum(result.weights.values()), 1.0, places=6)
            self.assertEqual([e.rank for e in result.ranking], list(range(1, 6))[:len(result.ranking)])
            self.assertEqual(result.ranking, sorted(result.ranking, key=lambda e: -e.score))

    def test_unimplemented_method(self):
        engine = ReferenceAHP()
        dataset = demo_datasets()[0]
        with self.assertRaises(NotImplementedError):
            engine.calculate(dataset.project, dataset.judgements, Method.BORDA)


if __name__ == "__main__":
    unittest.main()
