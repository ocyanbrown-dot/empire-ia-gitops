#!/usr/bin/env python3
"""Liste chaque lien externe que les rôles téléchargent, variables remplacées par leur valeur réelle.

Barrière du CI (lychee, Ocyan 16/12 21:45 « on ne veut pas d'erreurs du tout ») : au lot 9b2, le lien d'onWatch
pointait sur une version qui n'existait pas (404) et a bloqué 3 modules. Ce script lit tous les rôles, remplace
les variables ({{ onwatch_version }}, etc.) par les valeurs de defaults/ et host_vars/, et écrit un lien par ligne.
lychee vérifie ensuite que chacun répond. Un lien qu'on ne peut pas résoudre fait échouer le script : rien n'est sauté.
"""
import glob, os, re, sys, yaml, jinja2

# [R-28] (Ocyan 20/12 18:39Z) : LIENS_ROLES = rôles touchés par la PR (« * » ou absent = tous, fin de chapitre ; vide =
# aucun).
# Les valeurs viennent toujours de tous les defaults ; seuls les liens des rôles touchés sont listés.
_roles = os.environ.get("LIENS_ROLES", "*").split()
def du_role(f):
    return "*" in _roles or f.split("/")[1] in _roles

valeurs = {}
for f in sorted(glob.glob("roles/*/defaults/main.yml")) + ["group_vars/all.yml"] + sorted(glob.glob("host_vars/*.yml")):
    d = yaml.safe_load(open(f, encoding="utf-8")) or {}
    for k, v in d.items():
        valeurs.setdefault(k, v)
valeurs["ansible_facts"] = {"env": {"HOME": "/home/x"}}

env = jinja2.Environment(undefined=jinja2.StrictUndefined)
def rendre(t, n=0, item=None):
    r = env.from_string(t).render(**valeurs, item=item if item is not None else {})
    return rendre(r, n + 1, item) if "{{" in r and n < 5 else r

lien = re.compile(r"https://[^\s\"'<>]+")
liens, inconnus = set(), []
for f in filter(du_role, sorted(glob.glob("roles/*/tasks/*.yml") + glob.glob("roles/*/defaults/main.yml"))):
    for no, ligne in enumerate(open(f, encoding="utf-8"), 1):
        if ligne.lstrip().startswith("#") or "https://" not in ligne:
            continue
        texte = ligne.split(":", 1)[1] if re.match(r"\s*-?\s*[a-z_]+:", ligne) else ligne
        try:
            texte = rendre(texte)
        except jinja2.exceptions.UndefinedError as e:
            if "item" in str(e) or "item." in texte:
                continue  # lien de boucle : rendu élément par élément plus bas (liens_de_boucle)
            inconnus.append(f"{f}:{no} {e}")
            continue
        for u in lien.findall(texte):
            u = u.rstrip(".,)")
            # Notre dépôt privé (api.github.com/repos/ocyanbrown-dot/...) répond 404 sans jeton : ce n'est pas un téléchargement,
            # c'est une lecture avec le jeton d'Ocyan, vérifiée à chaque passage par etat/coordination.txt (API 200 ou non).
            # Même cas pour le dépôt privé empire-ia-journal (clone avec le jeton, sonde Gatus journal-prive-charge) ;
            # « http.https://github.com/.extraheader » est le nom d'une clé de git config, pas une adresse (issue #171).
            if not re.search(r"//(127\.|10\.|100\.64\.|localhost|github-empire|api\.github\.com/repos/ocyanbrown-dot/"
                             r"|github\.com/ocyanbrown-dot/empire-ia-journal|github\.com/\.extraheader)", u):
                # 17/12 (#42) : l'API de GitHub répond 403 à lychee sans jeton (limite de débit), même quand la release existe.
                # Même vérification sur la page publique de la release, qui ne dépend pas de cette limite.
                u = re.sub(r"^https://api\.github\.com/repos/([^/]+/[^/]+)/releases/tags/", r"https://github.com/\1/releases/tag/", u)
                liens.add(u)
