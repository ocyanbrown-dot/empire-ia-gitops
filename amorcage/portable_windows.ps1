# Brancher le portable Windows au système Empire IA. PowerShell en administrateur, une seule fois.
# Usage : .\portable_windows.ps1 -Cle <cle-headscale>
param([Parameter(Mandatory=$true)][string]$Cle)
$ErrorActionPreference = "Stop"

# 1. Maillage : client officiel Tailscale (winget), relié à notre Headscale
winget install --id Tailscale.Tailscale -e --accept-source-agreements --accept-package-agreements
& "C:\Program Files\Tailscale\tailscale.exe" up --login-server https://headscale.n4yc0.digital --auth-key $Cle --hostname portable

# 2. Nomad : binaire officiel HashiCorp (winget)
winget install --id HashiCorp.Nomad -e --accept-source-agreements --accept-package-agreements
New-Item -ItemType Directory -Force C:\nomad\data, C:\nomad\config | Out-Null
@'
datacenter = "empire"
data_dir   = "C:\\nomad\\data"
name       = "portable"
bind_addr  = "{{ GetInterfaceIP \"Tailscale\" }}"
client {
  enabled    = true
  node_pool  = "portable"
  node_class = "portable"
  servers    = ["empire-ia-tour.maillage.empire"]
  meta { appareil = "portable" }
}
plugin "raw_exec" { config { enabled = true } }
'@ | Set-Content -Encoding ascii C:\nomad\config\nomad.hcl
nomad config validate C:\nomad\config\nomad.hcl

# 3. Calcul seulement sur le secteur : tâche planifiée Windows officielle
#    (démarre au branchement, s'arrête dès le passage sur batterie).
$action   = New-ScheduledTaskAction -Execute (Get-Command nomad).Source -Argument "agent -config C:\nomad\config"
$triggers = @((New-ScheduledTaskTrigger -AtStartup), (New-ScheduledTaskTrigger -AtLogOn))
$reglages = New-ScheduledTaskSettingsSet -DontStopOnIdleEnd -ExecutionTimeLimit ([TimeSpan]::Zero) -RestartCount 999 -RestartInterval (New-TimeSpan -Minutes 1)
$reglages.DisallowStartIfOnBatteries = $true
$reglages.StopIfGoingOnBatteries     = $true
Register-ScheduledTask -TaskName "EmpireIA-Nomad" -Action $action -Trigger $triggers -Settings $reglages -User "SYSTEM" -RunLevel Highest -Force
Write-Host "OK : portable dans le maillage et dans Nomad (pool portable, secteur seulement)."
