"""Шаблон математического модуля.

Здесь нет алгоритмов — только сигнатуры, требования и подсказки. Реализацию
пишет товарищ; интерфейс уже вызывает эти методы через протокол
``DecisionEngine``, поэтому менять UI не придётся.

Как подключить готовый модуль:

    # app/main.py
    from .core.your_module import YourEngine
    state = AppState(datasets, YourEngine())

Правила:
  * чистый Python: без numpy, без Qt;
  * все функции детерминированы, без глобального состояния;
  * ошибки — исключениями с понятным человеку текстом;
  * неполная матрица → ``IncompleteMatrixError``.
"""
from __future__ import annotations

from typing import Dict, Iterable, Sequence

from .engine import DecisionEngine
from .models import CalculationResult, ConsistencyReport, Method, PairwiseMatrix, Project


class TemplateEngine:
    """Заготовка движка. Каждый метод пока поднимает NotImplementedError."""

    name = "template"

    # ------------------------------------------------------------------ шаг 1

    def local_weights(self, matrix: PairwiseMatrix) -> Dict[str, float]:
        """Локальные приоритеты матрицы: ``{row_id: вес}``, сумма весов = 1.

        Порядок работы:
          1. Если ``not matrix.is_complete()`` — поднять ``IncompleteMatrixError``.
          2. Найти главный собственный вектор: ``A · w = λmax · w``.
          3. Нормировать так, чтобы ``sum(w) == 1``.
          4. Сопоставить веса с ``matrix.row_ids``.

        Частные случаи: ``n == 1`` → ``{row_ids[0]: 1.0}``.
        """
        raise NotImplementedError(
            "local_weights: реализуйте главный собственный вектор матрицы"
        )

    # ------------------------------------------------------------------ шаг 2

    def consistency(self, matrix: PairwiseMatrix) -> ConsistencyReport:
        """Согласованность одной матрицы.

        Формулы:
          * ``λmax = (1/n) · Σᵢ (A·w)ᵢ / wᵢ``;
          * ``ИС = (λmax − n) / (n − 1)``;
          * ``ОС = ИС / СИ``; СИ — случайный индекс Саати
            (n = 3 → 0,58; 4 → 0,90; 5 → 1,12 …);
          * для ``n < 3`` считать ``ИС = ОС = 0``.

        Проверка: ``[[1,3,5],[1/3,1,3],[1/5,1/3,1]]`` →
        ``λmax ≈ 3,0387``, ``ОС ≈ 0,0332``.
        """
        raise NotImplementedError("consistency: реализуйте λmax, ИС и ОС")

    # ------------------------------------------------------------------ шаг 3

    def aggregate(self, matrices: Sequence[PairwiseMatrix]) -> PairwiseMatrix:
        """Согласование оценок нескольких экспертов в одну матрицу.

        Базовая схема — поэлементное среднее геометрическое:
        ``a_ij = (Πₖ a_ijᵏ)^(1/K)``. Так сохраняется взаимная обратность.

        Требования:
          * ``row_ids`` у всех матриц совпадают, иначе ``ValueError``;
          * неполные матрицы → ``IncompleteMatrixError``;
          * вернуть новую ``PairwiseMatrix`` с ``expert_id="aggregate"``.
        """
        raise NotImplementedError("aggregate: реализуйте среднее геометрическое")

    # ------------------------------------------------------------------ шаг 4

    def calculate(
        self,
        project: Project,
        judgements: Iterable[PairwiseMatrix],
        method: Method = Method.AHP,
    ) -> CalculationResult:
        """Полный расчёт рейтинга.

        Для ``Method.AHP``:
          1. агрегировать матрицы критериев → веса критериев;
          2. по каждому критерию агрегировать матрицы объектов →
             локальные приоритеты ``p(a | k)``;
          3. ``score(a) = Σₖ w(k) · p(a | k)``;
          4. отсортировать по убыванию и проставить места;
          5. собрать предупреждения: ОС > 0,10, отсутствующие оценки;
          6. заполнить ``criteria_consistency`` и ``matrix_consistency``.

        Для ``Method.BORDA`` и ``Method.CONDORCET`` — отдельные ветки
        (см. docs/CONTRACT.md). Пока их можно оставить с
        ``NotImplementedError``: интерфейс показывает понятное сообщение.

        Важно: UI не считает ничего сам и ждёт ровно ``CalculationResult``.
        """
        raise NotImplementedError(
            "calculate: реализуйте расчёт рейтинга (AHP, затем Борда/Кондорсе)"
        )


# Явная проверка, что шаблон совпадает с контрактом (не запускается сам).
def _check_protocol() -> DecisionEngine:
    return TemplateEngine()
