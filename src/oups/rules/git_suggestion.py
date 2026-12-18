"""Git : applique la sous-commande proposée par « The most similar command is ... »."""
import re

from ..core import replace_word

priority = 100
_WRONG = re.compile(r"git: '([^']+)' is not a git command")


def match(cmd):
    return bool(_WRONG.search(cmd.output)) and "most similar command" in cmd.output


def get_new_commands(cmd):
    wrong = _WRONG.search(cmd.output).group(1)
    tail = cmd.output.split("most similar command", 1)[1]
    lines = tail.splitlines()[1:]
    suggestions = [l.strip() for l in lines if l[:1].isspace() and l.strip()]
    return [replace_word(cmd.script, wrong, s) for s in suggestions]
