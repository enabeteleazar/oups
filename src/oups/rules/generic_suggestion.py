"""Outils qui proposent eux-mêmes une correction (« Did you mean ... », cargo, pip, ...)."""
import difflib
import re

from ..core import replace_word

priority = 150
_PATTERNS = [
    re.compile(r"[Dd]id you mean[^\n`'\"]*[`'\"]([\w.:-]+)[`'\"]"),
    re.compile(r"[Dd]id you mean(?: this)?\?\s*\n\s+([\w.:-]+)"),
    re.compile(r"maybe you meant [\"'`]([\w.:-]+)[\"'`]"),
    re.compile(r"[Pp]erhaps you meant [\"'`]([\w.:-]+)[\"'`]"),
]


def _suggestions(text):
    out = []
    for pattern in _PATTERNS:
        for m in pattern.finditer(text):
            if m.group(1) not in out:
                out.append(m.group(1))
    return out


def match(cmd):
    return cmd.returncode != 0 and bool(_suggestions(cmd.output))


def get_new_commands(cmd):
    tokens = cmd.parts[1:]
    results = []
    for sugg in _suggestions(cmd.output)[:3]:
        if sugg in tokens or not tokens:
            continue
        best = max(tokens, key=lambda t: difflib.SequenceMatcher(None, t, sugg).ratio())
        if difflib.SequenceMatcher(None, best, sugg).ratio() >= 0.5:
            results.append(replace_word(cmd.script, best, sugg))
    return results
