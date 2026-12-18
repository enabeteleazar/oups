"""Permission refusée : relance la commande avec sudo."""
import re
import shlex

priority = 500
_DENIED = re.compile(
    r"permission denied|operation not permitted|must be (?:run as )?root|"
    r"are you root|requires root|eacces",
    re.I,
)


def match(cmd):
    parts = cmd.parts
    return (
        cmd.returncode != 0
        and bool(parts)
        and parts[0] != "sudo"
        and bool(_DENIED.search(cmd.output))
    )


def get_new_commands(cmd):
    # redirections, pipes, && : il faut un shell sous sudo
    if re.search(r"[<>|&;]|\$\(", cmd.script):
        return ["sudo bash -c " + shlex.quote(cmd.script)]
    return ["sudo " + cmd.script]
