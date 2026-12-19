# Erreurs connues : rôle inventaire_maison (module ansible.builtin.find d'ansible-core)

Base d'erreurs connues, [R-15]. Écrite le 19/12 06:40Z (issue #19, chantier zéro maison) avant d'ajouter ~/empire-ia/vole
et /opt/porte aux dossiers lus. Sources lues : doc du module ansible.builtin.find (options depth, recurse, paths,
file_type), filtre Jinja reject('search'), etat/pieces_maison.md du 19/12 00:29, etat/inventaire/vole.txt.

| # | panne connue | cause | versions touchées | nous touche ? (oui ou non, pourquoi) | gravité | probabilité | difficulté à la voir venir | réglage posé avant l'installation | test rouge qui la détecte | source |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Les scripts des dépôts officiels copiés sous vole/ (PrefectHQ__prefect, stanfordnlp__dspy…) comptés comme pièces maison | vole/ mêle nos pièces et des dépôts officiels copiés | notre installation | oui : etat/inventaire/vole.txt liste 20 dépôts « propriétaire__dépôt » | 3 | 5 | 1 | regex `/vole/[^/]+__[^/]+/` dans inventaire_maison_vole_ecartes, appliquée par reject('search') | tests/test_maison_familles_vole.py | notre installation |
| 2 | Parcours de milliers de fichiers des venvs à chaque passage (CPU du VPS, plafond 30 %) | find descend sans limite par défaut (doc : « Default is unlimited depth ») | ansible-core 2.x | oui : vole/_venvs pèse plusieurs Gio | 3 | 4 | 2 | depth: 2 (inventaire_maison_vole_profondeur) ; _venvs, .venv*, node_modules écartés | tests/test_maison_familles_vole.py | doc ansible.builtin.find |
| 3 | Dossier absent sur une machine (/opt/porte n'existe que sur le VPS) | find reçoit un chemin inexistant | ansible-core 2.x | oui sur la tour et le client Linux du portable | 1 | 5 | 1 | find ne fait pas échouer la tâche pour un chemin absent (le chemin est sauté avec un avertissement) ; rien n'est ajouté à la liste | relecture du passage de la tour (etat/pieces_maison.md, section tour) | doc ansible.builtin.find |
| 4 | Pièce comptée dans une mauvaise famille | le premier motif de docs/PIECES_MAISON.md qui correspond gagne (`routeur_*` attrapait routeur_semantique.py) | notre installation | oui : corrigé, motifs précis placés en tête du tableau | 2 | 3 | 3 | motifs `routeur_semantique*`, `eau_cause*`, `generer_masque*`, `masque_gitleaks*`, `pointer*`, `porte_proxy*` avant les motifs larges | tests/test_maison_familles_vole.py | notre installation |

Pannes rencontrées après l'installation (la base reste vivante) :

| date | panne | cause trouvée | ajoutée au rôle et au test |
|---|---|---|---|
