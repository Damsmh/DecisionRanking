"""Подписи, общие для всех экранов."""
from __future__ import annotations

from ..core.models import Method, Role

ROLE_LABELS = {
    Role.ADMIN: "Администратор",
    Role.EXPERT: "Эксперт",
    Role.ANALYST: "Аналитик",
}
ROLE_ORDER = (Role.ADMIN, Role.EXPERT, Role.ANALYST)

METHOD_LABELS = {
    Method.AHP: "Парные сравнения",
}
METHOD_SHORT = {
    Method.AHP: "AHP",
}
METHOD_ORDER = (Method.AHP,)
