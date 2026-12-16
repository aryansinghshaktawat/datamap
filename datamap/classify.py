"""Rule-based classification engine (sections 8-9 of PLAN.md)."""

from __future__ import annotations

import datetime as _dt
import re
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

from . import config, patterns, shapes, tokens
from .model import Category, Classification, Column, Decision, Evidence
from .policy import Policy
from .safety import redact_text, register_sample
from .samples import SampleData
from .sqlschema import SchemaResult

_CATEGORY_PRIORITY = [
    "health",
    "credential",
    "financial",
    "identifier",
    "contact",
    "children",
    "free_text_pii",
]


def _tbd(value: Any) -> str:
    if value is None:
        return ""
    s = str(value).strip()
    if s == "?":
        return "TBD"
    return s


@dataclass
class MapResult:
    columns: list[Column]
    classifications: list[Classification]
    tables: list[str]
    stale_decisions: list[Decision]
    as_of: _dt.date
    schema_name: str = "schema.sql"
    samples_name: str = "samples"
    policy_name: str = "policy.yml"
    decisions_name: str = "decisions.yml"
    applied_decisions: int = 0
    policy_unanswered: int = 0
    warnings: list[str] = None  # type: ignore[assignment]
    table_notes: dict[str, list[str]] = None  # type: ignore[assignment]

    def __post_init__(self) -> None:
        if self.warnings is None:
            self.warnings = []
        if self.table_notes is None:
            self.table_notes = {}


def _type_family(sql_type: str) -> str:
    t = sql_type.lower().strip()
    if t.startswith("timestamp") or t in ("timestamptz",):
        return "timestamp"
    base = re.split(r"[\(\[]", t, maxsplit=1)[0].strip()
    first = base.split()[0] if base else ""
    if first in ("inet", "cidr"):
        return "inet"
    if first in ("bool", "boolean"):
        return "boolean"
    if first in (
        "numeric",
        "decimal",
        "integer",
        "int",
        "int2",
        "int4",
        "int8",
        "bigint",
        "smallint",
        "serial",
        "bigserial",
        "smallserial",
        "real",
        "double",
        "float",
        "float4",
        "float8",
        "money",
    ):
        return "numeric"
    if first in ("text", "json", "jsonb"):
        return "free_text"
    if first in ("varchar", "character", "char", "bpchar", "nvarchar", "varying"):
        m = re.search(r"\((\d+)", t)
        if first == "varchar" or base.startswith("character varying"):
            if m and int(m.group(1)) > 100:
                return "free_text"
        return "string"
    if first in ("date",):
        return "date"
    if first in ("time", "timetz"):
        return "time"
    return "other"


def _is_people_link(col: Column, res: tokens.NameResolution) -> bool:
    if col.fk_target:
        target_table = col.fk_target.rsplit(".", 1)[0].lower()
        if target_table in config.PEOPLE_TABLES:
            return True
    name_lower = col.name.lower()
    if name_lower.endswith("_user_id") or name_lower in {"user_id", "actor_user_id"}:
        return True
    if "user" in res.tokens and res.tokens and res.tokens[-1] == "id":
        return True
    return False


def _nonpeople_fk_table(col: Column) -> str | None:
    if not col.fk_target:
        return None
    target_table = col.fk_target.rsplit(".", 1)[0]
    if target_table.lower() in config.PEOPLE_TABLES:
        return None
    return target_table


def _add_index(
    mapping: dict[str, set[int]], category: str, indices: set[int]
) -> None:
    mapping.setdefault(category, set()).update(indices)


