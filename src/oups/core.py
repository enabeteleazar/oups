"""Noyau : exécution de la commande fautive, chargement des règles, corrections."""
from __future__ import annotations

import difflib
import importlib
import os
import pkgutil
import re
import shlex
import shutil
import subprocess
from dataclasses import dataclass
from typing import Callable, List, Optional, Set


@dataclass
class Command:
    """Une commande qui a été lancée, avec sa sortie."""

    script: str
    stdout: str = ""
    stderr: str = ""
    returncode: int = 0

    @property
    def parts(self) -> List[str]:
        try:
            return shlex.split(self.script)
        except ValueError:
            return self.script.split()

    @property
    def output(self) -> str:
        return self.stderr + "\n" + self.stdout


@dataclass
class Correction:
    command: str
    rule: str


@dataclass
class Rule:
    name: str
    priority: int
    doc: str
    match: Callable[[Command], bool]
    get_new_commands: Callable[[Command], List[str]]


def run_command(script: str, timeout: float = 15.0) -> Optional[Command]:
    """Relance `script` pour capturer l'erreur (messages en anglais, sans stdin)."""
    env = dict(os.environ)
    env.pop("LC_ALL", None)
    env["LC_MESSAGES"] = "C"
    env["LANGUAGE"] = "C"
    shell = shutil.which("bash") or "/bin/sh"
    try:
        p = subprocess.run(
            [shell, "-c", script],
            capture_output=True,
            text=True,
            errors="replace",
            env=env,
            stdin=subprocess.DEVNULL,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return None
    return Command(script, p.stdout, p.stderr, p.returncode)


def load_rules() -> List[Rule]:
    from . import rules as rules_pkg

    found = []
    for info in pkgutil.iter_modules(rules_pkg.__path__):
        mod = importlib.import_module(f"{rules_pkg.__name__}.{info.name}")
        if not (hasattr(mod, "match") and hasattr(mod, "get_new_commands")):
            continue
        doc = (mod.__doc__ or "").strip().splitlines()
        found.append(
            Rule(
                name=info.name,
                priority=getattr(mod, "priority", 1000),
                doc=doc[0] if doc else "",
                match=mod.match,
                get_new_commands=mod.get_new_commands,
            )
        )
    return sorted(found, key=lambda r: (r.priority, r.name))


def get_corrections(cmd: Command, rules: List[Rule]) -> List[Correction]:
    seen = {cmd.script.strip()}
    out: List[Correction] = []
    for rule in rules:
        try:
            if not rule.match(cmd):
                continue
            candidates = rule.get_new_commands(cmd)
        except Exception:  # une règle cassée ne doit jamais bloquer les autres
            continue
        for new in candidates:
            new = new.strip()
            if new and new not in seen:
                seen.add(new)
                out.append(Correction(new, rule.name))
    return out


# --------------------------------------------------------------------------
# Outils partagés par les règles
# --------------------------------------------------------------------------

def replace_word(script: str, old: str, new: str) -> str:
    """Remplace la 1re occurrence de `old` en tant que mot entier (pas dans un autre mot)."""
    pattern = r"(?<![\w./~-])" + re.escape(old) + r"(?![\w./-])"
    return re.sub(pattern, lambda _m: new, script, count=1)


def osa_distance(a: str, b: str) -> int:
    """Distance d'édition avec transposition (gti -> git = 1)."""
    d = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]
    for i in range(len(a) + 1):
        d[i][0] = i
    for j in range(len(b) + 1):
        d[0][j] = j
    for i in range(1, len(a) + 1):
        for j in range(1, len(b) + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            d[i][j] = min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + cost)
            if i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                d[i][j] = min(d[i][j], d[i - 2][j - 2] + 1)
    return d[-1][-1]


def executables_in_path() -> Set[str]:
    names: Set[str] = set()
    for directory in os.environ.get("PATH", "").split(os.pathsep):
        try:
            entries = os.listdir(directory)
        except OSError:
            continue
        for name in entries:
            full = os.path.join(directory, name)
            if os.path.isfile(full) and os.access(full, os.X_OK):
                names.add(name)
    return names
