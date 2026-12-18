#!/usr/bin/env python3
"""Garde CI (18/12, code 2 de la tour) : role_path est un chemin du CONTRÔLEUR. Une tâche command/shell qui y lance
un fichier s'exécute sur l'hôte visé, où ce chemin n'existe pas dès que la tour applique au VPS (rc 127). Refusée,
sauf si elle tourne sur le contrôleur (delegate_to: localhost) ou seulement quand l'hôte est le contrôleur
(when qui compare à gitops_controleur). ansible.builtin.script copie le fichier : accepté.
Usage : chemins_controleur.py [fichiers...]   (sans argument : roles/*/tasks, roles/*/handlers, site.yml, taches)
        chemins_controleur.py --tester         (un échantillon fautif doit être refusé, un bon accepté)"""
import glob
import sys
import tempfile

import yaml

MODULES = {"command", "shell", "ansible.builtin.command", "ansible.builtin.shell",
           "ansible.legacy.command", "ansible.legacy.shell"}


def chaines(v):
    if isinstance(v, str):
        yield v
    elif isinstance(v, list):
        for x in v:
            yield from chaines(x)
    elif isinstance(v, dict):
        for x in v.values():
            yield from chaines(x)


def taches(liste):
    for t in liste or []:
        if not isinstance(t, dict):
            continue
        for cle in ("block", "rescue", "always", "tasks", "pre_tasks", "post_tasks", "handlers"):
            if isinstance(t.get(cle), list):
                yield from taches(t[cle])
        yield t


def fautes(chemin):
    doc = yaml.safe_load(open(chemin, encoding="utf-8"))
    for t in taches(doc if isinstance(doc, list) else []):
        mod = next((m for m in MODULES if m in t), None)
        if not mod or not any("role_path" in c for c in chaines(t[mod])):
            continue
        if str(t.get("delegate_to", "")) in ("localhost", "127.0.0.1"):
            continue
        if any("gitops_controleur" in c for c in chaines(t.get("when", []))):
            continue
        yield f"{chemin} : « {t.get('name', '?')} » lance un fichier de role_path sur l'hôte visé"


def principal(fichiers):
    ko = [f for c in fichiers for f in fautes(c)]
    for f in ko:
        print(f"::error title=chemin du contrôleur::{f} (delegate_to: localhost, ou ansible.builtin.script)")
    return 1 if ko else 0


def tester():
    mauvais = "- name: essai\n  ansible.builtin.command:\n    argv: [bash, \"{{ role_path }}/files/x.sh\"]\n"
    bon = mauvais + "  delegate_to: localhost\n"
    res = []
    for texte in (mauvais, bon):
        with tempfile.NamedTemporaryFile("w", suffix=".yml", delete=False) as f:
            f.write(texte)
        res.append(len(list(fautes(f.name))))
    if res != [1, 0]:
        print(f"FAUX garde des chemins du contrôleur : {res}")
        return 1
    print("CHEMINS_CONTROLEUR_TESTER_OK")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--tester"]:
        sys.exit(tester())
    f = sys.argv[1:] or sorted(glob.glob("roles/*/tasks/*.yml") + glob.glob("roles/*/handlers/*.yml")
                               + glob.glob("taches/*.yml") + ["site.yml"])
    r = principal(f)
    if r == 0:
        print("CHEMINS_CONTROLEUR_OK")
    sys.exit(r)