def _evaluate_patterns(
    values: list[str],
    col: Column,
    res: tokens.NameResolution,
    as_of: _dt.date,
) -> tuple[list[Evidence], dict[str, set[int]], dict[str, set[int]]]:
    n = len(values)
    evidence: list[Evidence] = []
    all_by_cat: dict[str, set[int]] = {}
    validated_by_cat: dict[str, set[int]] = {}

    def run_pattern(
        kind: str,
        category: str,
        rule_id: str,
        matcher,
        *,
        validated: bool = True,
        mask_display: bool = False,
        extra_individual: bool = False,
    ) -> None:
        indices: set[int] = set()
        masked: list[str] = []
        individual_count = 0
        for idx, value in enumerate(values):
            m = matcher(value)
            if m is None:
                continue
            indices.add(idx)
            register_sample(value)
            if mask_display:
                masked.append(m.masked)
            if extra_individual and getattr(m, "detail", "") == "individual PAN":
                individual_count += 1
        if not indices:
            return
        count = len(indices)
        if kind == "email":
            detail = f"{count}/{n} samples match email"
        elif kind == "phone":
            detail = f"{count}/{n} samples are Indian mobiles ({', '.join(masked)})"
        elif kind == "pan":
            detail = f"{count}/{n} samples match PAN ({', '.join(masked)})"
            if individual_count:
                detail += f"; {individual_count} individual PAN"
        elif kind == "aadhaar":
            detail = (
                f"{count}/{n} samples match Aadhaar and pass Verhoeff "
                f"({', '.join(masked)})"
            )
        elif kind == "card":
            detail = f"{count}/{n} samples pass Luhn; card number ({', '.join(masked)})"
        elif kind == "gstin":
            detail = (
                f"{count}/{n} samples match GSTIN with valid check character "
                f"({', '.join(masked)})"
            )
        elif kind == "ip":
            detail = f"{count}/{n} samples are IP addresses"
        elif kind == "bcrypt":
            detail = f"{count}/{n} samples match bcrypt hash"
        elif kind == "argon2":
            detail = f"{count}/{n} samples match argon2 hash"
        elif kind == "pincode":
            detail = f"{count}/{n} samples match PIN code pattern"
        elif kind == "date":
            detail = f"{count}/{n} samples match date"
        else:
            detail = f"{count}/{n} samples match {kind}"
        ratio_high = count * 3 >= 2 * n
        strength = "strong" if (validated and ratio_high) else "weak"
        if kind in ("pincode", "date"):
            strength = "weak"
        evidence.append(
            Evidence(rule_id, "value", category, strength, detail)  # type: ignore[arg-type]
        )
        _add_index(all_by_cat, category, indices)
        if validated:
            _add_index(validated_by_cat, category, indices)

    run_pattern("email", "contact", "V-EMAIL", patterns.match_email)
    run_pattern(
        "phone", "contact", "V-PHONE-IN", patterns.match_phone, mask_display=True
    )
    run_pattern(
        "pan",
        "identifier",
        "V-PAN",
        patterns.match_pan,
        mask_display=True,
        extra_individual=True,
    )
    run_pattern(
        "aadhaar",
        "identifier",
        "V-AADHAAR-VERHOEFF",
        patterns.match_aadhaar,
        mask_display=True,
    )
    run_pattern(
        "card", "financial", "V-CARD-LUHN", patterns.match_card, mask_display=True
    )

    # GSTIN: J3 — an embedded PAN whose 4th letter is P indicates an
    # individual/proprietorship; otherwise treat it as a business identifier.
    gstin_indices: set[int] = set()
    individual_indices: set[int] = set()
    gstin_masked: list[str] = []
    for idx, value in enumerate(values):
        m = patterns.match_gstin(value)
        if m is None:
            continue
        gstin_indices.add(idx)
        gstin_masked.append(m.masked)
        register_sample(value)
        if getattr(m, "extra", False):
            individual_indices.add(idx)
    if gstin_indices:
        all_count = len(gstin_indices)
        if individual_indices:
            ind_count = len(individual_indices)
            detail = (
                f"{all_count}/{n} samples match GSTIN with valid check character "
                f"({', '.join(gstin_masked)}); {ind_count} embed an individual/proprietorship PAN (4th letter P, J3)"
            )
            strength = "strong" if ind_count * 3 >= 2 * n else "weak"
            evidence.append(
                Evidence(
                    "V-GSTIN",
                    "value",
                    "financial",
                    strength,  # type: ignore[arg-type]
                    detail,
                )
            )
            _add_index(all_by_cat, "financial", individual_indices)
            _add_index(validated_by_cat, "financial", individual_indices)
        else:
            detail = (
                f"{all_count}/{n} samples match GSTIN with valid check character "
                f"({', '.join(gstin_masked)}); embedded PAN 4th letter is not P (business identifier, J3)"
            )
            strength = "strong" if all_count * 3 >= 2 * n else "weak"
            evidence.append(
                Evidence(
                    "V-GSTIN-BUSINESS",
                    "value",
                    "not_personal",
                    strength,  # type: ignore[arg-type]
                    detail,
                )
            )

    run_pattern("ip", "identifier", "V-IP", patterns.match_ip)
    run_pattern("bcrypt", "credential", "V-BCRYPT", patterns.match_bcrypt)
    run_pattern("argon2", "credential", "V-ARGON2", patterns.match_argon2)

    pin_token = any(
        m.token in ("pincode", "pin code", "postal code", "zip")
        for m in res.strong
    )
    if pin_token or res.ambiguous_pin:
        run_pattern(
            "pincode",
            "contact",
            "V-PIN-CODE",
            patterns.match_pincode,
            validated=False,
        )

    dob_like = (
        res.has_token("dob")
        or res.has_token("birthdate")
        or res.has_token("birth")
        or any("date of birth" in m.token or "birth date" in m.token for m in res.strong)
    )
    if dob_like:
        run_pattern(
            "date",
            "identifier",
            "V-DATE",
            lambda v: patterns.match_date(v, as_of),
            validated=False,
        )

    return evidence, all_by_cat, validated_by_cat


