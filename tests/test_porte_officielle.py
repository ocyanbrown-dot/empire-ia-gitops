"""porte-sentinelle (pièce maison : sentinelle_porte.sh balaie ~360 000 fichiers toutes les 5 min, 2,5 % du VPS, rafales
de 30 s) remplacée par des modules officiels (Ocyan 18/12 14:10Z « Oui aux deux », coordination 14:48Z et 16:03Z) :
  - Gatus (TwiN/gatus) : la porte répond (/sante) et refuse un chemin hors liste blanche (403 porte_chemin, aucun appel
    amont) ; c'était R2 et R1 e) ;
  - Falco (falcosecurity/falco) : lecture du coffre /etc/porte par un autre compte que porte ou root, et sortie directe
    vers un fournisseur de modèle par un autre compte que porte, vues à l'instant ; c'était R1 a) b) c).
Puis le rôle modules_retires arrête porte-sentinelle et Gatus oublie son battement."""
import os

import yaml

from conftest import RACINE


def lire(*chemin):
    with open(os.path.join(RACINE, *chemin), encoding="utf-8") as f:
        return f.read()


def _rendre(texte, variables):
    import jinja2
    return jinja2.Environment(undefined=jinja2.StrictUndefined).from_string(texte).render(**variables)


def test_gatus_sonde_la_porte():
    d = yaml.safe_load(lire("roles/gatus_preuves/defaults/main.yml"))
    assert "55-porte.yaml" in d["gatus_fichiers_geres"]
    conf = yaml.safe_load(_rendre(lire("roles/gatus_preuves/templates/55-porte.yaml.j2"), d))
    sondes = {e["name"]: e for e in conf["endpoints"]}
    sante = sondes["porte-sante"]
    assert sante["url"].endswith("/sante") and "[BODY].ok == true" in sante["conditions"]
    refus = sondes["porte-refus-chemin"]
    assert "[STATUS] == 403" in refus["conditions"] and "[BODY].error.type == porte_chemin" in refus["conditions"]
    taches = lire("roles/gatus_preuves/tasks/main.yml")
    assert "55-porte.yaml.j2" in taches and "conf_gatus_porte.changed" in taches


def test_falco_voit_le_coffre_et_les_sorties_directes():
    d = yaml.safe_load(lire("roles/falco/defaults/main.yml"))
    regles = yaml.safe_load(_rendre(lire("roles/falco/templates/regles-empire-ia.yaml.j2"), d))
    noms = {r["rule"]: r for r in regles if "rule" in r and "desc" in r}
    coffre = noms["Lecture du coffre de la porte (Empire IA)"]
    assert "/etc/porte/" in coffre["condition"] and coffre["priority"] == "WARNING"
    sortie = noms["Sortie directe vers un fournisseur de modele (Empire IA)"]
    assert "fd.sip.name" in sortie["condition"] and "porte" in sortie["condition"] and sortie["priority"] == "WARNING"
    assert "api.thesapientdirective.com" in d["falco_fournisseurs_porte"]
    # 18/12 11:54 ET, VPS : 6 alertes en 6 min sur le programme falco lui-même, cible port 0 : la résolution des noms
    # (getaddrinfo) fait un connect UDP sans envoi pour trier les adresses. Seule une vraie connexion TCP compte.
    assert "fd.l4proto = tcp" in sortie["condition"] and "fd.sport != 0" in sortie["condition"]


def test_porte_sentinelle_retiree_et_son_battement_oublie():
    m = yaml.safe_load(lire("roles/modules_retires/defaults/main.yml"))
    assert {"porte-sentinelle.timer", "porte-sentinelle.service"} <= set(m["modules_retires_remplaces_utilisateur"])
    g = yaml.safe_load(lire("roles/gatus_preuves/defaults/main.yml"))
    assert "minuteur-porte-sentinelle" in g["gatus_sondes_retirees"]
