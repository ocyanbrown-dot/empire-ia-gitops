"""19/12 (docs/PLAN_MAILLAGE_PORTABLES.md) : les portables Ubuntu empire-ia-portable1, 2 et 3 entrent dans le maillage par
la porte publique de Headscale (Caddy sur le VPS, hs.n4yc0.digital, oui d'Ocyan au 443 public ; forme « Caddy 8443 +
DNAT » choisie par Ocyan le 19/12), puis dans Nomad comme clients du pool default (choix d'Ocyan le 19/12 : aucun job ne
vise le pool portable), plafond CPU 90 % (Ocyan 19/12 : « leur plafond CPU est de 90 %, aucune limite du VPS ne s'y
applique »). Chaque assertion renvoie à une ligne de docs/erreurs_connues/headscale_serveur.md.

Rouge sur main : aucun portable dans l'inventaire, pas de portables_ubuntu dans eau_plafonds_pct, pas de Caddy."""
import os
import re

import jinja2
import yaml

from conftest import RACINE

PORTABLES = ["empire-ia-portable1", "empire-ia-portable2", "empire-ia-portable3"]
ROLE = RACINE + "/roles/headscale_serveur"


def _yaml(chemin):
    with open(os.path.join(RACINE, chemin), encoding="utf-8") as f:
        return yaml.safe_load(f)


def _texte(chemin):
    with open(os.path.join(RACINE, chemin), encoding="utf-8") as f:
        return f.read()


def test_portables_dans_les_bons_groupes():
    groupes = _yaml("inventory/hosts.yml")["all"]["children"]
    for p in PORTABLES:
        for g in ("portables_ubuntu", "maillage", "nomad_clients"):
            assert p in (groupes[g]["hosts"] or {}), (p, g)
        # nomad.md S1, S2 : un portable qui dort ferait perdre le quorum Raft.
        assert p not in (groupes["nomad_serveurs"]["hosts"] or {}), p


def test_plafond_des_portables_ubuntu_90():
    plafonds = _yaml("roles/eau/defaults/main.yml")["eau_plafonds_pct"]
    assert plafonds["portables_ubuntu"] == 90
    gv = _yaml("group_vars/portables_ubuntu.yml")
    expr = _yaml("roles/nomad/defaults/main.yml")["nomad_plafond_machine"]
    env = jinja2.Environment(undefined=jinja2.StrictUndefined)
    ctx = dict(gv, inventory_hostname="empire-ia-portable1", nomad_plafonds_cpu=plafonds)
    assert int(env.from_string(expr).render(ctx).strip()) == 90


def test_portables_dans_le_pool_default():
    gv = _yaml("group_vars/portables_ubuntu.yml")
    assert gv["nomad_classe"] == "portable"  # secteur seulement (ConditionACPower) garde sa classe
    assert gv["nomad_pool"] == "default"
    gabarit = _texte("roles/nomad/templates/nomad.hcl.j2")
    assert "nomad_pool" in gabarit


def test_nomad_attend_tailscaled_sur_les_portables():
    taches = _texte("roles/nomad/tasks/main.yml")
    assert "After=tailscaled.service" in taches and "Wants=tailscaled.service" in taches


def test_tailscale_args_des_portables():
    gv = _yaml("group_vars/portables_ubuntu.yml")
    tous = _yaml("group_vars/all.yml")
    env = jinja2.Environment()
    url = env.from_string(tous["maillage_url_public"]).render(tous)
    args = env.from_string(gv["tailscale_args"]).render(maillage_url_public=url, inventory_hostname="empire-ia-portable1")
    assert "--login-server=https://hs.n4yc0.digital" in args
    assert "--hostname=empire-ia-portable1" in args
    assert "--hostname=" in args
    # artis3n#30, README : jamais l'authkey ni les tags dans tailscale_args.
    assert "authkey" not in args and "advertise-tags" not in args


def test_play_tailscale_des_portables():
    plays = _yaml("site.yml")
    play = [p for p in plays if p.get("hosts") == "portables_ubuntu" and "maillage" in (p.get("tags") or [])]
    assert play, "aucun play maillage pour portables_ubuntu"
    roles = [r if isinstance(r, str) else r.get("role") for r in play[0].get("roles", [])]
    assert "artis3n.tailscale.machine" in roles


def test_headscale_version_et_server_url_inchanges():
    d = _yaml("roles/headscale_serveur/defaults/main.yml")
    assert d["headscale_version"] == "0.29.8"  # headscale#3890 : jamais moins
    assert "server_url" not in d["headscale_reglages"]  # aucune procédure officielle pour le changer


