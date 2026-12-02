"""Простое хранилище: проекты и оценки в одном JSON-файле.

Нужно, чтобы UI запускался и проверялся без БД, а математику можно было
отлаживать на реальных данных из интерфейса. Формат стабильный и
человекочитаемый — его удобно приложить к курсовой.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any, Dict, List

from ..core.models import (
    Alternative,
    Criterion,
    Dataset,
    Direction,
    Expert,
    MatrixKind,
    PairwiseMatrix,
    Project,
    Role,
)

if getattr(sys, "frozen", False):
    DEFAULT_PATH = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "DecisionRanking" / "projects.json"
else:
    DEFAULT_PATH = Path(__file__).resolve().parents[2] / "data" / "projects.json"


def save(path: Path, datasets: List[Dataset]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "version": 1,
        "projects": [
            {
                "project": _project_to_dict(ds.project),
                "judgements": [_matrix_to_dict(m) for m in ds.judgements],
                "rankings": ds.rankings,
                "tied_rankings": ds.tied_rankings,
                "tied_ranks": ds.tied_ranks,
                "scores": ds.scores,
                "priorities": ds.priorities,
                "importance": ds.importance,
                "concessions": ds.concessions,
                "weight_method": ds.weight_method,
            }
            for ds in datasets
        ],
    }
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def load(path: Path) -> List[Dataset]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    return [
        Dataset(
            _project_from_dict(item["project"]),
            [_matrix_from_dict(m) for m in item.get("judgements", [])],
            rankings=item.get("rankings", {}),
            tied_rankings=item.get("tied_rankings", {}),
            tied_ranks=item.get("tied_ranks", {}),
            scores=item.get("scores", {}),
            priorities=item.get("priorities", []),
            importance=item.get("importance", {}),
            concessions=item.get("concessions", {}),
            weight_method=item.get("weight_method", "rank"),
        )
        for item in payload.get("projects", [])
    ]


def load_or_default(path: Path = DEFAULT_PATH) -> List[Dataset]:
    if path.exists():
        try:
            datasets = load(path)
            if datasets:
                return datasets
        except (OSError, ValueError, KeyError):
            pass  # битый файл не должен ронять приложение
    return [Dataset(Project("P1", "Новый проект"))]


# ------------------------------------------------------------------ словари


def _project_to_dict(project: Project) -> Dict[str, Any]:
    return {
        "id": project.id,
        "name": project.name,
        "description": project.description,
        "subject_label": project.subject_label,
        "subject_plural": project.subject_plural,
        "criteria": [
            {
                "id": c.id,
                "name": c.name,
                "direction": c.direction.value,
                "comment": c.comment,
            }
            for c in project.criteria
        ],
        "alternatives": [
            {"id": a.id, "name": a.name, "meta": a.meta} for a in project.alternatives
        ],
        "experts": [
            {"id": e.id, "name": e.name, "email": e.email, "role": e.role.value}
            for e in project.experts
        ],
    }


def _project_from_dict(data: Dict[str, Any]) -> Project:
    return Project(
        id=data["id"],
        name=data["name"],
        description=data.get("description", ""),
        subject_label=data.get("subject_label", "альтернатива"),
        subject_plural=data.get("subject_plural", "альтернативы"),
        criteria=[
            Criterion(
                id=c["id"],
                name=c["name"],
                direction=Direction(c.get("direction", "max")),
                comment=c.get("comment", ""),
            )
            for c in data.get("criteria", [])
        ],
        alternatives=[
            Alternative(id=a["id"], name=a["name"], meta=a.get("meta", {}))
            for a in data.get("alternatives", [])
        ],
        experts=[
            Expert(
                id=e["id"],
                name=e["name"],
                email=e.get("email", ""),
                role=Role(e.get("role", "expert")),
            )
            for e in data.get("experts", [])
        ],
    )


def _matrix_to_dict(matrix: PairwiseMatrix) -> Dict[str, Any]:
    return {
        "kind": matrix.kind.value,
        "row_ids": matrix.row_ids,
        "values": matrix.values,
        "expert_id": matrix.expert_id,
        "criterion_id": matrix.criterion_id,
        "comment": matrix.comment,
    }


def _matrix_from_dict(data: Dict[str, Any]) -> PairwiseMatrix:
    return PairwiseMatrix(
        kind=MatrixKind(data["kind"]),
        row_ids=list(data["row_ids"]),
        values=[[float(v) for v in row] for row in data["values"]],
        expert_id=data["expert_id"],
        criterion_id=data.get("criterion_id"),
        comment=data.get("comment", ""),
    )
