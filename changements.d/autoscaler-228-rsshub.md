## 01/01 : #228 Autoscaler ACTIF — première vraie cible de mise à l'échelle (RSSHub) (FOCUS point 3)

Le Nomad Autoscaler (module 228, hashicorp/nomad-autoscaler) était « déployé mais attaché à rien » : il
tournait mais ne pilotait AUCUN workload réel — sa seule politique de scaling était son propre canari. Ce
changement lui donne sa PREMIÈRE vraie cible et prouve qu'il AGIT (plus « à vide »). Refs #1118.

- **Cible = RSSHub (#337, déjà EN SERVICE)** : bloc `scaling` horizontal (min 1 / max 2) ajouté à
  `nomad/jobs/rsshub.nomad.hcl`. L'Autoscaler lit la charge CPU réelle de RSSHub dans le Prometheus de la
  tour (APM « prometheus » du job autoscaler, `100.64.0.2:9095`), stratégie officielle `target-value`
  (cible 65 %), et fait varier le NOMBRE de copies.
- **Pourquoi RSSHub** : SANS ÉTAT (CACHE_TYPE=memory) ; déjà any-to-any (le service annonce
  `${meta.maillage_ip}`, `nomadService "rsshub"` renvoie toute copie saine — rsshub-flux et Horizon #336 la
  joignent sans rien changer) ; port http STATIQUE 1200 en réseau hôte → deux copies ne tiennent pas sur la
  même machine, donc spread POSE OBLIGATOIREMENT la 2e copie sur un AUTRE nœud, le moins chargé (un nœud
  oisif), jamais le VPS (`node.class != leger`). C'est littéralement « le nœud oisif absorbe la charge ».
- **PREUVE de scaling réel (live, 01/01 ~21:11 Toronto)** : charge de rendu injectée sur RSSHub → métrique
  604 % (cible 65 %) → l'Autoscaler a décidé `from=1 to=2` (« scaling up because factor is 9.30 », plafonné à
  max 2) → Nomad a posé la 2e copie sur `portable_linux` (≠ portable4 qui portait l'original). Charge coupée
  → `from=2 to=1` (retour à 1 après refroidissement).
- **Réversible / rayon minimal** : au plus une copie de plus, retour à 1 au repos ; aucune donnée touchée ;
  RSSHub reste EN SERVICE (sa preuve métier = la sonde rsshub-flux, inchangée).

Orthogonal à la PR #51 (draft : mesure de Nomad par la charte — découverte par nom, canari, SLO autoscaler) :
AUCUN fichier en commun (#51 retouche `autoscaler.nomad.hcl` / `slo/nomad-autoscaler.yaml` / `canari-nomad` ;
ici on ne touche QUE `rsshub.nomad.hcl`). Les deux PR ne se chevauchent pas.
