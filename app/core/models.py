"""Доменные модели проекта и формат сохранённых оценок."""
from dataclasses import dataclass, field
from enum import Enum


class Role(str, Enum):
    ADMIN = "admin"
    EXPERT = "expert"
    ANALYST = "analyst"


class Direction(str, Enum):
    """Направление критерия в сохранённых проектах старого формата."""

    MAXIMIZE = "max"
    MINIMIZE = "min"


class MatrixKind(str, Enum):
    CRITERIA = "criteria"
    ALTERNATIVES = "alternatives"


@dataclass(frozen=True)
class Criterion:
    id: str
    name: str
    direction: Direction = Direction.MAXIMIZE
    comment: str = ""


@dataclass(frozen=True)
class Alternative:
    id: str
    name: str
    meta: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class Expert:
    id: str
    name: str
    email: str = ""
    role: Role = Role.EXPERT


@dataclass
class Project:
    id: str
    name: str
    description: str = ""
    subject_label: str = "альтернатива"
    subject_plural: str = "альтернативы"
    criteria: list[Criterion] = field(default_factory=list)
    alternatives: list[Alternative] = field(default_factory=list)
    experts: list[Expert] = field(default_factory=list)


@dataclass
class PairwiseMatrix:
    """Запись старого формата JSON, которую хранилище переносит при сохранении."""

    kind: MatrixKind
    row_ids: list[str]
    values: list[list[float]]
    expert_id: str
    criterion_id: str | None = None
    comment: str = ""


@dataclass
class Dataset:
    """Проект вместе с оценками и полями предыдущих версий."""

    project: Project
    judgements: list[PairwiseMatrix] = field(default_factory=list)
    rankings: dict[str, list[str]] = field(default_factory=dict)
    scores: dict[str, dict[str, float]] = field(default_factory=dict)
    priorities: list[str] = field(default_factory=list)
    importance: dict[str, float] = field(default_factory=dict)
    concessions: dict[str, float] = field(default_factory=dict)
    weight_method: str = "rank"
    tied_rankings: dict[str, list[list[str]]] = field(default_factory=dict)
    tied_ranks: dict[str, dict[str, float]] = field(default_factory=dict)
