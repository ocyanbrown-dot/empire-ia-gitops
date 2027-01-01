## 01/01 13:10 ET : nomad, l'EliteBook (WSL2) rejoint le cluster seulement branché — timer d'alimentation natif (FOCUS point 3)

[F-03] L'EliteBook (`portable_linux`, client Nomad dans WSL2, #237) porte sa part de capacité branché au secteur et
s'en retire sur batterie : inclus branché, exclu débranché (demande d'Ocyan, #1069). Les portables bare-metal
(classe « portable », portables 1 à 4) le font déjà par une règle udev + `ConditionACPower` qui pilote `node drain`
(#720 / PR #721, correctif #725) ; **ce motif ne marche pas dans WSL2** : pas de démon udev, aucun événement ACPI, et
`/sys/class/power_supply` n'expose aucun adaptateur « Mains ». D'où, pour l'EliteBook seulement, un **réconciliateur
sur timer** (MAPE-K) au lieu de la règle udev.

- `roles/nomad/templates/empire-nomad-alimentation.sh.j2` : relit l'alimentation — `/sys/class/power_supply`
  (canonique Linux), repli par l'interop Windows (`powershell.exe`, `Win32_Battery`) quand WSL2 ne l'expose pas ; état
  inconnu = aucune décision (repli sûr). Puis réconcilie l'éligibilité : sur batterie `node drain -self -enable`
  (délai `nomad_pause_delai`), sur secteur `-disable`. **Idempotent** : ne réarme jamais un drain déjà actif (sinon le
  délai repartirait sans fin et le travail ne migrerait jamais). Rattrape aussi un démarrage sur batterie ou un
  événement manqué, là où les tâches planifiées Windows (filet, `roles/portable_windows`) ne le font pas.
- `roles/nomad/tasks/main.yml` : pose le réconciliateur, le service oneshot `empire-nomad-alimentation.service` et le
  timer `empire-nomad-alimentation.timer` (chaque minute, `OnBootSec`), **gatés sur `nomad_wsl`** — les portables
  FIXES (classe « portable ») ne sont pas touchés, leur drain par udev reste tel quel. L'EliteBook est client seulement
  (jamais votant Raft, `inventory/hosts.yml`) : le drainer ne menace pas le quorum ([R-29]).
- Socle : les deux unités sont inscrites `socle` dans `ci/regles/hors_nomad_exceptions.txt` et reconnues par `RE_SOCLE`
  (un job Nomad ne peut pas se drainer lui-même) ; le réconciliateur est glue locale-machine (aucun job Nomad ne lit
  l'alimentation de l'hôte), inscrit dans `ci/regles/pieces_depot.txt`, à la manière de `empire-gitops-racine.sh`.
- `tests/test_nomad_alimentation_wsl.py` : socle reconnu + barrière hors-Nomad verte, lecture de `/sys/class/power_supply`
  et des deux sens du drain, gate `nomad_wsl`, non-régression du drain udev des portables bare-metal.
- `docs/erreurs_connues/nomad.md` : panne W1 (WSL2 n'a pas l'alimentation côté Linux) et son réglage.

Zéro-perte : les tâches planifiées Windows restent le filet tant que le timer natif n'est pas prouvé live ; retrait
possible en suite. Réversible : `state: absent` au revert (aucun redémarrage de l'agent).

Refs #1069
