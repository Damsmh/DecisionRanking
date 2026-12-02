import unittest

from app.core.ranking import summarize_with_ties


class TiedRankingTest(unittest.TestCase):
    def test_section_b_excel_example(self):
        # Строки идут в порядке фильмов, столбцы — в порядке экспертов.
        r_is = [
            [4, 3, 3, 6],
            [7, 3, 5, 7],
            [8, 6, 6, 8],
            [2.5, 1.5, 1, 1],
            [5, 7, 8, 5],
            [2.5, 3, 3, 2],
            [6, 8, 7, 4],
            [1, 1.5, 3, 3],
        ]

        result = summarize_with_ties(r_is)

        self.assertEqual((result.m, result.d), (8, 4))
        self.assertEqual(result.r_i, [16, 22, 28, 6, 25, 10.5, 25, 8.5])
        self.assertEqual(result.r_total, 141)
        self.assertAlmostEqual(sum(result.rr_i), 1)
        self.assertEqual([round(x, 2) for x in result.rr_i], [.11, .16, .20, .04, .18, .07, .18, .06])
        self.assertEqual(result.places, [3, 2, 1, 6, 2, 4, 2, 5])
        self.assertEqual(result.r_mean, 17.625)
        self.assertEqual(result.deviations[0], -1.625)
        self.assertEqual(result.squared_deviations[0], 2.640625)
        self.assertEqual(result.S, 507.375)
        self.assertEqual(result.H_s, [1, 2, 1, 0])
        self.assertEqual(result.h_k, [[2], [2, 3], [3], []])
        self.assertEqual(result.T_s, [6, 30, 24, 0])
        self.assertEqual(result.T_total, 60)
        self.assertAlmostEqual(result.W, 0.7781825153)
        self.assertAlmostEqual(result.W_excel, 0.755022, places=6)
        self.assertAlmostEqual(result.chi_square, 21.78911, places=5)

    def test_zero_denominator_and_single_expert(self):
        tied = summarize_with_ties([[1.5, 1.5], [1.5, 1.5]])
        self.assertEqual(tied.places, [1, 1])
        self.assertIsNone(tied.W)
        self.assertIsNone(tied.chi_square)
        single = summarize_with_ties([[2], [1]])
        self.assertEqual(single.places, [1, 2])
        self.assertIsNone(single.W)
        self.assertIsNone(single.chi_square)

    def test_rejects_invalid_rank_tables(self):
        for r_is in ([], [[], []], [[2], [1, 2]], [[3], [1]], [[float("nan")], [1]], [[True], [1]]):
            with self.subTest(r_is=r_is), self.assertRaises(ValueError):
                summarize_with_ties(r_is)
