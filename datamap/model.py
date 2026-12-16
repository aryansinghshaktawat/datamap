"""Core data model for datamap."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

Category = Literal[
    "not_personal",
    "identifier",
    "contact",
    "financial",
    "health",
    "children",
    "credential",
    "free_text_pii",
]
Confidence = Literal["high", "medium", "low"]


@dataclass(frozen=True)
class Column:
    table: str
    name: str
    sql_type: str
    nullable: bool
    is_pk: bool
    fk_target: str | None
    position: int


@dataclass(frozen=True)
class Evidence:
    rule_id: str
    kind: Literal["name", "value", "type", "context", "human"]
    category: Category
    strength: Literal["strong", "weak", "against"]
    detail: str


@dataclass
class Classification:
    column: Column
    category: Category
    confidence: Confidence
    evidence: list[Evidence]
    harm_tier: str
    needs_notice: str
    retention_months: str
    retention_why: str
    review_status: Literal["auto", "needs_review", "human_decision"]
    notes: list[str] = field(default_factory=list)
    samples_seen: int = 0


@dataclass
class Decision:
    table: str
    column: str
    personal: str
    category: str = ""
    note: str = ""
    decided_by: str = ""
    decided_on: str = ""
    sql_type: str | None = None
    retention_months: str | None = None
    retention_why: str | None = None