def _evaluate_heuristics(
    values: list[str],
    res: tokens.NameResolution,
    free_text_candidate: bool,
    strong_cats: set[str],
    weak_cats: set[str],
    as_of: _dt.date,
) -> tuple[list[Evidence], dict[str, set[int]], int]:
    n = len(values)
    evidence: list[Evidence] = []
    by_cat: dict[str, set[int]] = {}
    register_sample_vals: list[str] = []

    def add_heuristic(
        category: str, rule_id: str, detail_word: str, predicate
    ) -> None:
        indices: set[int] = set()
        for idx, value in enumerate(values):
            if predicate(value):
                indices.add(idx)
                register_sample(value)
        if not indices:
            return
        count = len(indices)
        evidence.append(
            Evidence(
                rule_id,
                "value",
                category,  # type: ignore[arg-type]
                "weak",
                f"{count}/{n} samples {detail_word}",
            )
        )
        _add_index(by_cat, category, indices)

    run_names = ((not free_text_candidate) or ("identifier" in strong_cats) or (
        "identifier" in weak_cats
    )) and not (res.location or res.ambiguous_state)
    run_address = ((not free_text_candidate) or ("contact" in strong_cats) or (
        "contact" in weak_cats
    )) and not (res.location or res.ambiguous_state)
    run_health = ((not free_text_candidate) or ("health" in strong_cats) or (
        "health" in weak_cats
    )) and not (res.location or res.ambiguous_state)

    if run_names:
        add_heuristic(
            "identifier",
            "V-NAME-HEURISTIC",
            "look like person names",
            shapes.looks_like_person_name,
        )
    if run_address:
        add_heuristic(
            "contact",
            "V-ADDRESS",
            "look like addresses",
            shapes.looks_like_address,
        )
    if run_health:
        add_heuristic(
            "health",
            "V-HEALTH-WORDS",
            "contain health words",
            shapes.has_health_word,
        )

    under18_indices: set[int] = set()
    for idx, value in enumerate(values):
        if shapes.is_under_18(value, as_of):
            under18_indices.add(idx)
            register_sample(value)
    if under18_indices:
        count = len(under18_indices)
        evidence.append(
            Evidence(
                "V-DOB-UNDER18",
                "value",
                "children",
                "strong",
                f"{count}/{n} samples are under 18 at {as_of.isoformat()}",
            )
        )
        _add_index(by_cat, "children", under18_indices)
    return evidence, by_cat, len(under18_indices)


_FREE_TEXT_DISPLAY = {
    "phone": "Indian mobile",
    "aadhaar": "Aadhaar",
    "pan": "PAN",
    "card": "card number",
    "gstin": "GSTIN",
    "email": "email address",
}

_MASKED_FREE_TEXT_KINDS = {"phone", "aadhaar", "pan", "card", "gstin"}


