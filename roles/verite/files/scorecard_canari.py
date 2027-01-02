#!/usr/bin/env python3
"""Sonde de travail (canari) du module 154 (OpenSSF Scorecard, ossf/scorecard) : pousse le battement Gatus
modules_canari-scorecard.

Lancée toutes les 6 h (heure de Toronto) par le job Nomad raw_exec nomad/jobs/canari-scorecard.nomad.hcl, sur la tour.
Elle prouve le VRAI métier du module : Scorecard NOTE la posture de chaîne d'approvisionnement d'un dépôt et le SIGNALE
sous le seuil. La sonde fabrique un petit dépôt canari volontairement peu sûr (un workflow GitHub Actions avec injection
de script via un titre d'issue non filtré, une action non épinglée par empreinte, et des permissions de jeton trop
larges), lance « scorecard --local » dessus (checks de fichiers, AUCUN jeton, aucun appel à l'API d'hébergement), puis
pousse à Gatus (tunnel gatus-vers-tour, 127.0.0.1:18090) success=true seulement si Scorecard a rendu une note agrégée
RÉELLE dans [0, 10], SOUS le seuil (le dépôt peu sûr est bien signalé), ET que chacun des contrôles de fichiers piégés
(Dangerous-Workflow, Pinned-Dependencies, Token-Permissions) est bien tombé à 0 (le moteur a VU chaque faille plantée) ;
sinon success=false avec la raison. Gatus (VPS) lit ce battement, Prometheus le scrape -> SLO scorecard-travail
(slo/scorecard.yaml). 26 h sans battement = rouge (dead-man, fenêtre de la fiche).

Si Scorecard casse (binaire absent, sortie illisible, moteur qui ne détecte plus les failles), le verdict échoue : c'est
EXACTEMENT la panne que cette sonde doit voir (rouge honnête), celle qui laisserait entrer un dépôt non noté. La logique
de VÉRIFICATION (verdict_ok) n'utilise que la bibliothèque standard, sur le dictionnaire JSON déjà rendu : testable hors
ligne, sans scorecard ni réseau. scorecard est appelé en sous-processus (jamais importé), donc l'import du module ne
dépend d'aucun paquet tiers (le test red/green tourne sans scorecard installé)."""
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.request

SEUIL = 5.0        # note agrégée sous laquelle un dépôt est signalé à risque ; le canari peu sûr doit tomber dessous
PLAFOND = 10.0     # Scorecard note de 0 à 10
# Contrôles de FICHIERS piégés dans le dépôt canari : chacun DOIT tomber à 0, sinon le moteur n'a pas vu la faille plantée.
EXIGES = ("Dangerous-Workflow", "Pinned-Dependencies", "Token-Permissions")
CHECKS = "Dangerous-Workflow,Pinned-Dependencies,Token-Permissions,License"

# Dépôt canari volontairement peu sûr : un workflow GitHub Actions qui (1) injecte le titre d'une issue non filtré dans un
# « run » (Dangerous-Workflow), (2) utilise une action épinglée par étiquette mobile et non par empreinte
# (Pinned-Dependencies), (3) ne déclare aucune permission de jeton en tête (Token-Permissions -> jeton trop large).
WORKFLOW_DANGEREUX = """on:
  issues:
    types: [opened]
jobs:
  echo:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: echo "${{ github.event.issue.title }}"
"""


def verdict_ok(score, checks, seuil=SEUIL, exiges=EXIGES, plafond=PLAFOND):
    """(ok, raison) : vrai si Scorecard a rendu une note agrégée RÉELLE dans [0, plafond], SOUS le seuil (le dépôt peu
    sûr est bien signalé), ET que chaque contrôle piégé de « exiges » est tombé à 0 (le moteur a vu la faille).

    Prouve que Scorecard a vraiment noté la posture du dépôt et signalé ses failles, pas rendu une sortie vide ou un
    moteur qui ne détecte plus rien. `checks` est un dict nom -> note (int)."""
    if not isinstance(score, (int, float)) or isinstance(score, bool):
        return False, "note agregee absente (%r)" % (score,)
    if not (0 <= score <= plafond):
        return False, "note hors echelle (%r)" % (score,)
    if score >= seuil:
        return False, "depot peu sur NON signale (note %.1f >= seuil %.1f)" % (score, seuil)
    if not isinstance(checks, dict) or not checks:
        return False, "aucun controle rendu"
    for nom in exiges:
        if nom not in checks:
            return False, "controle manquant (%s)" % nom
        if checks[nom] != 0:
            return False, "faille plantee NON vue par %s (note %r)" % (nom, checks[nom])
    return True, "note %.1f < seuil %.1f, failles vues: %s" % (score, seuil, "+".join(exiges))


