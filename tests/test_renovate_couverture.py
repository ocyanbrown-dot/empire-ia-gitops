"""Couverture de Renovate (issue #21, 19/12) : chaque module que ce dépôt installe a sa version figée à un endroit que
Renovate voit, sinon personne ne sait qu'un correctif officiel existe.

Défaut trouvé le 19/12 : Renovate ne voyait que 34 des 46 modules installés par les rôles et les jobs Nomad. Les
autres avaient leur version écrite en dur dans une adresse (trufflehog, litestream et restic d'outils_utilisateur,
nomad-autoscaler), aucune version (Tailscale « latest » du portable, claude-code-router), une variable sans ligne
« # renovate: » (Mitogen), une ligne « # renovate: » séparée de sa valeur par un commentaire (FalkorDB), le nom de l'image
dans la valeur (HolmesGPT) ou une empreinte Docker dans une variable à part que Renovate ne monte pas (statsd-exporter,
exporteur de Prefect).

Ce test lit les motifs de renovate.json tels quels (ceux que Renovate applique) et vérifie, pour chaque point
d'installation des rôles (get_url, win_get_url, win_package, npm, pip, « uv tool install », images Docker, artefacts
Nomad), qu'une version que Renovate voit est derrière. Les exceptions sont listées dans EXCEPTIONS, chacune avec sa
raison, et dans docs/RENOVATE_COUVERTURE.md.
"""
import glob
import json
import os
import re

import yaml

from conftest import RACINE

# Point d'installation sans version vue par Renovate, accepté pour la raison donnée (clé : « rôle : nom de la tâche »).
EXCEPTIONS = {
    "falco : Falcosidekick, archive officielle (dernière 2.x) vérifiée par sa somme publiée":
        "adresse passée par amorcage/lot9b.sh (dernière 2.x lue chez GitHub) ; à figer quand la version qui tourne "
        "est lue sur la machine (docs/RENOVATE_COUVERTURE.md, à faire)",
    "gitops_racine : Ansible-core 2.21.7 pour root, dans son propre venv, installé seulement si chaque empreinte "
    "correspond":
        "versions dans roles/gitops_racine/files/requirements-racine.txt, lu par le gestionnaire pip_requirements "
        "intégré à Renovate",
    "repartiteur : Ansible-core dans /opt/empire-ansible (empreintes vérifiées)":
        "copie du même roles/gitops_racine/files/requirements-racine.txt (tâche précédente du rôle), lu par le "
        "gestionnaire pip_requirements intégré à Renovate",
}

TELECHARGEMENTS = re.compile(r"https://[^\s\"']*(/releases/download/|releases\.hashicorp\.com/|pkgs\.tailscale\.com/)")
VAR = re.compile(r"\{\{\s*([A-Za-z_]\w*)")


def _texte(chemin):
    with open(os.path.join(RACINE, chemin), encoding="utf-8") as f:
        return f.read()


def _motifs():
    """Motifs regex de renovate.json, convertis de la syntaxe JavaScript (?<nom>) à celle de Python (?P<nom>)."""
    cfg = json.loads(_texte("renovate.json"))
    for m in cfg.get("customManagers", []):
        fichiers = [re.compile(p.strip("/")) for p in m["managerFilePatterns"]]
        yield fichiers, [re.compile(s.replace("(?<", "(?P<")) for s in m["matchStrings"]]


def _detectees():
    """{nom de variable : (fichier, datasource, depName, valeur)} pour chaque valeur que Renovate voit."""
    vues = {}
    fichiers = [os.path.relpath(f, RACINE) for f in glob.glob(os.path.join(RACINE, "**", "*"), recursive=True)
                if os.path.isfile(f) and "/.git/" not in f]
    for motifs_fichiers, motifs in _motifs():
        for f in fichiers:
            if not any(p.search(f) for p in motifs_fichiers):
                continue
            texte = _texte(f)
            for m in (x for p in motifs for x in p.finditer(texte)):
                ligne = texte[m.start():m.end()].splitlines()[-1]
                nom = re.match(r"\s*([a-z_]+)", ligne).group(1)
                vues[nom] = (f, m.group("datasource"), m.group("depName"), m.group("currentValue"))
    return vues


