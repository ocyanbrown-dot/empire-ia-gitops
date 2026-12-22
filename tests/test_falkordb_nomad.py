"""Ocyan 20/12 00:23Z : « Quand je dis tout sur Nomad, c'est tout. Parce que sinon, il peut pas y avoir un équilibre
entre les machines. [...] Convertis [...] filecalldb [FalkorDB] [...] en job nomade. »

Rouge sur main : la base FalkorDB de Graphiti tourne dans le compose « graphiti » de la tour (docker compose up hors de
Nomad, roles/graphiti_tour/templates/compose.yaml.j2 dans ci/regles/hors_nomad_a_migrer.txt). Vert : groupe falkordb du
job graphiti, même image, même volume Docker graphiti_falkordb_donnees, même adresse 127.0.0.1:16379 ; le rôle arrête
l'ancien conteneur, relance l'allocation, lit PONG, et seulement là retire l'ancien conteneur (jamais le volume).
"""
import json
import os
import re

import yaml

from conftest import RACINE

JOB = os.path.join(RACINE, "nomad/jobs/graphiti.nomad.hcl")
ROLE = os.path.join(RACINE, "roles/graphiti_tour")


def _lire(chemin):
    with open(chemin, encoding="utf-8") as f:
        return f.read()


def _taches():
    def aplatir(liste):
        for t in liste or []:
            yield t
            for k in ("block", "rescue", "always"):
                yield from aplatir(t.get(k))
    with open(os.path.join(ROLE, "tasks/main.yml"), encoding="utf-8") as f:
        return list(aplatir(yaml.safe_load(f)))


def _groupe(job, nom):
    i = job.index('group "%s" {' % nom)
    j = job.find('\n  group "', i + 1)
    return job[i:j if j > 0 else len(job)]


def test_groupe_falkordb_meme_volume_meme_adresse():
    base = _groupe(_lire(JOB), "falkordb")
    assert re.search(
        r'mount \{\s*type\s*=\s*"volume"\s*source\s*=\s*"graphiti_falkordb_donnees"\s*'
        r'target\s*=\s*"/var/lib/falkordb/data"',
        base,
    ), "même volume nommé via mount { type = volume }, jamais recréé (bogue volumes= = bind relatif vide)"
    assert 'image          = "falkordb/falkordb:${local.graphiti_image_falkordb}"' in base
    assert re.search(r'port "redis" \{\s*static = 16379', base)
    assert "--bind 127.0.0.1 --port 16379" in base and "--requirepass" in base and "--appendonly yes" in base
    assert re.search(r"(?m)^\s*cpu_hard_limit\s*=\s*true", base)
    assert 'nomadVar "nomad/jobs/graphiti"' in base, "mot de passe par la variable Nomad, jamais Git"
    assert re.search(r"# contrainte : [^\n]*graphiti_falkordb_donnees[^\n]*\n\s*constraint \{", base)


def test_plus_de_compose_pour_la_base():
    assert not os.path.exists(os.path.join(ROLE, "templates/compose.yaml.j2"))
    a_migrer = _lire(os.path.join(RACINE, "ci/regles/hors_nomad_a_migrer.txt"))
    assert "roles/graphiti_tour/templates/compose.yaml.j2" not in a_migrer
    for t in _taches():
        argv = json.dumps((t.get("ansible.builtin.command") or {}).get("argv", ""))
        assert '"compose"' not in argv, "plus aucun docker compose dans le rôle : " + t.get("name", "")
        assert '"down"' not in argv and '"-v"' not in argv and '"volume"' not in argv, "le volume n'est jamais touché"


def test_bascule_arret_puis_pong_puis_retrait():
    noms = [t.get("name", "") for t in _taches()]
    taches = {t.get("name"): t for t in _taches()}
    i_arret = noms.index("Ancien conteneur de la base arrêté (libère 127.0.0.1:16379 et le volume pour le job Nomad)")
    i_pong = noms.index("La base du job Nomad répond PONG sur 127.0.0.1:16379")
    i_retrait = noms.index("Ancien conteneur graphiti-falkordb retiré (arrêté), volume gardé")
    assert i_arret < i_pong < i_retrait
    arret = taches[noms[i_arret]]["ansible.builtin.command"]["argv"]
    assert arret[:2] == ["docker", "stop"] and arret[3] == "60", "arrêt propre : instantané et AOF fermés"
    reprise = taches["Bascule de la base ratée, l'ancien conteneur reprend sur ses données"]
    assert reprise["ansible.builtin.command"]["argv"][:2] == ["docker", "start"]
    assert taches[noms[i_pong]]["until"] == "graphiti_tour_base_ping.stdout | trim == 'PONG'"
