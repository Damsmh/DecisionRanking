"""Временная демонстрационная реализация AHP (Саати).

ВНИМАНИЕ: это не итоговый математический модуль курсовой. Он нужен, чтобы
интерфейс можно было проверять и показывать до того, как товарищ сдаст свою
реализацию. Итоговый модуль пишется по шаблону ``core/template.py`` и
подключается в ``app/main.py`` — интерфейс при этом не меняется.

Модуль сознательно написан на чистом Python: без numpy, без Qt.
"""
from __future__ import annotations

import math
from datetime import datetime
from typing import Dict, Iterable, List, Optional, Sequence

from .engine import IncompleteMatrixError
from .models import (
    CalculationResult,
    ConsistencyReport,
    MatrixKind,
    Method,
    PairwiseMatrix,
    Project,
    RankingEntry,
)

# Случайный индекс согласованности по Саати (n = 1..15).
RANDOM_INDEX = {
    1: 0.0, 2: 0.0, 3: 0.58, 4: 0.90, 5: 1.12, 6: 1.24, 7: 1.32,
    8: 1.41, 9: 1.45, 10: 1.49, 11: 1.51, 12: 1.48, 13: 1.56,
    14: 1.57, 15: 1.59,
}

CR_THRESHOLD = 0.10


class ReferenceAHP:
    """Работающая реализация протокола DecisionEngine (временная)."""

    name = "AHP (эталон)"

    # ------------------------------------------------------------ приоритеты

    def local_weights(self, matrix: PairwiseMatrix) -> Dict[str, float]:
        if not matrix.is_complete():
            raise IncompleteMatrixError(
                f"Матрица заполнена на {matrix.filled_count()} из {matrix.total_count()}"
            )
        vector = _principal_vector(matrix.values)
        return dict(zip(matrix.row_ids, vector))

    def consistency(self, matrix: PairwiseMatrix) -> ConsistencyReport:
        n = matrix.size
        if n < 3:
            return ConsistencyReport(n=n, lambda_max=float(n), ci=0.0, cr=0.0)
        w = _principal_vector(matrix.values)
        lambda_max = _lambda_max(matrix.values, w)
        ci = (lambda_max - n) / (n - 1)
        ri = RANDOM_INDEX.get(n, 1.59)
        cr = ci / ri if ri else 0.0
        return ConsistencyReport(n=n, lambda_max=lambda_max, ci=ci, cr=cr)

    # ------------------------------------------------------------ согласование

    def aggregate(self, matrices: Sequence[PairwiseMatrix]) -> PairwiseMatrix:
        if not matrices:
            raise ValueError("Нет матриц для согласования")
        first = matrices[0]
        for m in matrices[1:]:
            if m.row_ids != first.row_ids:
                raise ValueError("Матрицы описывают разные наборы объектов")
        n = first.size
        values = [[1.0] * n for _ in range(n)]
        for i in range(n):
            for j in range(i + 1, n):
                cells = [m.values[i][j] for m in matrices]
                if any(c <= 0 for c in cells):
                    raise IncompleteMatrixError("Нельзя согласовать неполные матрицы")
                geo = math.exp(sum(math.log(c) for c in cells) / len(cells))
                values[i][j] = geo
                values[j][i] = 1.0 / geo
        return PairwiseMatrix(
            kind=first.kind,
            row_ids=list(first.row_ids),
            values=values,
            expert_id="aggregate",
            criterion_id=first.criterion_id,
        )

    # ------------------------------------------------------------ полный расчёт

    def calculate(
        self,
        project: Project,
        judgements: Iterable[PairwiseMatrix],
        method: Method = Method.AHP,
    ) -> CalculationResult:
        if method in (Method.BORDA, Method.CONDORCET):
            raise NotImplementedError(
                f"Метод «{method.value}» реализуется в математическом модуле"
            )

        all_matrices = list(judgements)
        warnings: List[str] = []

        crit_matrices = [m for m in all_matrices if m.kind == MatrixKind.CRITERIA]
        if not crit_matrices:
            raise ValueError("Нет ни одной матрицы критериев")

        aggregated_criteria = self.aggregate(crit_matrices)
        weights = self.local_weights(aggregated_criteria)
        criteria_report = self.consistency(aggregated_criteria)
        if not criteria_report.is_acceptable:
            warnings.append(
                f"Матрица критериев несогласована: ОС = {criteria_report.cr:.3f} > 0.10"
            )

        # критерий -> {альтернатива -> локальный вес}
        local: Dict[str, Dict[str, float]] = {}
        matrix_reports: Dict[str, ConsistencyReport] = {}

        for criterion in project.criteria:
            mats = [
                m for m in all_matrices
                if m.kind == MatrixKind.ALTERNATIVES and m.criterion_id == criterion.id
            ]
            if not mats:
                warnings.append(f"Критерий «{criterion.name}»: нет оценок экспертов")
                continue
            try:
                aggregated = self.aggregate(mats)
                local[criterion.id] = self.local_weights(aggregated)
                report = self.consistency(aggregated)
                matrix_reports[criterion.id] = report
                if not report.is_acceptable:
                    warnings.append(
                        f"«{criterion.name}»: ОС = {report.cr:.3f} > 0.10 — стоит уточнить оценки"
                    )
            except IncompleteMatrixError as exc:
                warnings.append(f"«{criterion.name}»: {exc}")

        ranking: List[RankingEntry] = []
        for alternative in project.alternatives:
            by_criterion = {
                cid: local[cid][alternative.id]
                for cid in local
                if alternative.id in local[cid]
            }
            score = sum(weights.get(cid, 0.0) * v for cid, v in by_criterion.items())
            ranking.append(
                RankingEntry(
                    alternative_id=alternative.id,
                    name=alternative.name,
                    score=score,
                    rank=0,
                    by_criterion=by_criterion,
                )
            )

        ranking.sort(key=lambda e: e.score, reverse=True)
        ranking = [
            RankingEntry(e.alternative_id, e.name, e.score, i + 1, e.by_criterion)
            for i, e in enumerate(ranking)
        ]

        return CalculationResult(
            method=method,
            computed_at=datetime.now().strftime("%d.%m.%Y %H:%M"),
            weights=weights,
            ranking=ranking,
            criteria_consistency=criteria_report,
            matrix_consistency=matrix_reports,
            warnings=warnings,
        )


# ------------------------------------------------------------------ утилиты


def _principal_vector(matrix: List[List[float]]) -> List[float]:
    """Главный собственный вектор положительной матрицы (степенной метод)."""
    n = len(matrix)
    if n == 0:
        return []
    if n == 1:
        return [1.0]

    vector = [1.0 / n] * n
    for _ in range(500):
        multiplied = [
            sum(matrix[i][j] * vector[j] for j in range(n)) for i in range(n)
        ]
        total = sum(multiplied)
        if total == 0:
            break
        candidate = [x / total for x in multiplied]
        if max(abs(a - b) for a, b in zip(candidate, vector)) < 1e-13:
            return candidate
        vector = candidate
    return vector


def _lambda_max(matrix: List[List[float]], weights: List[float]) -> float:
    n = len(matrix)
    total = 0.0
    for i in range(n):
        if weights[i] == 0:
            continue
        row = sum(matrix[i][j] * weights[j] for j in range(n))
        total += row / weights[i]
    return total / n
