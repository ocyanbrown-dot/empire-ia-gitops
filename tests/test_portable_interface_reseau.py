"""18/12 18:53 ET, lu sur le portable (agent lancé à la main par Ocyan) : « nomad config validate » = valide, puis
« Error starting agent: client setup failed: fingerprinting failed: Error while detecting network interface during
fingerprinting: No default interface found with matching IP ». Sans network_interface, l'empreinte réseau du client
Nomad cherche l'interface de la route par défaut ; sous Windows elle n'en trouve aucune qui porte l'adresse du maillage,
et l'agent sort en code 1 avant d'ouvrir son journal. Réglage officiel : client.network_interface, en modèle go-sockaddr
qui retient l'interface du maillage par son réseau (100.64.0.0/10), pas par un nom écrit en dur."""
import os

from conftest import RACINE


def test_interface_reseau_du_client_portable_sur_le_maillage():
    t = open(os.path.join(RACINE, "roles/portable_windows/templates/nomad.hcl.j2"), encoding="utf-8").read()
    client = t[t.index("client {"):]
    ligne = [l for l in client.splitlines() if l.strip().startswith("network_interface")]
    assert ligne, "client.network_interface absent"
    assert 'GetAllInterfaces' in ligne[0] and '100.64.0.0/10' in ligne[0] and 'attr \\"name\\"' in ligne[0]
