"""Règles de correction.

Chaque module de ce dossier est une règle. Il définit :
  - priority (int, facultatif) : plus petit = testé en premier ;
  - match(cmd) -> bool : la règle s'applique-t-elle à cette erreur ?
  - get_new_commands(cmd) -> list[str] : commandes corrigées proposées.
Il suffit de déposer un nouveau fichier ici pour ajouter une règle.
"""
