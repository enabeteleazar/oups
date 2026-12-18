"""Git : `git push` sans branche amont -> `git push --set-upstream origin <branche>`."""
import re

priority = 100
_LINE = re.compile(r"git push --set-upstream \S+ \S+")


def match(cmd):
    return "has no upstream branch" in cmd.output and bool(_LINE.search(cmd.output))


def get_new_commands(cmd):
    return [_LINE.search(cmd.output).group(0)]
