#!/bin/bash
# Sur la tour (godadmin, groupe incus-admin) : machine virtuelle ci-tour (Ubuntu 24.04, comme le VPS) et le runner
# officiel actions/runner dedans, en service. Arguments : version, sha256. Jeton d'inscription lu sur l'entrée standard.
set -euo pipefail
V=$1
S=$2
read -r REG
N=ci-tour
if ! incus info "$N" >/dev/null 2>&1; then
  if [ -e /dev/kvm ]; then
    incus launch images:ubuntu/24.04 "$N" --vm -c limits.cpu=3 -c limits.memory=4GiB -d root,size=40GiB
  else
    incus launch images:ubuntu/24.04 "$N" -c limits.cpu=3 -c limits.memory=4GiB -c security.nesting=true
  fi
fi
incus config set "$N" boot.autostart=true
for _ in $(seq 1 60); do incus exec "$N" -- true 2>/dev/null && break; sleep 5; done
incus exec "$N" --env V="$V" --env S="$S" --env REG="$REG" -- bash -s <<'DANS'
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
for _ in $(seq 1 30); do getent hosts github.com >/dev/null && break; sleep 2; done
apt-get update -qq
apt-get install -y -qq git curl jq sudo python3-venv python3-pip docker.io unzip ca-certificates gpg >/dev/null
# gh, la CLI officielle de GitHub, par son dépôt apt officiel (cli.github.com), comme sur les runners de GitHub
install -d -m 0755 /etc/apt/keyrings
curl -fsSL https://cli.github.com/packages/githubcli-archive-keyring.gpg -o /etc/apt/keyrings/githubcli-archive-keyring.gpg
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/githubcli-archive-keyring.gpg] https://cli.github.com/packages stable main" >/etc/apt/sources.list.d/github-cli.list
apt-get update -qq
apt-get install -y -qq gh >/dev/null
id runner >/dev/null 2>&1 || useradd -m -s /bin/bash -G sudo,docker runner
echo 'runner ALL=(ALL) NOPASSWD:ALL' >/etc/sudoers.d/runner
chmod 0440 /etc/sudoers.d/runner
install -d -o runner -g runner /home/runner/actions-runner
cd /home/runner/actions-runner
if [ ! -f .runner ]; then
  curl -fsSLo runner.tgz "https://github.com/actions/runner/releases/download/v$V/actions-runner-linux-x64-$V.tar.gz"
  echo "$S  runner.tgz" | sha256sum -c - >/dev/null || { echo "ÉCHEC : sha256 du runner"; exit 1; }
  tar xzf runner.tgz
  rm -f runner.tgz
  chown -R runner:runner /home/runner/actions-runner
  ./bin/installdependencies.sh >/dev/null
  sudo -u runner ./config.sh --unattended --url https://github.com/ocyanbrown-dot/empire-ia-gitops \
    --token "$REG" --name tour --labels tour --replace
  ./svc.sh install runner
fi
./svc.sh start || true
echo "RUNNER_OK"
DANS