def test_caddyfile_de_la_porte():
    c = _texte("roles/headscale_serveur/templates/Caddyfile.j2")
    d = _yaml("roles/headscale_serveur/defaults/main.yml")
    assert d["caddy_https_port"] not in (80, 443) and d["caddy_http_port"] not in (80, 443)  # Traefik tient 80 et 443
    assert "https_port {{ caddy_https_port }}" in c and "http_port {{ caddy_http_port }}" in c
    assert "default_bind {{ caddy_adresse_publique }}" in c
    assert "disable_redirects" in c and "disable_http_challenge" in c  # défi TLS-ALPN seulement
    assert re.search(r"protocols\s+h1\s+h2", c)  # caddy#8412, #5692 : pas de HTTP/3
    assert "write_timeout" not in c  # caddy#8151
    assert "reverse_proxy {{ caddy_amont }}" in c
    assert d["caddy_nom"] == "{{ maillage_nom_public }}"
    assert _yaml("group_vars/all.yml")["maillage_nom_public"] == "hs.n4yc0.digital"


def test_dnat_lie_a_caddy():
    t = _texte("roles/headscale_serveur/templates/caddy-porte.conf.j2")
    assert "ExecStartPre=+" in t and "ExecStopPost=+" in t
    assert "-i {{ caddy_interface_publique }}" in t and "--dport 443" in t
    assert "--to-destination {{ caddy_adresse_publique }}:{{ caddy_https_port }}" in t


def test_cle_inscription_par_identifiant():
    t = _texte("roles/headscale_serveur/tasks/cle.yml")
    assert "--user {{ headscale_utilisateur_id }}" in t and "--reusable" in t  # headscale#2602, #3371
    assert "--tags" not in t


def test_dossiers_des_complements_crees_avant():
    """Sur une machine neuve, ni caddy.service.d ni nomad.service.d n'existent ; copy et template ne créent pas le
    dossier parent."""
    for role, dossier, fichier in (("headscale_serveur", "caddy.service.d", "caddy.yml"),
                                   ("nomad", "nomad.service.d", "main.yml")):
        t = _texte("roles/%s/tasks/%s" % (role, fichier))
        i = t.index("path: /etc/systemd/system/%s\n" % dossier)
        assert "state: directory" in t[i:i + 80]
        assert i < t.index("/etc/systemd/system/%s/" % dossier)


def test_garde_de_classe_dossier_systemd(charger):
    """CAPA du 19/12 21:30Z : /etc/systemd/logind.conf.d absent sur portable1 neuf (alimentation_portable)."""
    regles = charger("ci/regles/regles.py")
    assert regles.TESTS["dossier_systemd_cree"](RACINE) == []


def test_adresse_publique_jamais_ecrite():
    """policy/maillage (Issue #37) refuse toute IP publique dans la config : caddy.yml la lit sur l'interface."""
    assert "caddy_adresse_publique" not in (_yaml("roles/headscale_serveur/defaults/main.yml") or {})
    assert "caddy_adresse_publique:" in _texte("roles/headscale_serveur/tasks/caddy.yml")


def test_liens_et_paquet_de_caddy_verifiables():
    """Barrière 1 de la PR 613 (19/12 21:40Z) : lychee refusait https://dl.cloudsmith.io/public/caddy/stable (404,
    racine du dépôt écrite seule dans les defaults) ; le contrôle apt de la CI cherche le paquet par son nom
    (apt-cache policy), donc jamais « caddy=<version> ». Version figée par une préférence apt (Pin), comme le fait apt."""
    import subprocess
    sortie = subprocess.run(["python3", "outils/liens_roles.py"], cwd=RACINE, capture_output=True, text=True).stdout
    assert not [l for l in sortie.splitlines() if "cloudsmith" in l]
    t = _texte("roles/headscale_serveur/tasks/caddy.yml")
    assert re.search(r"ansible\.builtin\.apt:\n\s+name: caddy\n", t)
    assert "Pin: version {{ caddy_version }}" in t and "/etc/apt/preferences.d/caddy" in t
    assert t.index("/etc/apt/preferences.d/caddy") < t.index("ansible.builtin.apt:")


def test_connexion_jamais_en_extra_vars(charger):
    """CAPA du 19/12 22:52Z : « -e ansible_host=192.168.0.98 » pour portable2 a aussi redirigé la lecture de la clé
    déléguée au VPS (delegate_to: vps) vers portable2 : « File not found headscale_preauth.key ». Une variable de la
    ligne de commande s'impose à tous les hôtes ; l'adresse d'un hôte va dans host_vars."""
    regles = charger("ci/regles/regles.py")
    assert regles.TESTS["connexion_jamais_en_extra_vars"](RACINE) == []
    hv = _yaml("host_vars/empire-ia-portable2.yml") or {}
    assert hv.get("ansible_host") == hv.get("maillage_ip") == "100.64.0.5"  # inscrit 23:01Z
    hv3 = _yaml("host_vars/empire-ia-portable3.yml") or {}
    assert hv3.get("ansible_host") == hv3.get("maillage_ip") == "100.64.0.6"  # inscrit 23:06Z
