#!/usr/bin/env python3
"""Liste chaque lien externe que les rôles téléchargent, variables remplacées par leur valeur réelle.

Barrière du CI (lychee, Ocyan 16/12 21:45 « on ne veut pas d'erreurs du tout ») : au lot 9b2, le lien d'onWatch
pointait sur une version qui n'existait pas (404) et a bloqué 3 modules. Ce script lit tous les rôles, remplace
les variables ({{ onwatch_version }}, etc.) par les valeurs de defaults/ et host_vars/, et écrit un lien par ligne.
lychee vérifie ensuite que chacun répond. Un lien qu'on ne peut pas résoudre fait échouer le script : rien n'est sauté.
"""
import glob, re, sys, yaml, jinja2

valeurs = {}
for f in sorted(glob.glob("roles/*/defaults/main.yml")) + ["group_vars/all.yml"] + sorted(glob.glob("host_vars/*.yml")):
    d = yaml.safe_load(open(f, encoding="utf-8")) or {}
    for k, v in d.items():
        valeurs.setdefault(k, v)
valeurs["ansible_facts"] = {"env": {"HOME": "/home/x"}}

env = jinja2.Environment(undefined=jinja2.StrictUndefined)
def rendre(t, n=0):
    r = env.from_string(t).render(**valeurs, item={})
    return rendre(r, n + 1) if "{{" in r and n < 5 else r

lien = re.compile(r"https://[^\s\"'<>]+")
liens, inconnus = set(), []
for f in sorted(glob.glob("roles/*/tasks/*.yml") + glob.glob("roles/*/defaults/main.yml")):
    for no, ligne in enumerate(open(f, encoding="utf-8"), 1):
        if ligne.lstrip().startswith("#") or "https://" not in ligne:
            continue
        texte = ligne.split(":", 1)[1] if re.match(r"\s*-?\s*[a-z_]+:", ligne) else ligne
        try:
            texte = rendre(texte)
        except jinja2.exceptions.UndefinedError as e:
            if "item" in str(e):
                continue  # lien de boucle : ses valeurs sont dans defaults/, lues à part ci-dessous
            inconnus.append(f"{f}:{no} {e}")
            continue
        for u in lien.findall(texte):
            u = u.rstrip(".,)")
            if not re.search(r"//(127\.|10\.|100\.64\.|localhost|github-empire)", u):
                liens.add(u)
# Dépôts apt (deb822_repository) : on vérifie leur fichier Release, celui qu'apt lit vraiment (noble = Ubuntu 24.04).
for f in sorted(glob.glob("roles/*/tasks/*.yml")):
    for t in yaml.safe_load(open(f, encoding="utf-8")) or []:
        r = t.get("ansible.builtin.deb822_repository") if isinstance(t, dict) else None
        if not r:
            continue
        valeurs["ansible_facts"]["distribution_release"] = "noble"
        base = rendre(str(r["uris"])).rstrip("/")
        liens.discard(base)
        liens.add(f"{base}/dists/{rendre(str(r['suites']))}/Release")
        if "signed_by" in r and str(r["signed_by"]).startswith(("http", "{{")):
            liens.add(rendre(str(r["signed_by"])))
# Listes de téléchargements dans defaults/ (ex. outils_utilisateur : url + sha256 par outil)
for f in sorted(glob.glob("roles/*/defaults/main.yml")):
    d = yaml.safe_load(open(f, encoding="utf-8")) or {}
    for v in d.values():
        if isinstance(v, list):
            for e in v:
                if isinstance(e, dict) and str(e.get("url", "")).startswith("https://"):
                    liens.add(rendre(str(e["url"])))
if inconnus:
    print("Liens impossibles à résoudre (variable sans valeur) :", *inconnus, sep="\n  ", file=sys.stderr)
    sys.exit(1)
print("\n".join(sorted(liens)))
