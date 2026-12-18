"""Commande introuvable (code 127) : propose le programme le plus proche du PATH."""
import difflib
import re
import shutil
from dataclasses import dataclass

from ..core import executables_in_path, osa_distance, replace_word

priority = 200
_PREFIX = {"sudo", "time", "nohup", "env", "exec", "command"}
# À distance égale, les commandes courantes passent avant les autres.
_COMMON = {
    "ls", "cd", "cat", "cp", "mv", "rm", "mkdir", "rmdir", "touch", "grep", "find", "git",
    "python3", "pip", "pip3", "node", "npm", "pnpm", "docker", "make", "sudo", "apt", "ssh",
    "scp", "curl", "wget", "tar", "unzip", "zip", "chmod", "chown", "nano", "vim", "less",
    "head", "tail", "echo", "ps", "kill", "top", "df", "du", "systemctl", "journalctl",
    "cargo", "rustc", "man", "which", "pwd", "clear", "sed", "awk", "sort", "diff",
}
# Jamais lancées automatiquement : une mauvaise devinette ferait des dégâts.
DANGEROUS = {
    "rm", "dd", "shred", "kill", "killall", "pkill", "reboot", "shutdown", "poweroff",
    "halt", "mv", "chmod", "chown", "mkfs", "fdisk", "parted", "wipefs", "truncate",
}


@dataclass
class Candidate:
    name: str
    dist: int
    swap: bool
    common: bool


def _command_word(cmd):
    for part in cmd.parts:
        if part in _PREFIX or part.startswith("-") or re.match(r"\w+=", part):
            continue
        return part
    return None


def ranked(word):
    """Programmes du PATH proches de `word`, du plus probable au moins probable."""
    names = executables_in_path()
    out, seen = [], set()

    # 1) inversions de deux lettres adjacentes (sl -> ls, gti -> git)
    for i in range(len(word) - 1):
        swapped = word[:i] + word[i + 1] + word[i] + word[i + 2:]
        if swapped != word and swapped in names and swapped not in seen:
            seen.add(swapped)
            out.append(Candidate(swapped, 1, True, swapped in _COMMON))

    # 2) lettre en trop / manquante / différente
    limit = 1 if len(word) <= 4 else 2
    scored = []
    for name in names:
        if name in seen or abs(len(name) - len(word)) > limit:
            continue
        dist = osa_distance(word, name)
        if 0 < dist <= limit:
            ratio = difflib.SequenceMatcher(None, word, name).ratio()
            scored.append((dist, name not in _COMMON, -ratio, name))
    scored.sort()
    out += [Candidate(n, d, False, n in _COMMON) for d, _nc, _r, n in scored]
    return out[:5]


def is_confident(cands):
    """Peut-on lancer le 1er candidat sans demander ?"""
    if not cands:
        return False
    if len(cands) == 1:
        return True
    first, second = cands[0], cands[1]
    if first.swap and not second.swap:
        return True
    if first.dist < second.dist:
        return True
    return first.common and not second.common and first.dist == second.dist


def match(cmd):
    word = _command_word(cmd)
    return (
        cmd.returncode == 127
        and word is not None
        and len(word) >= 2
        and "/" not in word
        and shutil.which(word) is None
    )


def get_new_commands(cmd):
    word = _command_word(cmd)
    return [replace_word(cmd.script, word, c.name) for c in ranked(word)[:3]]
