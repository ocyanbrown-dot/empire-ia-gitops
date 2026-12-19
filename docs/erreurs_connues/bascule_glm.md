# Erreurs connues : rôle bascule_glm

Base d'erreurs connues, [R-15]. Écrite le 19/12 05:40Z (issue #219) quand Molecule a rejoué le lot glm seul. Sources :
journal de la CI de la PR 262 (Molecule, lot glm), documentation d'ansible.builtin.copy (le dossier de destination doit
exister).

| # | panne connue | cause | versions touchées | nous touche ? (oui ou non, pourquoi) | gravité | probabilité | difficulté à la voir venir | réglage posé avant l'installation | test rouge qui la détecte | source |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | « Destination directory .../.config/systemd/user does not exist » | le rôle écrit ses unités sans créer leur dossier ; un rôle d'un autre lot le créait avant lui | toutes | oui : lot glm seul en CI le 19/12 | 3 | 2 | 3 | le rôle crée le dossier des unités lui-même | tests/test_molecule_parallele.py | journal de la CI, PR 262 |