def _valeurs():
    """Valeurs par défaut des rôles, de group_vars et de host_vars (la première trouvée gagne, comme liens_roles.py)."""
    v = {}
    chemins = sorted(glob.glob(os.path.join(RACINE, "roles/*/defaults/main.yml")))
    chemins += sorted(glob.glob(os.path.join(RACINE, "group_vars/*.yml")))
    chemins += sorted(glob.glob(os.path.join(RACINE, "host_vars/*.yml")))
    for c in chemins:
        for k, x in (yaml.safe_load(open(c, encoding="utf-8")) or {}).items():
            v.setdefault(k, x)
    for c in sorted(glob.glob(os.path.join(RACINE, "roles/*/tasks/*.yml"))):
        for t in _taches(yaml.safe_load(open(c, encoding="utf-8"))):
            for k, x in (t.get("ansible.builtin.set_fact") or {}).items():
                v.setdefault(k, x)
    return v


def _fermeture(texte, valeurs, vu=None):
    """Toutes les variables dont dépend un texte Jinja, en suivant les valeurs par défaut (listes et dictionnaires
    compris : une boucle sur outils_binaires dépend de chaque variable de ses éléments)."""
    vu = set() if vu is None else vu
    for n in VAR.findall(json.dumps(texte) if not isinstance(texte, str) else texte):
        if n in vu or n == "item":
            continue
        vu.add(n)
        if n in valeurs:
            _fermeture(valeurs[n], valeurs, vu)
    return vu


def _taches(liste):
    for t in liste or []:
        if isinstance(t, dict):
            yield t
            for k in ("block", "rescue", "always"):
                yield from _taches(t.get(k))


def _points_d_installation():
    """(clé, texte qui porte la version) pour chaque tâche qui installe quelque chose de l'extérieur."""
    for f in sorted(glob.glob(os.path.join(RACINE, "roles/*/tasks/*.yml"))):
        role = os.path.relpath(f, RACINE).split("/")[1]
        for t in _taches(yaml.safe_load(open(f, encoding="utf-8"))):
            cle = "%s : %s" % (role, t.get("name"))
            boucle = t.get("loop", "") or t.get("with_items", "")
            for module, champs in (("ansible.builtin.get_url", ("url",)), ("ansible.windows.win_get_url", ("url",)),
                                   ("ansible.windows.win_package", ("path",)),
                                   ("community.general.npm", ("name", "version")),
                                   ("ansible.builtin.pip", ("name", "requirements"))):
                if isinstance(t.get(module), dict):
                    texte = " ".join(str(t[module].get(c, "")) for c in champs)
                    if module == "ansible.windows.win_package" and not ("http" in texte or "{{" in texte):
                        continue
                    yield cle, texte + (" " + json.dumps(boucle) if "item" in texte else "")
            for module in ("ansible.builtin.command", "ansible.builtin.shell", "ansible.windows.win_command",
                           "ansible.windows.win_shell", "ansible.windows.win_powershell"):
                corps = t.get(module)
                corps = corps.get("cmd", corps.get("argv", corps.get("script", ""))) if isinstance(corps, dict) else corps
                if re.search(r"(pip|npm|tool) install|npm i ", json.dumps(corps or "")):
                    yield cle, json.dumps(corps)


def test_chaque_installation_a_une_version_vue_par_renovate():
    vues, valeurs = _detectees(), _valeurs()
    fautes = []
    for cle, texte in _points_d_installation():
        if cle in EXCEPTIONS:
            continue
        if not _fermeture(texte, valeurs) & set(vues):
            fautes.append("%s : aucune version vue par Renovate derrière « %s »" % (cle, texte[:160]))
    assert not fautes, "\n".join(fautes)


def test_aucune_adresse_de_telechargement_sans_variable_vue():
    """Une adresse de version (GitHub, HashiCorp, Tailscale) n'a ni « latest » ni version écrite en dur."""
    vues, valeurs = _detectees(), _valeurs()
    fautes = []
    chemins = glob.glob(os.path.join(RACINE, "roles/*/defaults/main.yml")) + glob.glob(os.path.join(RACINE, "roles/*/tasks/*.yml"))
    for c in sorted(chemins):
        for no, ligne in enumerate(open(c, encoding="utf-8"), 1):
            if ligne.lstrip().startswith("#") or not TELECHARGEMENTS.search(ligne):
                continue
            ou = "%s:%d" % (os.path.relpath(c, RACINE), no)
            if "latest" in ligne:
                fautes.append("%s : « latest » au lieu d'une version figée" % ou)
            elif not _fermeture(ligne, valeurs) & set(vues):
                fautes.append("%s : version écrite dans l'adresse, pas dans une variable vue par Renovate" % ou)
    assert not fautes, "\n".join(fautes)