# Dépôts apt (deb822_repository) : pas vérifiés par lychee, mais par apt lui-même (option --apt), sur Ubuntu 24.04
# comme le VPS : même fichier source, même clé, même « apt-get update », et le paquet doit exister dans le dépôt.
# C'est le seul contrôle qui ne se trompe pas : un dépôt peut ne publier qu'InRelease, ou changer d'adresse.
depots = []
valeurs["ansible_facts"]["distribution_release"] = "noble"
def aplatir(liste):
    """Tâches dans l'ordre d'exécution, y compris celles d'un block, rescue ou always (16/12 : le dépôt Falco passé dans
    un block n'était plus vu comme un dépôt apt, et lychee le testait comme une page web)."""
    for t in liste or []:
        if isinstance(t, dict) and any(k in t for k in ("block", "rescue", "always")):
            for k in ("block", "rescue", "always"):
                yield from aplatir(t.get(k))
        else:
            yield t


for f in filter(du_role, sorted(glob.glob("roles/*/tasks/*.yml"))):
    taches = list(aplatir(yaml.safe_load(open(f, encoding="utf-8"))))
    for i, t in enumerate(taches):
        r = t.get("ansible.builtin.deb822_repository") if isinstance(t, dict) else None
        if not r:
            continue
        base = rendre(str(r["uris"])).rstrip("/")
        cle = rendre(str(r.get("signed_by", "")))
        liens.discard(base)
        liens.discard(cle)
        paquets = []
        for t2 in taches[i + 1:]:
            a = t2.get("ansible.builtin.apt") if isinstance(t2, dict) else None
            if a and a.get("name"):
                n = a["name"]
                paquets = [rendre(str(x)) for x in (n if isinstance(n, list) else [n])]
                break
        depots.append({"nom": rendre(str(r["name"])), "uri": base, "suite": rendre(str(r["suites"])),
                       "comp": rendre(str(r.get("components", "main"))), "arch": str(r.get("architectures", "amd64")),
                       "cle": cle, "paquets": paquets, "role": f})
# Liens de boucle (17/12, rôle verite : url = ".../{{ item.depot }}/...v{{ item.version }}/...") : chaque élément
# de la liste de la boucle est rendu, pour que lychee vérifie le vrai lien de chaque version, pas un lien sauté.
def chaines(v):
    if isinstance(v, str):
        yield v
    elif isinstance(v, dict):
        for x in v.values():
            yield from chaines(x)
    elif isinstance(v, list):
        for x in v:
            yield from chaines(x)


for f in filter(du_role, sorted(glob.glob("roles/*/tasks/*.yml"))):
    for t in aplatir(yaml.safe_load(open(f, encoding="utf-8"))):
        if not isinstance(t, dict) or not isinstance(t.get("loop"), str):
            continue
        textes = [c for k, v in t.items() if k not in ("loop", "name") for c in chaines(v) if "https://" in c and "item" in c]
        if not textes:
            continue
        try:
            elements = env.compile_expression(t["loop"].strip()[2:-2].strip())(**valeurs)
        except Exception as e:  # noqa: BLE001
            inconnus.append(f"{f} boucle {t.get('name')} : {e}")
            continue
        for el in elements or []:
            for c in textes:
                try:
                    for u in lien.findall(rendre(c, item=el)):
                        liens.add(u.rstrip(".,)"))
                except jinja2.exceptions.UndefinedError as e:
                    inconnus.append(f"{f} boucle {t.get('name')} : {e}")
if "--apt" in sys.argv:
    for d in depots:
        print("\t".join([d["nom"], d["uri"], d["suite"], d["comp"], d["arch"], d["cle"], " ".join(d["paquets"])]))
    sys.exit(0)
# Listes de téléchargements dans defaults/ (ex. outils_utilisateur : url + sha256 par outil)
for f in filter(du_role, sorted(glob.glob("roles/*/defaults/main.yml"))):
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
