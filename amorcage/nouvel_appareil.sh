#!/bin/sh
# Brancher un nouvel appareil Linux (Ubuntu/Debian) au système Empire IA. A lancer une fois, avec sudo.
# Usage : sudo sh nouvel_appareil.sh <cle-headscale> [classe]   (classe : calcul par défaut, ou portable)
# Classe "portable" : pool Nomad à part, calcule seulement branché sur le secteur.
# Après ça, Nomad lui donne du travail tout seul. Ensuite, l'ajouter à inventory/hosts.yml (un commit).
set -eu
CLE="$1"; CLASSE="${2:-calcul}"
NOM="$(hostname -s)"

# 1. Maillage privé (client officiel Tailscale, serveur Headscale)
curl -fsSL https://tailscale.com/install.sh | sh
mkdir -p /etc/empire-ia && umask 077 && printf '%s' "$CLE" > /etc/empire-ia/headscale_preauth.key
tailscale up --login-server https://headscale.n4yc0.digital --auth-key file:/etc/empire-ia/headscale_preauth.key --hostname "$NOM"

# 2. Nomad (dépôt officiel HashiCorp)
. /etc/os-release
curl -fsSL https://apt.releases.hashicorp.com/gpg | gpg --dearmor -o /usr/share/keyrings/hashicorp.gpg
echo "deb [signed-by=/usr/share/keyrings/hashicorp.gpg] https://apt.releases.hashicorp.com $VERSION_CODENAME main" > /etc/apt/sources.list.d/hashicorp.list
apt-get update -qq && apt-get install -y -qq nomad
id calcul >/dev/null 2>&1 || useradd --system --create-home --shell /usr/sbin/nologin calcul
cat > /etc/nomad.d/nomad.hcl <<HCL
datacenter = "empire"
data_dir   = "/opt/nomad/data"
name       = "$NOM"
bind_addr  = "{{ GetInterfaceIP \"tailscale0\" }}"
client {
  enabled    = true
  node_class = "$CLASSE"
  node_pool  = "$( [ "$CLASSE" = portable ] && echo portable || echo default )"
  servers    = ["empire-ia-tour.maillage.empire"]
  meta { appareil = "$NOM" }
}
plugin "raw_exec" { config { enabled = true } }
HCL
nomad config validate /etc/nomad.d/nomad.hcl
if [ "$CLASSE" = portable ]; then
  # Secteur seulement : ConditionACPower au démarrage + règle udev qui arrête/relance Nomad au branchement.
  mkdir -p /etc/systemd/system/nomad.service.d
  printf '[Unit]\nConditionACPower=true\n' > /etc/systemd/system/nomad.service.d/secteur.conf
  cat > /etc/udev/rules.d/99-empire-nomad-secteur.rules <<'UDEV'
SUBSYSTEM=="power_supply", ATTR{type}=="Mains", ATTR{online}=="0", RUN+="/bin/systemctl stop nomad"
SUBSYSTEM=="power_supply", ATTR{type}=="Mains", ATTR{online}=="1", RUN+="/bin/systemctl start nomad"
UDEV
  udevadm control --reload-rules
  systemctl daemon-reload
fi
systemctl enable --now nomad
echo "OK : $NOM est dans le maillage et dans Nomad (classe $CLASSE)."
