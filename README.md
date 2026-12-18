# oups

Tu tapes une commande avec une faute, elle échoue : tape `fk`, **oups** trouve la correction et la relance.

```
$ git flo init
git: 'flo' is not a git command. See 'git --help'.
The most similar command is
        flow
$ fk
→ git flow init   (git_suggestion)
  [Entrée = exécuter, n = annuler]
```

Python 3.8+, aucune dépendance. Testé avec bash ; la fonction zsh est fournie mais non testée.

## Mode automatique (v0.2)

Sur un « command not found », `oups` corrige et **lance tout seul** la bonne commande, sans `fk` :

```
$ lss -d /tmp
oups : lss → ls
/tmp
```

- Lancement direct seulement si la correction est **évidente** (inversion de lettres, ou une seule commande courante proche, mot de 3 lettres ou plus).
- Sinon (plusieurs choix possibles), une liste s'affiche et tu choisis.
- **Jamais en direct** pour les commandes dangereuses (`rm`, `mv`, `dd`, `kill`, `chmod`, `reboot`…) : confirmation obligatoire.
- Sans risque de double exécution : la commande n'avait pas tourné.
- `export OUPS_AUTO=0` désactive, `export OUPS_AUTO=ask` demande toujours confirmation.
- Ne couvre que les programmes inconnus. Les autres erreurs (`git flo`, permission refusée, mauvais chemin…) restent pour `fk`.

## Installation

```bash
./install.sh
```

Copie le programme dans `~/.local/share/oups`, crée `~/.local/bin/oups` et ajoute
`eval "$(oups init bash)"` (ou zsh) à ton `.bashrc` / `.zshrc`. Rouvre le terminal.

## Utilisation

| Commande | Effet |
|---|---|
| `fk` | corrige la dernière commande en erreur, demande confirmation, l'exécute |
| `oups fix -y "<cmd>"` | corrige `<cmd>` sans demander |
| `oups fix -n "<cmd>"` | affiche les corrections possibles, n'exécute rien |
| `oups rules` | liste les règles |
| `oups init bash --alias oups` | change le nom de la fonction (défaut : `fk`) |

Variables : `OUPS_YES=1` (jamais de confirmation), `OUPS_TIMEOUT=15` (secondes).

Plusieurs corrections possibles : une liste numérotée s'affiche, Entrée = la première.

## Comment ça marche

1. La fonction shell `fk` prend la dernière commande de l'historique.
2. `oups` la **relance** (stdin fermé, messages en anglais) pour lire le code retour et l'erreur.
3. Chaque règle de `src/oups/rules/` dit si elle reconnaît l'erreur et propose une commande corrigée.
4. La correction est exécutée par **ton shell** (`eval`) : `cd`, alias et fonctions marchent.

## Règles incluses

| Règle | Cas |
|---|---|
| `git_suggestion` | `git flo` → `git flow` (suggestion de git) |
| `git_push_upstream` | `git push` sans amont → `--set-upstream origin <branche>` |
| `generic_suggestion` | « Did you mean… » : cargo, pip, et tout outil qui suggère |
| `command_typo` | `sl` → `ls`, `grpe` → `grep`, `python` → `python3` |
| `path_typo` | `cd Documets` → `cd Documents`, `cat fichier` mal écrit, casse |
| `mkdir_p` | `mkdir a/b/c` → `mkdir -p a/b/c` |
| `sudo` | permission refusée → `sudo …` (avec `bash -c` si redirection/pipe) |

## Ajouter une règle

Crée `src/oups/rules/ma_regle.py` :

```python
"""Description courte affichée par `oups rules`."""
priority = 400                      # petit = testé en premier

def match(cmd):                     # cmd.script, .stdout, .stderr, .output, .returncode, .parts
    return "address already in use" in cmd.output

def get_new_commands(cmd):
    return ["fuser -k 8000/tcp && " + cmd.script]
```

Relance `./install.sh` pour la copier. Une règle qui plante est ignorée.

## Limites du MVP

- **La commande fautive est exécutée une 2ᵉ fois** pour lire son erreur. Elle a échoué, mais
  évite `fk` sur une commande à effets de bord partiels (`make deploy`, etc.).
- Seules les commandes inconnues sont corrigées automatiquement ; le reste passe par `fk`.
- Mode automatique zsh fourni mais non testé.
- Commandes interactives (vim, ssh…) : la relance est coupée après 15 s, sans stdin.
- Une seule faute corrigée à la fois ; historique multi-lignes non géré.

## Pistes pour la suite

- Enchaîner automatiquement `fk` quand l'erreur prouve que rien n'a tourné (ex. sous-commande git inconnue).
- Plus de règles : `apt` / paquet manquant (`command-not-found`), `docker`, `systemctl`, port occupé, `rm` sur un dossier.
- Fichier de config utilisateur (règles désactivées, confirmation par règle).
- Réécriture en Rust si le temps de démarrage Python (~50 ms) gêne.