def _scan_free_text(values: list[str]) -> tuple[dict[str, Any], str | None]:
    """Return findings summary and a masked note string, or (summary, None)."""
    n = len(values)
    fields: dict[str, dict[str, Any]] = {}
    for idx, value in enumerate(values):
        matches = patterns.scan_text_patterns(value)
        if matches:
            register_sample(value)
        for m in matches:
            field = fields.setdefault(
                m.kind,
                {"samples": set(), "instances": 0, "masked": []},
            )
            field["samples"].add(idx)
            field["instances"] += 1
            if m.kind in _MASKED_FREE_TEXT_KINDS:
                field["masked"].append(m.masked)
    if not fields:
        return {"n": n, "fields": fields}, None
    parts: list[str] = []
    order = ["phone", "aadhaar", "pan", "card", "gstin", "email"]
    for kind in order:
        if kind not in fields:
            continue
        f = fields[kind]
        sample_count = len(f["samples"])
        display = _FREE_TEXT_DISPLAY.get(kind, kind)
        if kind in _MASKED_FREE_TEXT_KINDS:
            parts.append(
                f"{f['instances']} {display} number(s) ({', '.join(f['masked'])}) "
                f"in {sample_count}/{n} samples"
            )
        else:
            parts.append(f"{f['instances']} {display}(s) in {sample_count}/{n} samples")
    note = "Free text contains PII: " + "; ".join(parts)
    return {"n": n, "fields": fields, "parts": parts}, note


def _choose_by_priority(categories: list[str] | set[str]) -> str | None:
    if not categories:
        return None
    for c in _CATEGORY_PRIORITY:
        if c in categories:
            return c
    return sorted(categories)[0]


def _choose_value_category(value_sets: dict[str, set[int]], n: int, min_third: bool = True) -> str | None:
    qualifies: list[str] = []
    for cat, idxs in value_sets.items():
        if cat == "not_personal":
            continue
        if not idxs:
            continue
        if min_third and len(idxs) * 3 < n:
            continue
        qualifies.append(cat)
    if not qualifies:
        return None
    # Prefer higher coverage, then category priority.
    best_count = max(len(value_sets[c]) for c in qualifies)
    top = [c for c in qualifies if len(value_sets[c]) == best_count]
    return _choose_by_priority(top)


def _evidence_text(evidence: list[Evidence]) -> str:
    return "; ".join(f"{e.rule_id}: {e.detail}" for e in evidence)


