"""Экспорт результата расчёта в Markdown — приложение к курсовой.

Модуль не знает про Qt: принимает проект и DTO результата, возвращает текст.
"""
from __future__ import annotations

from ..core.models import CalculationResult, Project
from .state import AppState

METHOD_NAMES = {
    "ahp": "Метод анализа иерархий (AHP)",
    "weighted_sum": "Взвешенная сумма",
    "borda": "Метод Борда",
    "condorcet": "Критерий Кондорсе",
}


def build_markdown(state: AppState, result: CalculationResult) -> str:
    project = state.project
    lines: list[str] = []
    lines.append(f"# {project.name}")
    lines.append("")
    if project.description:
        lines.append(project.description)
        lines.append("")
    lines.append(f"- Предмет ранжирования: **{project.subject_plural}**")
    lines.append(f"- Метод: **{METHOD_NAMES.get(result.method.value, result.method.value)}**")
    lines.append(f"- Дата расчёта: {result.computed_at}")
    lines.append(f"- Экспертов: {len(project.experts)}")
    lines.append("")

    lines.append("## Веса критериев")
    lines.append("")
    lines.append("| Код | Критерий | Вес |")
    lines.append("|---|---|---:|")
    for criterion in project.criteria:
        weight = result.weights.get(criterion.id)
        value = f"{weight:.4f}" if weight is not None else "—"
        lines.append(f"| {criterion.id} | {criterion.name} | {value} |")
    lines.append("")

    lines.append("## Итоговый рейтинг")
    lines.append("")
    lines.append("| Место | Объект | Оценка |")
    lines.append("|---:|---|---:|")
    for entry in result.ranking:
        lines.append(f"| {entry.rank} | {entry.name} | {entry.score:.4f} |")
    lines.append("")

    report = result.criteria_consistency
    lines.append("## Согласованность")
    lines.append("")
    if report is None:
        lines.append("Матрица критериев не рассчитана.")
    else:
        verdict = "допустимо" if report.is_acceptable else "выше порога 0,10"
        lines.append(
            f"- λmax = {report.lambda_max:.4f}, ИС = {report.ci:.4f}, "
            f"ОС = {report.cr:.4f} — {verdict}"
        )
    if result.warnings:
        lines.append("")
        lines.append("Предупреждения:")
        for warning in result.warnings:
            lines.append(f"- {warning}")
    lines.append("")
    lines.append("---")
    lines.append("Сформировано приложением DecisionRanking.")
    return "\n".join(lines)
