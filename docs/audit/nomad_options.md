# Nomad : ce qui est allumé, ce qui est éteint, et pourquoi (16/12 00:40 UTC)

Config : roles/nomad/templates/nomad.hcl.j2 (tour et VPS) et roles/portable_windows/templates/nomad.hcl.j2 (portable).
Validée avec le binaire officiel Nomad 2.1.1 (`nomad config validate`).

## Allumé
| Fonction | Ce que ça fait chez toi |
|---|---|
| Placement par charge (`scheduler_algorithm = "spread"`) | chaque travail va sur l'appareil le moins chargé, au lieu de remplir un appareil avant le suivant |
| Préemption (tous les types de travaux) | un travail urgent peut pousser un travail moins urgent quand il manque de place |
| Mémoire empruntée (`memory_oversubscription_enabled`) | un travail peut prendre plus que sa part de mémoire quand elle est libre (`memory_max` dans le job) |
| Vidage avant arrêt (`drain_on_shutdown`, 2 min) | redémarrage d'un appareil : son travail part d'abord ailleurs |
| Mesures (`telemetry`, Prometheus) | ce que lit le Nomad Autoscaler pour ajouter ou enlever des copies |
| Découverte des services de Nomad | allumée d'office ; chaque job déclare `provider = "nomad"` (Consul rejeté) |
| `check_restart` | se met dans chaque job (sonde de vie + relance) ; le premier job qui le portera sera la passerelle |
| Drain d'un appareil à la main | toujours disponible : `nomad node drain -enable <appareil>` |
| Pilote `raw_exec` | lance un programme tel quel sous l'utilisateur `calcul` |
| Pilote `docker` | intégré à Nomad, s'allume seul sur tout appareil où Docker est installé |
| Portable sur secteur seulement | tâche planifiée Windows : refuse de démarrer sur batterie, s'arrête au débranchement, se relance au rebranchement (événement 105 de Kernel-Power) |

## Éteint, avec la raison
| Fonction | Raison |
|---|---|
| ACL (jetons d'accès Nomad) | à allumer après la mise en route : sans elles, tout ce qui est sur le maillage Tailscale peut parler à Nomad ; le maillage est privé, c'est le risque accepté pour ce soir |
| mTLS entre agents | le trafic passe déjà chiffré dans le maillage WireGuard de Tailscale ; à ajouter avec les ACL |
| Quotas de ressources par équipe, Sentinel | Nomad Enterprise seulement (payant) ; les limites par job (`resources`) font le travail |
| Ajout automatique de machines (Autoscaler « cluster ») | ne marche qu'avec un fournisseur infonuagique ; chez toi les 3 appareils sont fixes, l'Autoscaler ajoute des copies d'apps |
| Vidage propre sur batterie (portable) | Windows coupe la tâche d'un coup au débranchement ; le serveur replace le travail ailleurs dès que le portable ne répond plus |
