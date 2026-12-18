#!/usr/bin/env bash
# Installation locale (sans root, sans dépendance) : ~/.local/share/oups + ~/.local/bin/oups
set -euo pipefail

SRC="$(cd "$(dirname "$0")" && pwd)"
DEST="${OUPS_HOME:-$HOME/.local/share/oups}"
BIN="$HOME/.local/bin"

command -v python3 >/dev/null || { echo "python3 est requis." >&2; exit 1; }

mkdir -p "$DEST" "$BIN"
rm -rf "$DEST/src"
cp -r "$SRC/src" "$DEST/src"

cat > "$BIN/oups" <<LAUNCHER
#!/usr/bin/env python3
import sys
sys.path.insert(0, "$DEST/src")
from oups.cli import main
sys.exit(main())
LAUNCHER
chmod +x "$BIN/oups"

case "$(basename "${SHELL:-bash}")" in
  zsh) shell_name=zsh; rc="$HOME/.zshrc" ;;
  *)   shell_name=bash; rc="$HOME/.bashrc" ;;
esac

# (ré)écrit le bloc : retire l'ancien, puis ajoute PATH + chargement dans le bon ordre
touch "$rc"
sed -i -e '/# oups :/d' -e '/oups init/d' -e '/# oups-path/d' "$rc"
{
  echo
  echo "# oups : corrige et relance la dernière commande en erreur (tape fk)"
  echo 'case ":$PATH:" in *":$HOME/.local/bin:"*) ;; *) export PATH="$HOME/.local/bin:$PATH" ;; esac  # oups-path'
  echo "eval \"\$(oups init $shell_name)\""
} >> "$rc"
echo "Bloc oups écrit dans $rc"

echo "Installé. Ouvre un nouveau terminal (ou : source $rc), puis tape fk après une erreur."