def classify_column(
    col: Column,
    values: list[str],
    policy: Policy,
    decision: Decision | None,
    as_of: _dt.date,
    *,
    table_has_samples: bool,
    table_has_children_context: bool,
) -> Classification:
    n = len(values)
    samples_present = n > 0
    res = tokens.resolve(col.name)
    family = _type_family(col.sql_type)
    free_text_candidate = family == "free_text"

    evidence: list[Evidence] = []
    notes: list[str] = []

    # 1. Type evidence
    if family == "inet":
        evidence.append(
            Evidence(
                "T-INET",
                "type",
                "identifier",
                "strong",
                "SQL type inet/cidr indicates an IP address column",
            )
        )
    dob_like_tokens = (
        res.has_token("dob") or res.has_token("birthdate") or res.has_token("birth")
    )
    if family in ("numeric", "boolean", "timestamp") and not dob_like_tokens:
        rule = {
            "numeric": "T-NUMERIC",
            "boolean": "T-BOOLEAN",
            "timestamp": "T-TIMESTAMP",
        }[family]
        evidence.append(
            Evidence(
                rule,
                "type",
                "not_personal",
                "against",
                f"{family} type is evidence against contact, free-text and name shapes",
            )
        )

    # 2. Name evidence
    strong_cats_set: set[str] = set()
    weak_cats_set: set[str] = set()
    for m in res.strong:
        cat = m.category
        if cat == "not_personal":
            rule = "N-NOTPERSONAL"
            detail = f"name {m.kind} '{m.token}'"
        else:
            rule = f"N-{cat.upper()}-STRONG"
            detail = f"name {m.kind} '{m.token}'"
            strong_cats_set.add(cat)
        evidence.append(
            Evidence(rule, "name", cat, "strong", detail)  # type: ignore[arg-type]
        )
    for m in res.weak:
        cat = m.category
        rule = f"N-{cat.upper()}-WEAK"
        evidence.append(
            Evidence(rule, "name", cat, "weak", f"name token '{m.token}'")  # type: ignore[arg-type]
        )
        weak_cats_set.add(cat)
    if res.location:
        evidence.append(
            Evidence(
                "N-LOCATION",
                "name",
                "not_personal",
                "weak",
                "location: personal only in combination; see README",
            )
        )
    for tok in res.children_context:
        evidence.append(
            Evidence(
                "N-CHILDREN-CONTEXT",
                "context",
                "children",
                "weak",
                f"children-context token '{tok}'",
            )
        )

    # Foreign-key / people-link judgment call (J1).
    if _is_people_link(col, res):
        if config.PEOPLE_FK_PERSONAL:
            evidence.append(
                Evidence(
                    "N-PEOPLE-LINK",
                    "context",
                    "identifier",
                    "strong",
                    "reference to a people table or user identifier (J1: treated as personal)",
                )
            )
            strong_cats_set.add("identifier")
        else:
            evidence.append(
                Evidence(
                    "N-PEOPLE-LINK",
                    "context",
                    "not_personal",
                    "strong",
                    "reference to a people table (J1: treated as not personal)",
                )
            )
    nonpeople_fk = _nonpeople_fk_table(col)
    if nonpeople_fk is not None:
        evidence.append(
            Evidence(
                "N-FK-NONPEOPLE",
                "context",
                "not_personal",
                "strong",
                f"foreign key to non-people table '{nonpeople_fk}'",
            )
        )

    strong_notpersonal = any(m.category == "not_personal" for m in res.strong) or (
        nonpeople_fk is not None
    ) or (
        _is_people_link(col, res) and not config.PEOPLE_FK_PERSONAL
    )
    strong_non_ft = [
        c
        for c in _CATEGORY_PRIORITY
        if c in strong_cats_set and c not in ("not_personal", "free_text_pii")
    ]
    strong_ft = "free_text_pii" in strong_cats_set
    weak_cats = [c for c in _CATEGORY_PRIORITY if c in weak_cats_set]

    category: Category = "not_personal"
    confidence: str = "low"
    review_status: str = "needs_review"

    # ------------------------------------------------------------------
    # No samples: low confidence best guess, unless a human decided.
    # ------------------------------------------------------------------
    if not samples_present:
        if table_has_samples and table_has_children_context and dob_like_tokens:
            category = "children"
            confidence = "medium"
            review_status = "needs_review"
            notes.append("No samples for this column; children-context table")
            notes.append("Can hold under-18s: verifiable parental consent required")
            notes.append(_tbd(policy.children_note))
        else:
            review_status = "needs_review"
            confidence = "low"
            if strong_notpersonal:
                category = "not_personal"
            elif strong_non_ft:
                category = strong_non_ft[0]  # type: ignore[assignment]
            elif strong_ft:
                category = "free_text_pii"
            elif weak_cats:
                category = weak_cats[0]  # type: ignore[assignment]
            elif res.location:
                category = "not_personal"
            else:
                category = "not_personal"
            notes.append("No samples available for this column; best guess from name and type only.")
        under18_count = 0
        value_all: dict[str, set[int]] = {}
    else:
        # 3. Value evidence
        pat_ev, pat_all, pat_validated = _evaluate_patterns(values, col, res, as_of)
        heur_ev, heur_all, under18_count = _evaluate_heuristics(
            values, res, free_text_candidate, strong_cats_set, weak_cats_set, as_of
        )
        evidence.extend(pat_ev)
        evidence.extend(heur_ev)
        business_gstin = any(e.rule_id == "V-GSTIN-BUSINESS" for e in pat_ev)
        if business_gstin:
            strong_notpersonal = True
            notes.append(
                "Business GSTIN: embedded PAN 4th letter is not P; treated as not personal (J3)."
            )
        value_all: dict[str, set[int]] = {}
        for mapping in (pat_all, heur_all):
            for cat, idxs in mapping.items():
                _add_index(value_all, cat, idxs)

        def count_for(cat: str, mapping: dict[str, set[int]] | None = None) -> int:
            src = value_all if mapping is None else mapping
            return len(src.get(cat, set()))

        def ge2(cat: str, mapping: dict[str, set[int]] | None = None) -> bool:
            return count_for(cat, mapping) * 3 >= 2 * n

        def ge1(cat: str, mapping: dict[str, set[int]] | None = None) -> bool:
            return count_for(cat, mapping) * 3 >= n

        # A. Free-text handling.
        free_text_branch = (
            not strong_non_ft
            and (
                strong_ft
                or "free_text_pii" in weak_cats_set
                or (free_text_candidate and not strong_notpersonal)
            )
        )
        if free_text_branch:
            summary, note_text = _scan_free_text(values)
            evidence.append(
                Evidence(
                    "T-FREE-TEXT",
                    "type",
                    "free_text_pii",
                    "weak",
                    "free-text candidate SQL type",
                )
            )
            if note_text:
                note_text = note_text
                notes.append(note_text)
                evidence.append(
                    Evidence(
                        "V-FREETEXT-PII",
                        "value",
                        "free_text_pii",
                        "weak",
                        note_text,
                    )
                )
                category = "free_text_pii"
                confidence = "medium"
                review_status = "needs_review"
            else:
                notes.append(
                    "Free text with no PII found in samples; may contain personal data."
                )
                evidence.append(
                    Evidence(
                        "V-FREETEXT-PII",
                        "value",
                        "free_text_pii",
                        "weak",
                        f"0/{n} samples contain recognized PII patterns",
                    )
                )
                category = "free_text_pii"
                confidence = "low"
                review_status = "needs_review"

        # B. Strong name token for a non-free-text personal category.
        elif strong_non_ft:
            primary = strong_non_ft[0]  # type: ignore[assignment]
            if ge2(primary):
                category = primary
                confidence = "high"
                review_status = "auto"
            elif ge1(primary):
                category = primary
                confidence = "medium"
                review_status = "needs_review"
                notes.append(
                    f"Name suggests {primary}; values support it on {count_for(primary)}/{n} samples."
                )
            else:
                other = _choose_value_category(value_all, n)
                if other is not None and other != primary:
                    category = other  # type: ignore[assignment]
                    confidence = "medium"
                    review_status = "needs_review"
                    notes.append(
                        f"Conflict: name suggests {primary} but values look like {other}; sent to review."
                    )
                else:
                    category = primary
                    confidence = "medium"
                    review_status = "needs_review"
                    notes.append(
                        f"Name suggests {primary}; no sample evidence on at least 1/3 of samples."
                    )

        # C. Strong not-personal token / non-people FK.
        elif strong_notpersonal:
            pii_categories = [
                c
                for c in value_all
                if c != "not_personal" and value_all.get(c)
            ]
            if pii_categories:
                pii_cat = _choose_by_priority(pii_categories)
                category = pii_cat  # type: ignore[assignment]
                confidence = "medium"
                review_status = "needs_review"
                notes.append(
                    f"Conflict: strong not-personal name/type but samples contain {pii_cat}-like values; sent to review."
                )
            else:
                category = "not_personal"
                confidence = "high"
                review_status = "auto"

        else:
            # D. No strong personal/not-personal name token.
            validated_high = [
                c for c in pat_validated if ge2(c, pat_validated)
            ]
            if validated_high:
                best = _choose_value_category(
                    {c: pat_validated[c] for c in validated_high}, n
                )
                category = (best or validated_high[0])  # type: ignore[assignment]
                confidence = "high"
                review_status = "auto"
            elif res.location:
                category = "not_personal"
                confidence = "medium"
                review_status = "auto"
            elif weak_cats:
                weak_primary = weak_cats[0]
                if ge2(weak_primary):
                    category = weak_primary  # type: ignore[assignment]
                    confidence = "high"
                    review_status = "auto"
                else:
                    other = _choose_value_category(value_all, n)
                    if other is not None:
                        category = other  # type: ignore[assignment]
                        confidence = "medium"
                        review_status = "needs_review"
                        if other != weak_primary:
                            notes.append(
                                f"Weak name token suggests {weak_primary}; values look like {other}; sent to review."
                            )
                        else:
                            notes.append(
                                f"Values support {other} on {count_for(other)}/{n} samples; sent to review."
                            )
                    else:
                        category = weak_primary  # type: ignore[assignment]
                        confidence = "low"
                        review_status = "needs_review"
                        notes.append(
                            f"Name token suggests {weak_primary}; no sample evidence."
                        )
            else:
                if res.ambiguous_state:
                    state_like = sum(
                        1 for v in values if v.strip().lower() in config.INDIAN_STATES
                    )
                    if state_like * 3 >= 2 * n:
                        category = "not_personal"
                        confidence = "medium"
                        review_status = "auto"
                        evidence.append(
                            Evidence(
                                "N-LOCATION",
                                "name",
                                "not_personal",
                                "weak",
                                "location: personal only in combination; see README (state values)",
                            )
                        )
                    else:
                        category = "not_personal"
                        confidence = "high"
                        review_status = "auto"
                        evidence.append(
                            Evidence(
                                "N-STATE-WORKFLOW",
                                "name",
                                "not_personal",
                                "weak",
                                "state values look like workflow states; samples decide",
                            )
                        )
                elif res.ambiguous_pin and ge2("contact", pat_all):
                    category = "contact"
                    confidence = "high"
                    review_status = "auto"
                else:
                    value_only = _choose_value_category(value_all, n)
                    if value_only is not None:
                        category = value_only  # type: ignore[assignment]
                        confidence = "medium"
                        review_status = "needs_review"
                        notes.append(
                            f"Value evidence only ({count_for(value_only)}/{n} samples); sent to review."
                        )
                    else:
                        category = "not_personal"
                        confidence = "low"
                        review_status = "needs_review"
                        notes.append("No rule matched; sent to review.")
                        if res.ambiguous_pin:
                            notes.append("Name token 'pin' is ambiguous between card PIN and PIN code.")

        # 5. Children rule: under-18 date of birth.
        if under18_count > 0 and dob_like_tokens:
            category = "children"
            confidence = "high"
            review_status = "auto"
            notes.append("Can hold under-18s: verifiable parental consent required")
            notes.append(_tbd(policy.children_note))

    # 6. Human decision overrides the automatic call.
    if decision is not None:
        if decision.personal == "yes":
            category = decision.category  # type: ignore[assignment]
        else:
            category = "not_personal"
        confidence = "high"
        review_status = "human_decision"
        note = redact_text(decision.note)
        detail = f"human decision by {decision.decided_by} on {decision.decided_on}: {note}"
        evidence.insert(
            0,
            Evidence(
                "H-DECISION",
                "human",
                category,
                "strong",
                detail,
            ),
        )
        if (
            decision.sql_type
            and decision.sql_type.strip().lower() != col.sql_type.strip().lower()
        ):
            notes.append(
                f"type changed since decision (was {decision.sql_type}, now {col.sql_type}); re-check"
            )

    # 7. Policy fields and per-column overrides.
    cp = policy.for_category(category)
    harm_tier = _tbd(cp.harm_tier)
    needs_notice = _tbd(cp.needs_notice)
    retention_months = _tbd(cp.retention_months)
    retention_why = _tbd(cp.retention_why)
    override = policy.overrides_for(col.table, col.name)
    if "harm_tier" in override:
        harm_tier = _tbd(override["harm_tier"])
    if "retention_months" in override:
        retention_months = _tbd(override["retention_months"])
    if "retention_why" in override:
        retention_why = _tbd(override["retention_why"])
    if decision is not None:
        if decision.retention_months is not None and str(decision.retention_months).strip() != "":
            retention_months = str(decision.retention_months).strip()
        if decision.retention_why is not None and str(decision.retention_why).strip() != "":
            retention_why = str(decision.retention_why).strip()

    # Register all long cells from columns that end up personal.
    if category != "not_personal":
        for v in values:
            if len(v) >= 6:
                register_sample(v)

    # Mask and redact all free-text fields before they leave the engine.
    safe_evidence = [
        replace(e, detail=redact_text(e.detail)) for e in evidence
    ]
    safe_notes = [redact_text(n) for n in notes if n]
    safe_retention_why = redact_text(retention_why)

    return Classification(
        column=col,
        category=category,
        confidence=confidence,  # type: ignore[arg-type]
        evidence=safe_evidence,
        harm_tier=harm_tier,
        needs_notice=needs_notice,
        retention_months=retention_months,
        retention_why=safe_retention_why,
        review_status=review_status,  # type: ignore[arg-type]
        notes=safe_notes,
        samples_seen=n,
    )


