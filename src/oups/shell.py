"""Fonction shell (bash / zsh) qui récupère la dernière commande et exécute la correction.

La correction est exécutée par le shell courant (eval) : `cd`, les alias et les
fonctions marchent donc normalement.
"""

_TEMPLATE = r"""@ALIAS@() {
  local last="" line="" fixed="" i
  for i in 1 2 3 4 5 6 7 8 9 10 11 12; do
    line=$(fc -ln -$i -$i 2>/dev/null | sed 's/^[[:space:]]*//')
    case "$line" in
      ""|@ALIAS@|@ALIAS@\ *) continue ;;
    esac
    last=$line
    break
  done
  if [ -z "$last" ]; then
    echo "oups : historique vide." >&2
    return 1
  fi
  fixed=$(command oups fix -- "$last") || return $?
  [ -n "$fixed" ] || return 1
  @HIST@
  eval "$fixed"
}
"""


_HANDLER_BASH = r"""
# Mode automatique : « command not found » -> corrige et lance la bonne commande.
# Désactivation : export OUPS_AUTO=0   |   toujours confirmer : export OUPS_AUTO=ask
command_not_found_handle() {
  if [ "${OUPS_AUTO:-1}" = "0" ] || [ "$1" = oups ] || ! command -v oups >/dev/null 2>&1; then
    printf 'bash: %s: command not found\n' "$1" >&2
    return 127
  fi
  local fixed
  fixed=$(command oups auto "$1") || { printf 'bash: %s: command not found\n' "$1" >&2; return 127; }
  [ -n "$fixed" ] || return 127
  "$fixed" "${@:2}"
}
"""

_HANDLER_ZSH = r"""
# Mode automatique : « command not found » -> corrige et lance la bonne commande.
# Désactivation : export OUPS_AUTO=0   |   toujours confirmer : export OUPS_AUTO=ask
command_not_found_handler() {
  if [ "${OUPS_AUTO:-1}" = "0" ] || [ "$1" = oups ] || ! command -v oups >/dev/null 2>&1; then
    print -u2 "zsh: command not found: $1"
    return 127
  fi
  local fixed
  fixed=$(command oups auto "$1") || { print -u2 "zsh: command not found: $1"; return 127; }
  [ -n "$fixed" ] || return 127
  "$fixed" "${@:2}"
}
"""


def snippet(shell: str, alias: str = "fk", auto: bool = True) -> str:
    hist = 'print -s -- "$fixed"' if shell == "zsh" else 'history -s -- "$fixed"'
    out = _TEMPLATE.replace("@ALIAS@", alias).replace("@HIST@", hist)
    if auto:
        out += _HANDLER_ZSH if shell == "zsh" else _HANDLER_BASH
    return out
