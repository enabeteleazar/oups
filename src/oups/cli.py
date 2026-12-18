"""Interface en ligne de commande."""
from __future__ import annotations

import argparse
import os
import sys
from typing import List, Optional

from . import __version__
from .core import Correction, get_corrections, load_rules, run_command
from .rules import command_typo
from .shell import snippet


def _style(code: str, text: str) -> str:
    return f"\033[{code}m{text}\033[0m" if sys.stderr.isatty() else text


def eprint(*args) -> None:
    print(*args, file=sys.stderr)


def _ask(prompt: str) -> Optional[str]:
    try:
        with open("/dev/tty") as tty:
            sys.stderr.write(prompt)
            sys.stderr.flush()
            return tty.readline()
    except (OSError, KeyboardInterrupt, EOFError):
        return None


def choose(corrections, yes: bool) -> Optional[str]:
    first = corrections[0]
    if yes:
        eprint(_style("1", "→ " + first.command))
        return first.command

    if len(corrections) == 1:
        prompt = (
            _style("1", "→ " + first.command)
            + _style("2", f"  ({first.rule})")
            + "\n  [Entrée = exécuter, n = annuler] "
        )
        answer = _ask(prompt)
        if answer is None:
            eprint("oups : pas de terminal pour confirmer (utilise --yes ou OUPS_YES=1).")
            return None
        return first.command if answer.strip().lower() in ("", "o", "y", "oui", "yes") else None

    for i, c in enumerate(corrections, 1):
        eprint(f"  {i}) {_style('1', c.command)}  {_style('2', '(' + c.rule + ')')}")
    answer = _ask("  Choix [1-%d, Entrée = 1, n = annuler] " % len(corrections))
    if answer is None:
        eprint("oups : pas de terminal pour confirmer (utilise --yes ou OUPS_YES=1).")
        return None
    answer = answer.strip().lower()
    if answer == "":
        return first.command
    if answer.isdigit() and 1 <= int(answer) <= len(corrections):
        return corrections[int(answer) - 1].command
    return None


def cmd_fix(args) -> int:
    script = " ".join(args.command).strip()
    if not script:
        eprint("oups : aucune commande à corriger.")
        return 2
    result = run_command(script, args.timeout)
    if result is None:
        eprint(f"oups : la commande n'a pas fini en {args.timeout:g} s, abandon.")
        return 1
    if result.returncode == 0:
        eprint("oups : la dernière commande n'a pas échoué (code 0), rien à corriger.")
        return 1
    corrections = get_corrections(result, load_rules())
    if not corrections:
        eprint("oups : aucune correction trouvée.")
        return 1
    if args.dry_run:
        for c in corrections:
            eprint(f"{c.command}    ({c.rule})")
        return 1  # rien sur stdout : le shell n'exécute rien
    chosen = choose(corrections, args.yes)
    if chosen is None:
        return 1
    print(chosen)  # stdout = la commande que le shell va exécuter
    return 0


def cmd_init(args) -> int:
    shell = args.shell or os.path.basename(os.environ.get("SHELL", "bash"))
    if shell not in ("bash", "zsh"):
        shell = "bash"
    print(snippet(shell, args.alias, auto=not args.no_auto))
    return 0


def cmd_auto(args) -> int:
    """Appelé par le handler « command not found » : imprime le nom du programme à lancer."""
    mode = os.environ.get("OUPS_AUTO", "1")
    if mode == "0":
        return 1
    word = args.word
    cands = command_typo.ranked(word)[:3]
    if not cands:
        return 1
    top = cands[0]
    if (
        mode != "ask"
        and len(word) >= 3
        and command_typo.is_confident(cands)
        and top.name not in command_typo.DANGEROUS
    ):
        eprint(_style("1", f"oups : {word} → {top.name}"))
        print(top.name)
        return 0
    chosen = choose([Correction(c.name, "command_typo") for c in cands], yes=False)
    if chosen is None:
        return 1
    print(chosen)
    return 0


def cmd_rules(_args) -> int:
    for rule in load_rules():
        print(f"{rule.priority:>4}  {rule.name:<20} {rule.doc}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="oups", description="Corrige et relance la dernière commande en erreur.")
    parser.add_argument("--version", action="version", version=f"oups {__version__}")
    sub = parser.add_subparsers(dest="action")

    p_fix = sub.add_parser("fix", help="corrige une commande qui a échoué")
    p_fix.add_argument("-y", "--yes", action="store_true", default=bool(os.environ.get("OUPS_YES")),
                       help="exécute la 1re correction sans demander")
    p_fix.add_argument("-n", "--dry-run", action="store_true", help="affiche les corrections sans rien exécuter")
    p_fix.add_argument("-t", "--timeout", type=float, default=float(os.environ.get("OUPS_TIMEOUT", "15")),
                       help="durée max (s) de la relance pour lire l'erreur")
    p_fix.add_argument("command", nargs="*", help="la commande fautive")
    p_fix.set_defaults(func=cmd_fix)

    p_init = sub.add_parser("init", help="affiche la fonction shell à charger dans .bashrc / .zshrc")
    p_init.add_argument("shell", nargs="?", choices=["bash", "zsh"])
    p_init.add_argument("--alias", default="fk", help="nom de la fonction (défaut : fk)")
    p_init.add_argument("--no-auto", action="store_true",
                        help="ne pas installer le mode automatique « command not found »")
    p_init.set_defaults(func=cmd_init)

    p_auto = sub.add_parser("auto", help="(interne) corrige un nom de commande introuvable")
    p_auto.add_argument("word")
    p_auto.set_defaults(func=cmd_auto)

    p_rules = sub.add_parser("rules", help="liste les règles disponibles")
    p_rules.set_defaults(func=cmd_rules)
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not getattr(args, "func", None):
        parser.print_help()
        return 2
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