def classify_all(
    schema: SchemaResult,
    samples: SampleData,
    policy: Policy,
    decisions: list[Decision],
    as_of: _dt.date,
    *,
    schema_name: str = "schema.sql",
    samples_name: str = "samples",
    policy_name: str = "policy.yml",
    decisions_name: str = "decisions.yml",
) -> MapResult:
    dec_map = {}
    for d in decisions:
        dec_map[(d.table.lower(), d.column.lower())] = d
    existing_keys = {(c.table.lower(), c.name.lower()) for c in schema.columns}
    stale = [
        d
        for key, d in dec_map.items()
        if key not in existing_keys
    ]
    stale.sort(key=lambda d: (d.table.lower(), d.column.lower()))

    # Determine which tables have a children-context column.
    table_children: dict[str, bool] = {
        t.lower(): False for t in schema.tables
    }
    for col in schema.columns:
        res = tokens.resolve(col.name)
        if res.children_context:
            table_children[col.table.lower()] = True

    classifications: list[Classification] = []
    applied = 0
    for col in schema.columns:
        key = (col.table.lower(), col.name.lower())
        decision = dec_map.get(key)
        if decision is not None:
            applied += 1
        values = samples.get(col.table, col.name)
        cls = classify_column(
            col,
            values,
            policy,
            decision,
            as_of,
            table_has_samples=samples.has_table_samples(col.table),
            table_has_children_context=table_children.get(col.table.lower(), False),
        )
        classifications.append(cls)

    # J8: tables that hold a children column get a note on every other
    # personal column (and optionally inherit children policy values).
    child_tables = {
        c.column.table.lower()
        for c in classifications
        if c.category == "children"
    }
    children_cp = policy.for_category("children")
    for cls in classifications:
        if (
            cls.column.table.lower() in child_tables
            and cls.category not in ("not_personal", "children")
        ):
            note = "Table holds data about under-18s; see children note"
            if note not in cls.notes:
                cls.notes.append(note)
            if (
                policy.j8_children_table == "inherit"
                and cls.review_status != "human_decision"
            ):
                cls.harm_tier = _tbd(children_cp.harm_tier)
                cls.needs_notice = _tbd(children_cp.needs_notice)
                cls.retention_months = _tbd(children_cp.retention_months)
                cls.retention_why = redact_text(_tbd(children_cp.retention_why))

    # Optional combination note: location field plus an identifier-category
    # name column in the same table.
    table_notes: dict[str, list[str]] = {}
    for table in schema.tables:
        table_cls = [
            c for c in classifications
            if c.column.table.lower() == table.lower()
        ]
        name_col = None
        for cls in table_cls:
            if cls.category == "identifier":
                r = tokens.resolve(cls.column.name)
                if r.has_token("name"):
                    name_col = cls
                    break
        if name_col is None:
            continue
        for cls in table_cls:
            if cls.category != "not_personal":
                continue
            is_location = any(e.rule_id == "N-LOCATION" for e in cls.evidence)
            if not is_location:
                continue
            note = (
                f"Not personal alone; combined with {name_col.column.name} "
                "in this table it forms part of a personal record."
            )
            if note not in cls.notes:
                cls.notes.append(note)
            table_note = (
                "Location fields are not personal alone; combined with "
                f"{name_col.column.name} in this table they form part of a personal record."
            )
            bucket = table_notes.setdefault(table, [])
            if table_note not in bucket:
                bucket.append(table_note)

    return MapResult(
        columns=list(schema.columns),
        classifications=classifications,
        tables=list(schema.tables),
        stale_decisions=stale,
        as_of=as_of,
        schema_name=schema_name,
        samples_name=samples_name,
        policy_name=policy_name,
        decisions_name=decisions_name,
        applied_decisions=applied,
        policy_unanswered=policy.unanswered,
        warnings=list(schema.warnings) + list(samples.warnings),
        table_notes=table_notes,
    )
