## 30/12 : #337 RSSHub — correctif CPU/santé pour que la sonde ne tue plus le service (FOCUS point 6)

Au déploiement de #954, RSSHub entrait en boucle de redémarrage dès qu'une route était rendue
(`/hackernews`, lue par la sonde `rsshub-flux` toutes les 30 min) : mono-thread, son rendu synchrone
étranglait la boucle d'événements. Avec `cpu_hard_limit = true` à 100 MHz, le rendu durait assez pour que
le check `/healthz` expire (timeout 5 s) → Nomad marquait le service « unhealthy » et le tuait
(SIGTERM 143). Cause confirmée en direct : mémoire saine (107/256 MiB, jamais d'OOM 137), CPU bridé à
100 MHz pendant le rendu.

Correctif au point de la cause, sans affaiblir aucune preuve :
- suppression de `cpu_hard_limit` : le rendu emprunte le CPU libre de la tour et finit en ~1 s ;
- réservation CPU 100 → 250 (part garantie pendant le rendu ; la tour l'absorbe) ;
- `memory_max` 384 → 512 (marge de rendu, la réservation reste 256) ;
- check `/healthz` : timeout 5 s → 10 s, `check_restart` limit 3 → 5 et grace 60 s → 120 s, pour tolérer
  un bref blocage de boucle sans tuer le service.

Témoin en direct (spec identique soumise à Nomad) : `/healthz` 200 en 8 ms ; `/hackernews` 200,
19,9 Ko, 0,85 s, éléments datés du jour (< 1 h) ; santé intacte après le rendu ; 2ᵉ appel 0,1 s (cache
mémoire) ; **Total Restarts = 0**. La sonde `rsshub-flux` lit donc un flux réellement daté et frais sans
provoquer d'arrêt. Réversible : seul ce job change ; retour trivial si besoin.