def test_artefacts_nomad_par_version_vue():
    vues = _detectees()
    fautes = []
    for c in sorted(glob.glob(os.path.join(RACINE, "nomad/jobs/*.nomad.hcl"))):
        texte = open(c, encoding="utf-8").read()
        for source in re.findall(r'source\s*=\s*"([^"]+)"', texte):
            locales = set(re.findall(r"\$\{local\.(\w+)\}", source))
            if TELECHARGEMENTS.search(source) and not locales & set(vues):
                fautes.append("%s : artefact %s sans version locale vue par Renovate" % (os.path.relpath(c, RACINE), source))
    assert not fautes, "\n".join(fautes)


def test_images_docker_etiquette_et_empreinte_ensemble():
    """Une image se lance par « nom:{{ variable }} » où la variable, vue par Renovate, vaut « étiquette@sha256:… ».
    Une empreinte dans une variable à part resterait l'ancienne quand Renovate monte l'étiquette."""
    vues, valeurs = _detectees(), _valeurs()
    fautes = []
    gabarits = glob.glob(os.path.join(RACINE, "roles/*/templates/*")) + glob.glob(os.path.join(RACINE, "roles/*/tasks/*.yml"))
    gabarits += glob.glob(os.path.join(RACINE, "roles/*/defaults/main.yml"))
    refs = re.compile(r"([a-z0-9][a-z0-9./_-]*):\{\{\s*(\w+)\s*\}\}(@\{\{)?")
    for c in sorted(gabarits):
        for no, ligne in enumerate(open(c, encoding="utf-8"), 1):
            if not re.search(r"image:|docker run|docker, pull|docker pull", ligne) and not re.match(r"\s+[a-z0-9./_-]+:\{\{", ligne):
                continue
            for image, var, empreinte_a_part in refs.findall(ligne):
                ou = "%s:%d %s" % (os.path.relpath(c, RACINE), no, image)
                if empreinte_a_part:
                    fautes.append("%s : empreinte dans une variable à part" % ou)
                elif var not in vues:
                    fautes.append("%s : %s pas vue par Renovate" % (ou, var))
                elif "@sha256:" not in str(valeurs.get(var, "")):
                    fautes.append("%s : %s sans empreinte" % (ou, var))
    for nom, (f, source, dep, valeur) in sorted(vues.items()):
        if source == "docker" and (":" in valeur or "/" in valeur):
            fautes.append("%s : %s vaut « %s », Renovate y attend l'étiquette seule" % (f, nom, valeur))
    assert not fautes, "\n".join(fautes)


def test_somme_figee_suit_sa_version():
    """Une somme SHA-256 écrite en dur prouve une seule version : <outil>_sha256_version dit laquelle, et doit valoir la
    version figée. Renovate ne monte que la version : sa PR reste rouge tant que la somme officielle n'est pas relue."""
    fautes = []
    textes = {os.path.relpath(c, RACINE): open(c, encoding="utf-8").read()
              for c in glob.glob(os.path.join(RACINE, "roles/*/defaults/main.yml")) + glob.glob(os.path.join(RACINE, "nomad/jobs/*.hcl"))}
    for f, texte in sorted(textes.items()):
        valeurs = dict(re.findall(r'^\s*([a-z_0-9]+)\s*[:=]\s*"([^"]*)"', texte, re.M))
        for nom, valeur in valeurs.items():
            if nom.endswith("_sha256") and re.fullmatch(r"[0-9a-f]{64}", valeur):
                base = nom[:-len("_sha256")]
                if base + "_sha256_version" not in valeurs:
                    fautes.append("%s : %s sans %s_sha256_version" % (f, nom, base))
        for nom, valeur in valeurs.items():
            if nom.endswith("_sha256_version"):
                base = nom[:-len("_sha256_version")]
                versions = {k: v for k, v in valeurs.items()
                            if "_version" in k and not k.endswith("_sha256_version") and k.replace("_version", "") == base}
                if not versions:
                    fautes.append("%s : %s sans variable de version correspondante" % (f, nom))
                for k, v in versions.items():
                    if v != valeur:
                        fautes.append("%s : %s vaut %s mais la somme est celle de %s : relire la somme officielle"
                                      % (f, k, v, valeur))
        for m in re.finditer(r"^\s+sha256:\s*\"?([0-9a-f]{64})", texte, re.M):
            fautes.append("%s : somme %s… écrite dans une liste, pas à côté de sa version" % (f, m.group(1)[:12]))
    assert not fautes, "\n".join(fautes)


def test_tableau_de_couverture_a_jour():
    """docs/RENOVATE_COUVERTURE.md nomme chaque module que Renovate voit dans les rôles et les jobs Nomad."""
    doc = _texte("docs/RENOVATE_COUVERTURE.md")
    absents = sorted({dep for _, _, dep, _ in _detectees().values() if dep not in doc})
    assert not absents, absents
