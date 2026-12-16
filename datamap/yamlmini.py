"""YAML subset: block maps, block lists, quoted/bare scalars, [] and {}, comments.
Bare scalars are always strings. Errors carry a line number and never echo values."""
import json
import re


class YamlError(ValueError):
    def __init__(self, line: int, message: str) -> None:
        super().__init__(f"line {line}: {message}")


_PAIR_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_\-]{0,63}\s{0,4}:(\s|$)")


def _strip_comment(line: str) -> str:
    quote, k = None, 0
    while k < len(line):
        ch = line[k]
        if quote:
            if quote == '"' and ch == "\\":
                k += 2
                continue
            if ch == quote:
                quote = None
        elif ch in "\"'":
            quote = ch
        elif ch == "#" and (k == 0 or line[k - 1] in " \t"):
            return line[:k]
        k += 1
    return line


def _scalar(s: str, n: int):
    if s == "[]":
        return []
    if s == "{}":
        return {}
    if s[0] == '"':
        if len(s) < 2 or s[-1] != '"':
            raise YamlError(n, "unterminated double-quoted string")
        try:
            return json.loads(s)
        except json.JSONDecodeError:
            raise YamlError(n, "invalid double-quoted string") from None
    if s[0] == "'":
        if len(s) < 2 or s[-1] != "'":
            raise YamlError(n, "unterminated single-quoted string")
        return s[1:-1].replace("''", "'")
    return s


def _is_item(text: str) -> bool:
    return text == "-" or text.startswith("- ")


def _block(lines, i):
    if _is_item(lines[i][2]):
        return _list(lines, i, lines[i][1])
    return _map(lines, i, lines[i][1])


def _map(lines, i, indent):
    out = {}
    while i < len(lines) and lines[i][1] == indent and not _is_item(lines[i][2]):
        n, _, text = lines[i]
        if not _PAIR_RE.match(text):
            raise YamlError(n, "expected 'key: value'")
        key, _, rest = text.partition(":")
        key, rest = key.strip(), rest.strip()
        if key in out:
            raise YamlError(n, f"duplicate key '{key}'")
        i += 1
        if rest:
            out[key] = _scalar(rest, n)
        elif i < len(lines) and lines[i][1] > indent:
            out[key], i = _block(lines, i)
        elif i < len(lines) and lines[i][1] == indent and _is_item(lines[i][2]):
            out[key], i = _list(lines, i, indent)
        else:
            out[key] = None
    if i < len(lines) and lines[i][1] > indent:
        raise YamlError(lines[i][0], "unexpected indentation")
    return out, i


def _list(lines, i, indent):
    out = []
    while i < len(lines) and lines[i][1] == indent and _is_item(lines[i][2]):
        n, _, text = lines[i]
        rest = text[1:].strip()
        if not rest:
            i += 1
            if i < len(lines) and lines[i][1] > indent:
                item, i = _block(lines, i)
            else:
                item = None
        elif _PAIR_RE.match(rest):
            lines[i] = (n, indent + 2, rest)
            item, i = _map(lines, i, indent + 2)
        else:
            item = _scalar(rest, n)
            i += 1
        out.append(item)
    return out, i


def parse(text: str):
    lines = []
    for n, raw in enumerate(text.splitlines(), 1):
        body = _strip_comment(raw).rstrip()
        if not body.strip():
            continue
        lead = body[: len(body) - len(body.lstrip(" \t"))]
        if "\t" in lead:
            raise YamlError(n, "tabs are not allowed for indentation")
        lines.append((n, len(lead), body.strip()))
    if not lines:
        return {}
    value, i = _block(lines, 0)
    if i != len(lines):
        raise YamlError(lines[i][0], "unexpected content")
    return value


def dump_decisions(decisions: list[dict]) -> str:
    """Writes decisions.yml with every string double-quoted, so it always re-parses."""
    out = ["decisions:"] if decisions else ["decisions: []"]
    order = ["table", "column", "personal", "category", "note", "decided_by",
             "decided_on", "sql_type", "retention_months", "retention_why"]
    for d in decisions:
        first = True
        for key in order:
            if d.get(key) in (None, ""):
                continue
            prefix = "  - " if first else "    "
            out.append(f"{prefix}{key}: {json.dumps(str(d[key]), ensure_ascii=False)}")
            first = False
    return "\n".join(out) + "\n"
