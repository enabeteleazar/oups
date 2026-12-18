"""mkdir : dossier parent manquant -> ajoute -p."""
from ..core import replace_word

priority = 300


def match(cmd):
    parts = cmd.parts
    return (
        bool(parts)
        and parts[0] == "mkdir"
        and "-p" not in parts
        and "cannot create directory" in cmd.output
        and "No such file or directory" in cmd.output
    )


def get_new_commands(cmd):
    return [replace_word(cmd.script, "mkdir", "mkdir -p")]
