# Retour à LiteLLM (si agentgateway pose problème) : une commande, aucune donnée perdue.
C=~/.config/agentgateway; U=$(cat "$C/litellm_unite" 2>/dev/null)
systemctl --user disable --now agentgateway.service 2>&1
[ -n "$U" ] && systemctl --user enable --now "$U" 2>&1
for c in $(docker ps -a --format '{{.Names}}' | grep -iE 'redis-cache'); do docker update --restart=unless-stopped "$c" >/dev/null; docker start "$c" >/dev/null; done
for i in $(seq 1 60); do curl -s -m 3 -o /dev/null 127.0.0.1:5798/health/liveliness && { echo "LiteLLM répond après $((i*5)) s"; exit 0; }; sleep 5; done
echo "LiteLLM ne répond pas après 300 s"
