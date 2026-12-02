import unittest
from app.core.ranking import summarize


class StrictRankingTest(unittest.TestCase):
    def test_section_a_excel_example(self):
        r_is = [
            [4, 4, 4, 6],
            [7, 5, 5, 7],
            [8, 6, 6, 8],
            [3, 1, 1, 1],
            [5, 7, 8, 5],
            [2, 3, 3, 2],
            [6, 8, 7, 4],
            [1, 2, 2, 3],
        ]

        result = summarize(r_is)

        self.assertEqual(result.r_i, [18, 24, 28, 6, 25, 10, 25, 8])
        self.assertEqual(result.places, [3, 2, 1, 6, 2, 4, 2, 5])
        self.assertAlmostEqual(result.S, 542.0, places=1)
        self.assertAlmostEqual(result.W, 0.8065, places=3)
        self.assertAlmostEqual(result.chi_square, 22.58, places=1)

    def test_rejects_duplicates(self):
        # В режиме без связей нельзя ставить одинаковые оценки
        r_is = [
            [1, 1],
            [2, 3]
        ]
        with self.assertRaises(ValueError):
            summarize(r_is)


if __name__ == '__main__':
    unittest.main()