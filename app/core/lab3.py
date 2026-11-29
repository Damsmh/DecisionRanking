"""Контракт для подключения математического модуля ЛР № 3."""
from dataclasses import dataclass
from enum import Enum

class LabMethod(str, Enum):
    PARETO = "Множество Парето"
    NORMALIZATION = "Нормировка и веса"
    ADDITIVE = "Аддитивная свёртка"
    MULTIPLICATIVE = "Мультипликативная свёртка"
    IDEAL_DISTANCE = "Расстояние до идеала"
    CONCESSIONS = "Последовательные уступки"


@dataclass(frozen=True)
class LabInputs:
    scores: dict[str, dict[str, float]]
    priorities: list[str]
    importance: dict[str, float]
    concessions: dict[str, float]
    weight_method: str


@dataclass(frozen=True)
class LabResult:
    headers: list[str]
    rows: list[list[str | int | float]]


# Движок может реализовать:
# calculate_lab3(project: Project, inputs: LabInputs, method: LabMethod) -> LabResult
