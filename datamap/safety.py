"""Masking, redaction, registry, leak gate and error reporting."""

from __future__ import annotations

import os
import re
import sys
import traceback
from pathlib import Path
from typing import Any

# Process-global registry of raw sample values that must never appear in output.
SAMPLE_REGISTRY: set[str] = set()
# Alias matching the name used in the plan.
SampleRegistry = SAMPLE_REGISTRY

# Every console line written through say() is collected here for the leak gate.
CONSOLE_LOG: list[str] = []


def clear_registry() -> None:
    SAMPLE_REGISTRY.clear()


def clear_console_log() -> None:
    CONSOLE_LOG.clear()


def register_sample(value: str) -> None:
    if value:
        SAMPLE_REGISTRY.add(value)


def mask_last4(value: str) -> str:
    """Return an ellipsis plus the last four alphanumeric characters."""
    chars = [c for c in str(value) if c.isalnum()]
    if len(chars) <= 4:
        return "…" + "*" * len(chars)
    return "…" + "".join(chars[-4:])


def _replace_spans(text: str, spans: list[tuple[int, int, str]]) -> str:
    if not spans:
        return text
    spans = sorted(spans, key=lambda s: (s[0], -(s[1] - s[0])))
    out: list[str] = []
    cursor = 0
    for start, end, replacement in spans:
        if start < cursor:
            continue
        out.append(text[cursor:start])
        out.append(replacement)
        cursor = end
    out.append(text[cursor:])
    return "".join(out)


def redact_text(text: Any) -> str:
    """Mask any raw identifier in text and replace registered sample values."""
    if text is None:
        return ""
    s = str(text)
    # Lazy import avoids a circular import (patterns imports mask_last4).
    try:
        from . import patterns
    except Exception:
        patterns = None  # type: ignore[assignment]
    if patterns is not None:
        # Order: card, Aadhaar, GSTIN, PAN, mobile, email; then registry.
        s = patterns.redact_patterns_in_text(s, mask_last4)
    # Replace longer registry values first; only values of 6+ characters.
    for value in sorted(SAMPLE_REGISTRY, key=len, reverse=True):
        if len(value) >= 6 and value in s:
            s = s.replace(value, "[redacted]")
    return s


def say(message: Any, *, err: bool = False) -> None:
    """Single console output path; always applies redact_text."""
    text = redact_text(message)
    CONSOLE_LOG.append(text)
    print(text, file=sys.stderr if err else sys.stdout)


def console_text() -> str:
    return "\n".join(CONSOLE_LOG)


class LeakGateError(SystemExit):
    """Raised with exit code 3 after outputs are deleted by the leak gate."""

    def __init__(self, message: str = "leak gate tripped"):
        super().__init__(3)
        self.message = message


def _why_leak(text: str) -> bool:
    """Return True if text contains an unmasked identifier or registered value."""
    # Registry values verbatim (6+ chars).
    for value in SAMPLE_REGISTRY:
        if len(value) >= 6 and value in text:
            return True
    try:
        from . import patterns
    except Exception:
        return False
    if patterns.find_unmasked_phone(text):
        return True
    if patterns.find_unmasked_aadhaar(text):
        return True
    if patterns.find_unmasked_card(text):
        return True
    if patterns.find_unmasked_pan_or_gstin(text):
        return True
    return False


def leak_gate(paths: list[Path], console: str) -> None:
    """Fail if any output file or console text contains an unmasked identifier."""
    for path in paths:
        try:
            content = Path(path).read_text(encoding="utf-8", errors="replace")
        except OSError:
            content = ""
        if content.startswith("\ufeff"):
            content = content[1:]
        if _why_leak(content):
            for p in paths:
                try:
                    Path(p).unlink(missing_ok=True)
                except OSError:
                    pass
            print(
                f"LEAK GATE: unmasked identifier in {Path(path).name}; outputs removed",
                file=sys.stderr,
            )
            raise LeakGateError("leak gate tripped")
    if _why_leak(console or ""):
        for p in paths:
            try:
                Path(p).unlink(missing_ok=True)
            except OSError:
                pass
        print(
            "LEAK GATE: unmasked identifier in console; outputs removed",
            file=sys.stderr,
        )
        raise LeakGateError("leak gate tripped")


def install_excepthook(debug: bool = False) -> None:
    """Install a redacting sys.excepthook that exits 4."""

    def _hook(exc_type, exc, tb):
        name = getattr(exc_type, "__name__", "Exception")
        msg = redact_text(str(exc))
        print(f"datamap: internal error {name}: {msg}", file=sys.stderr)
        if debug:
            for line in traceback.format_exception(exc_type, exc, tb):
                print(redact_text(line), file=sys.stderr, end="")
        sys.stderr.flush()
        os._exit(4)

    sys.excepthook = _hook
