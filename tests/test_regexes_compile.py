import re

import pytest

from datamap import patterns

PATTERNS = [(name, value) for name, value in vars(patterns).items() if name.endswith("_RE")]


@pytest.mark.parametrize("name,pattern", PATTERNS or [("NONE_YET_RE", "")])
def test_regex_compiles(name, pattern):
    re.compile(pattern if isinstance(pattern, str) else pattern.pattern)
