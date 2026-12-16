#!/usr/bin/env bash
# Prépare la commande PowerShell du portable Windows (OpenSSH Server, accès limité au maillage).
# Le lot 5 cherchait ~/.ssh/id_ed25519.pub ou id_rsa.pub, absents sur ce VPS : la clé utilisée
# pour joindre la tour porte un autre nom. On prend donc la clé que ssh utilise vraiment pour "tour".
set -u
E=~/empire-ia/etat; mkdir -p "$E"; O="$E/portable_powershell.txt"
PRIV=""
for f in $(ssh -G tour 2>/dev/null | awk '/^identityfile/{print $2}'); do
  f="${f/#\~/$HOME}"; [ -f "$f" ] && { PRIV="$f"; break; }
done
if [ -z "$PRIV" ]; then
  # Aucune clé trouvée : une clé dédiée au portable, sans phrase de passe (sert à Ansible sans toi).
  PRIV=~/.ssh/empire_portable_ed25519
  [ -f "$PRIV" ] || ssh-keygen -q -t ed25519 -N "" -C "empire-ia vers portable" -f "$PRIV"
fi
PUB="$PRIV.pub"
[ -f "$PUB" ] || ssh-keygen -y -f "$PRIV" > "$PUB" 2>/dev/null || { echo "ÉCHEC : clé $PRIV protégée par une phrase de passe" | tee "$O"; exit 1; }
# Le nom fixe que l'inventaire Ansible utilise pour le portable.
ln -sfn "$PRIV" ~/.ssh/empire_portable
K=$(cat "$PUB")
cat > "$O" <<PS
Add-WindowsCapability -Online -Name OpenSSH.Server~~~~0.0.1.0; Set-Service sshd -StartupType Automatic; Start-Service sshd; Disable-NetFirewallRule -Name OpenSSH-Server-In-TCP -ErrorAction SilentlyContinue; New-NetFirewallRule -Name empire-ssh-maillage -DisplayName 'OpenSSH (maillage Empire seulement)' -Protocol TCP -LocalPort 22 -RemoteAddress 100.64.0.0/10 -Action Allow; Add-Content -Path "\$env:ProgramData\ssh\administrators_authorized_keys" -Value '$K'; icacls "\$env:ProgramData\ssh\administrators_authorized_keys" /inheritance:r /grant 'Administrators:F' /grant 'SYSTEM:F'; Get-Service sshd
PS
echo "====================================================================="
echo "Clé du VPS : $PRIV (publique, pas un secret)"
echo "Sur le PORTABLE : menu Démarrer, tape PowerShell, clic droit, « Exécuter en tant qu'administrateur », puis colle CETTE ligne :"
echo
cat "$O"
echo
echo "Copie aussi dans $O"
echo "====================================================================="
