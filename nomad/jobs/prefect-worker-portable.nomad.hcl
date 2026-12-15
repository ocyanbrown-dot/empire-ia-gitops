# Worker Prefect du portable (Windows), priorité basse.
# Il n'existe que quand le portable est branché : le client Nomad du portable s'arrête sur batterie.
variable "prefect_version" {
  default = "3.9.8"
}

variable "prefect_api_url" {
  default = "http://vps.maillage.empire:4200/api"
}

job "prefect-worker-portable" {
  datacenters = ["empire"]
  type        = "system"
  node_pool   = "portable"
  priority    = 20

  group "worker" {
    task "prefect" {
      driver = "raw_exec"

      env {
        PREFECT_API_URL = var.prefect_api_url
      }

      config {
        command = "powershell.exe"
        args = ["-NoProfile", "-Command", "if (-not (Get-Command uvx -ErrorAction SilentlyContinue)) { irm https://astral.sh/uv/install.ps1 | iex }; uvx --from prefect==${var.prefect_version} prefect worker start --pool calcul --work-queue basse-priorite --name portable"]
      }

      resources {
        cpu    = 200
        memory = 256
      }
    }
  }
}