def _nettoie(texte):
    """Raison réduite à des caractères sûrs pour le paramètre error de l'URL Gatus."""
    return re.sub(r"[^A-Za-z0-9.]+", "-", texte).strip("-")[:48] or "echec"


def pousse(gatus_url, cle, token, succes, erreur=""):
    """POST du battement à l'external-endpoint Gatus ; renvoie le code HTTP."""
    if succes:
        q = "success=true"
    else:
        q = "success=false&error=%s" % _nettoie(erreur)
    url = "%s/api/v1/endpoints/%s/external?%s" % (gatus_url.rstrip("/"), cle, q)
    req = urllib.request.Request(url, method="POST", headers={"Authorization": "Bearer %s" % token})
    with urllib.request.urlopen(req, timeout=15) as r:
        return r.status


def construis_fixture(racine):
    """Écrit le dépôt canari peu sûr sous `racine` et renvoie son chemin (aucun git, aucun réseau requis)."""
    flux = os.path.join(racine, ".github", "workflows")
    os.makedirs(flux, exist_ok=True)
    with open(os.path.join(flux, "mauvais.yml"), "w", encoding="utf-8") as f:
        f.write(WORKFLOW_DANGEREUX)
    return racine


def note(binaire, dossier, checks=CHECKS):
    """(score, checks_dict) : lance « scorecard --local » sur le dossier et rend la note agrégée et les notes par contrôle.

    scorecard est un sous-processus : binaire absent, code non nul ou JSON illisible lève, et main() le transforme en
    sonde rouge avec la raison."""
    proc = subprocess.run(
        [binaire, "--local=" + dossier, "--checks=" + checks, "--format=json"],
        capture_output=True, text=True, timeout=120,
    )
    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout or "").strip().splitlines()
        raise RuntimeError("scorecard-code-%s-%s" % (proc.returncode, detail[-1][:50] if detail else ""))
    sortie = (proc.stdout or "").strip()
    if not sortie:
        raise RuntimeError("sortie vide")
    data = json.loads(sortie)
    checks_dict = {c.get("name"): c.get("score") for c in (data.get("checks") or [])}
    return data.get("score"), checks_dict


def analyse(binaire, seuil=SEUIL):
    """(ok, raison) : fabrique le dépôt canari peu sûr, le fait noter par Scorecard, et rend le verdict."""
    with tempfile.TemporaryDirectory(prefix="scorecard-canari-") as racine:
        construis_fixture(racine)
        score, checks = note(binaire, racine)
    return verdict_ok(score, checks, seuil=seuil)


def main():
    binaire = os.environ.get("SCORECARD_BIN", os.path.expanduser("~/.local/bin/scorecard"))
    seuil = float(os.environ.get("SEUIL", SEUIL))
    gatus = os.environ.get("GATUS_URL", "http://127.0.0.1:18090")
    cle = os.environ.get("GATUS_CLE", "modules_canari-scorecard")
    token = os.environ.get("GATUS_TOKEN", "")
    try:
        ok, raison = analyse(binaire, seuil)
    except Exception as e:  # noqa: BLE001 - toute panne (binaire, parsing, réseau) = sonde rouge, avec la raison
        ok, raison = False, "%s-%s" % (type(e).__name__, str(e)[:60])
    print("SCORECARD_CANARI %s : %s" % ("OK" if ok else "ECHEC", raison))
    if not token:
        print("GATUS_TOKEN absent : battement non poussé", file=sys.stderr)
        return 0
    try:
        code = pousse(gatus, cle, token, ok, "" if ok else raison)
        print("battement poussé (%s), code HTTP %s" % ("vert" if ok else "rouge", code))
    except Exception as e:  # noqa: BLE001
        print("battement non envoyé : %s" % e, file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
