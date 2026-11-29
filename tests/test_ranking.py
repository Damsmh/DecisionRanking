import unittest

from app.core.models import Alternative, Expert, Project
from app.core.ranking import summarize, summarize_with_ties


class StrictRankingTest(unittest.TestCase):
    def test_four_experts_from_coursework_example(self):
        alternatives = [Alternative(str(i), f"Фильм {i}") for i in range(1, 9)]
        experts = [Expert(str(i), f"Эксперт {i}") for i in range(1, 5)]
        project = Project("P1", "Фильмы", alternatives=alternatives, experts=experts)
        # Ранги фильмов из примера в порядке номеров фильмов.
        ranks = [
            [4, 7, 8, 3, 5, 2, 6, 1],
            [4, 5, 6, 1, 7, 3, 8, 2],
            [4, 5, 6, 1, 8, 3, 7, 2],
            [6, 7, 8, 1, 5, 2, 4, 3],
        ]
        ballots = {
            expert.id: [str(i) for i in sorted(range(1, 9), key=lambda i: -row[i - 1])]
            for expert, row in zip(experts, ranks)
        }

        result = summarize(project, ballots)

        self.assertEqual([result.totals[a.id] for a in alternatives], [18, 24, 28, 6, 25, 10, 25, 8])
        self.assertAlmostEqual(result.normalized_ranks["3"], 28 / 144)
        self.assertAlmostEqual(sum(result.normalized_ranks.values()), 1)
        self.assertAlmostEqual(result.concordance, 0.8065476190)

    def test_empty_and_invalid_ballots_do_not_produce_ranks(self):
        project = Project(
            "P1", "Проект",
            alternatives=[Alternative("A", "A"), Alternative("B", "B")],
            experts=[Expert("E", "Эксперт")],
        )
        for order in ([], ["A"], ["A", "A"], ["A", "C"], [["A"], "B"], "AB"):
            with self.subTest(order=order):
                result = summarize(project, {"E": order})
                self.assertEqual(result.points, {})
                self.assertEqual(result.normalized_ranks, {})
                self.assertIsNone(result.concordance)


class TiedRankingContractTest(unittest.TestCase):
    def test_computation_is_not_connected(self):
        with self.assertRaises(NotImplementedError):
            summarize_with_ties(Project("P1", "Project"), {})


if __name__ == "__main__":
    unittest.main()
