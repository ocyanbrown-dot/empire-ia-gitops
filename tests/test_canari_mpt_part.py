"""Réveil du 31/12 17:55Z (issue 706) : slo-montage-mpt sans mesure, et 8 sondes déjà expliquées renvoyées avec elle.

Le canari de montage-mpt réservait 600 MHz pour 25 MHz utilisés au plus ; la tour, seule machine permise, en avait 188 à
488 de libres : son passage restait en file. Rouge sur main : 600 MHz, et aucune sous-route pour les 8 sondes.
"""
import os
import re

from conftest import RACINE
from test_sondes_connues_groupe import sous_routes

SANS_CANARI = ("slo-agent-skills", "slo-hermes-api", "slo-hermes-self-evolution", "slo-hermes-sessions-export",
               "slo-hermes-webapp", "slo-nats-jetstream", "slo-open-webui", "slo-whatsapp")


def test_le_canari_montage_mpt_tient_dans_la_place_libre_de_la_tour():
    with open(os.path.join(RACINE, "nomad/jobs/canari-montage-mpt.nomad.hcl"), encoding="utf-8") as f:
        parts = [int(c) for c in re.findall(r"(?m)^\s*cpu\s*=\s*(\d+)\s*$", f.read())]
    assert len(parts) == 1 and parts[0] <= 188, parts


def test_les_sondes_au_canari_a_construire_ont_leur_groupe():
    motifs = [sous_routes(sonde) for sonde in SANS_CANARI]
    assert all(len(m) == 1 for m in motifs), motifs
    assert len({m[0] for m in motifs}) == 1


def test_une_mesure_perdue_reste_dans_le_groupe_commun():
    for sonde in ("slo-montage-mpt", "slo-auto-subtitle", "slo-redisvl", "slo-hermes-agent"):
        assert sous_routes(sonde) == [], sonde
