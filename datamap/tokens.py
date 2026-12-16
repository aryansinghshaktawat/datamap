"""Column-name tokenizer and keyword dictionary (section 8 of PLAN.md)."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from . import config


def tokenize(name: str) -> list[str]:
    s = str(name).replace('"', "")
    s = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", s)
    s = re.sub(r"(?<=[A-Z])(?=[A-Z][a-z])", " ", s)
    s = re.sub(r"(?<=[A-Za-z])(?=\d)", " ", s)
    s = re.sub(r"(?<=\d)(?=[A-Za-z])", " ", s)
    parts = re.split(r"[^A-Za-z0-9]+", s)
    return [p.lower() for p in parts if p]


def _out_category(cat: str) -> str:
    return "free_text_pii" if cat == "free_text" else cat


@dataclass(frozen=True)
class TokenMatch:
    category: str
    strength: str
    token: str
    kind: str


@dataclass
class NameResolution:
    tokens: list[str]
    strong: list[TokenMatch] = field(default_factory=list)
    weak: list[TokenMatch] = field(default_factory=list)
    location: list[str] = field(default_factory=list)
    children_context: list[str] = field(default_factory=list)
    ambiguous_pin: bool = False
    ambiguous_state: bool = False

    def strong_matches(self, category: str) -> list[TokenMatch]:
        return [m for m in self.strong if m.category == category]

    def weak_matches(self, category: str) -> list[TokenMatch]:
        return [m for m in self.weak if m.category == category]

    def strong_categories(self) -> list[str]:
        seen: list[str] = []
        for m in self.strong:
            if m.category not in seen:
                seen.append(m.category)
        return seen

    def weak_categories(self) -> list[str]:
        seen: list[str] = []
        for m in self.weak:
            if m.category not in seen:
                seen.append(m.category)
        return seen

    def has_token(self, token: str) -> bool:
        return token.lower() in self.tokens


def _build_phrases() -> list[tuple[tuple[str, ...], str, str]]:
    entries: list[tuple[tuple[str, ...], str, str]] = []
    for raw_cat, phrases in config.STRONG_PHRASES.items():
        cat = _out_category(raw_cat)
        for phrase in phrases:
            toks = tuple(phrase.split())
            entries.append((toks, cat, phrase))
    entries.sort(key=lambda e: (-len(e[0]), -len(e[2]), e[2]))
    return entries


_PHRASES = _build_phrases()


def resolve(name: str) -> NameResolution:
    toks = tokenize(name)
    res = NameResolution(tokens=toks)
    n = len(toks)
    covered: set[int] = set()

    # Phrases first, longest first.
    for phrase_toks, cat, phrase_text in _PHRASES:
        plen = len(phrase_toks)
        if plen == 0 or plen > n:
            continue
        for start in range(0, n - plen + 1):
            if any(i in covered for i in range(start, start + plen)):
                continue
            if tuple(toks[start : start + plen]) == phrase_toks:
                res.strong.append(
                    TokenMatch(cat, "strong", phrase_text, "phrase")
                )
                covered.update(range(start, start + plen))
                break

    # Entity-qualified "name" (event name, product name, file name, company name).
    for i in range(n - 1):
        if toks[i + 1] == "name" and toks[i] in config.ENTITY_NAME_QUALIFIERS:
            if i not in covered and (i + 1) not in covered:
                res.strong.append(
                    TokenMatch(
                        "not_personal",
                        "strong",
                        f"{toks[i]} name",
                        "entity_name",
                    )
                )
                covered.update({i, i + 1})

    # is_* / has_* wildcards.
    if n >= 2 and toks[0] in ("is", "has") and 0 not in covered:
        res.strong.append(
            TokenMatch("not_personal", "strong", f"{toks[0]} *", "wildcard")
        )
        covered.update(range(n))

    # Exact "id".
    if toks == ["id"] and 0 not in covered:
        res.strong.append(TokenMatch("not_personal", "strong", "id", "token"))
        covered.add(0)

    # Single tokens, not already covered by a phrase/wildcard.
    for i, tok in enumerate(toks):
        if i in covered:
            continue
        for raw_cat, token_set in config.STRONG_TOKENS.items():
            if tok in token_set:
                res.strong.append(
                    TokenMatch(_out_category(raw_cat), "strong", tok, "token")
                )
        for raw_cat, token_set in config.WEAK_TOKENS.items():
            if tok in token_set:
                res.weak.append(
                    TokenMatch(_out_category(raw_cat), "weak", tok, "token")
                )
        if tok == "pin":
            res.ambiguous_pin = True
        if tok == "state":
            res.ambiguous_state = True

    # Context and location are recorded from all tokens, even covered ones.
    for tok in toks:
        if tok in config.LOCATION_TOKENS and tok not in res.location:
            res.location.append(tok)
        if tok in config.CHILDREN_CONTEXT_TOKENS and tok not in res.children_context:
            res.children_context.append(tok)

    # De-duplicate while preserving order.
    def _dedupe(items: list[TokenMatch]) -> list[TokenMatch]:
        seen: set[tuple[str, str, str, str]] = set()
        out: list[TokenMatch] = []
        for m in items:
            key = (m.category, m.strength, m.token, m.kind)
            if key not in seen:
                seen.add(key)
                out.append(m)
        return out

    res.strong = _dedupe(res.strong)
    res.weak = _dedupe(res.weak)
    return res
