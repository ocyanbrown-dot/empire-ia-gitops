#!/bin/bash
# Partie root, une fois, sur la tour : Incus (lxc/incus, paquet officiel d'Ubuntu), godadmin dans incus-admin.
# Docker est déjà sur la tour : sa chaîne FORWARD bloque le pont d'Incus ; règles DOCKER-USER de la doc officielle
# d'Incus (« Prevent connectivity issues with Incus and Docker »), reposées à chaque démarrage.
set -euo pipefail
U=${SUDO_USER:-godadmin}
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq incus >/dev/null
incus network show incusbr0 >/dev/null 2>&1 || incus admin init --minimal
usermod -aG incus-admin "$U"
if command -v docker >/dev/null 2>&1; then
  cat >/etc/systemd/system/incus-avec-docker.service <<'UNITE'
[Unit]
Description=Incus et Docker sur la même machine (règles DOCKER-USER, doc officielle d'Incus)
After=docker.service incus.service
Wants=docker.service

[Service]
Type=oneshot
RemainAfterExit=yes
ExecStart=/bin/sh -c 'iptables -C DOCKER-USER -i incusbr0 -j ACCEPT 2>/dev/null || iptables -I DOCKER-USER -i incusbr0 -j ACCEPT; iptables -C DOCKER-USER -o incusbr0 -m conntrack --ctstate RELATED,ESTABLISHED -j ACCEPT 2>/dev/null || iptables -I DOCKER-USER -o incusbr0 -m conntrack --ctstate RELATED,ESTABLISHED -j ACCEPT'

[Install]
WantedBy=multi-user.target
UNITE
  systemctl daemon-reload
  systemctl enable --now incus-avec-docker.service
fi
echo "INCUS_OK"
