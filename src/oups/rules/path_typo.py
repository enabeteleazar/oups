"""Fichier ou dossier introuvable : corrige la faute de frappe (cd Documets -> cd Documents)."""
import difflib
import os
import re

from ..core import replace_word

priority = 300


def _best(component, entries):
    lowered = {e.lower(): e for e in entries}
    if component.lower() in lowered:
        return lowered[component.lower()]
    close = difflib.get_close_matches(component, entries, n=1, cutoff=0.7)
    return close[0] if close else None


def _fix_path(path):
    home = os.path.expanduser("~")
    expanded = os.path.expanduser(path)
    if os.path.exists(expanded):
        return None
    absolute = expanded.startswith("/")
    current = "/" if absolute else "."
    fixed = []
    for comp in [c for c in expanded.split("/") if c]:
        if os.path.exists(os.path.join(current, comp)):
            fixed.append(comp)
            current = os.path.join(current, comp)
            continue
        try:
            entries = os.listdir(current)
        except OSError:
            return None
        match = _best(comp, entries)
        if match is None:
            return None
        fixed.append(match)
        current = os.path.join(current, match)
    result = ("/" if absolute else "") + "/".join(fixed)
    if path.startswith("~") and result.startswith(home):
        result = "~" + result[len(home):]
    if path.endswith("/") and not result.endswith("/"):
        result += "/"
    return result


def _quote(path):
    import shlex

    return path if re.fullmatch(r"[\w@%+=:,./~-]+", path) else shlex.quote(path)


def match(cmd):
    return cmd.returncode != 0 and "no such file or directory" in cmd.output.lower()


def get_new_commands(cmd):
    results = []
    for token in cmd.parts[1:]:
        if token.startswith("-") or "://" in token or token not in cmd.output:
            continue
        fixed = _fix_path(token)
        if fixed and fixed != token:
            results.append(replace_word(cmd.script, token, _quote(fixed)))
    return results
