## Actionneur indépendant du cerveau : veilleur d'unités (auto-guérison à l'exécution) — FOCUS point 2

Refs #1035.

**Squelette (FOCUS point 2 [F-02]) :** la remédiation d'une panne à l'exécution ne dépend plus du cerveau. Le moteur
d'actionneurs du pack StackStorm `empire` (règle `empire.remediation` → action `remedier_unite`, reset-failed+restart
d'une unité `systemctl --user` du VPS) est prouvé — 1717 exécutions « succeeded » — mais son SEUL déclencheur était
Hermès, qui publiait des gestes sur le bus NATS `empire.gestes.>`. Hermès dormant (volontaire) → moteur dormant depuis
le 23/12. Ce lot ajoute une horloge **indépendante du cerveau**.

**Ce qui est ajouté (pack `empire`, déployé+enregistré par le rôle `stackstorm_pack` déjà en service) :**
- `rules/veille_unites.yaml` : règle déclenchée par `core.st2.IntervalTimer` (moteur `st2timersengine`, déjà en
  service), toutes les 5 minutes, sans aucun appel de modèle ni aucun geste d'Hermès.
- `actions/veiller_unites.yaml` + `actions/veiller_unites.sh` : action `remote-shell-script` (mêmes garde-fous
  immuables que `remedier_unite` : `godadmin`, clé `/home/stanley/.ssh/st2_vps`, jamais `sudo`). Sur le VPS le script
  (1) **MONITOR** : liste `systemctl --user --failed` et les expose dans le textfile node_exporter
  (`empire_unite_user_echec`, `empire_veilleur_unites_*`) — aujourd'hui ces pannes d'unités `--user` sont invisibles de
  toute la ruche (seul Hermès les voyait) ; (2) **EXECUTE borné** : `reset-failed`+`restart` UNIQUEMENT les unités de la
  liste d'autorisation reçue en paramètre.

**Sûreté (invariant vérifié en direct) :** une pause VOULUE est `inactive/dead`, jamais `failed`. En ne touchant que les
unités `failed` ET sur liste d'autorisation, le veilleur ne réveille JAMAIS une pause voulue et ne pilote aucune unité
hors liste. La liste d'autorisation démarre **vide** : on arme une unité à la fois, après avoir réglé sa cause racine et
vérifié qu'un restart est le bon remède (p. ex. `clics-releve` plante sur un script manquant, `holmes-garde@…` sur un
drapeau CLI périmé : un restart y serait un contournement, pas une guérison — ces deux-là sont exposés, jamais relancés).
Réversible : retirer les deux fichiers du pack et réenregistrer supprime la règle et l'action.

**Pièce maison assumée ([F-05], `ci/regles/pieces_depot.txt`) :** `veiller_unites.sh` est une fine colle, pas un module
maison qui doublerait l'officiel — il PILOTE le module officiel StackStorm (le moteur d'actionneurs `empire`, déjà EN
SERVICE #31) et le textfile node_exporter. Aucun module officiel ne fait « lire `systemctl --user --failed` du VPS et
alimenter le moteur de remédiation sans le cerveau » ; c'est exactement le rôle de colle d'un capteur/action st2, au même
titre que `geste_nats.py` déjà listé. Remplaçant à terme : un capteur st2 natif, si un jour il couvre `systemctl --user`.

Tests (`tests/test_veiller_unites.py`) : la règle utilise bien l'horloge st2 (pas un geste), l'action garde les
garde-fous immuables, et le script — exécuté avec un `systemctl` bouchonné — ne `restart` que les unités failed ET
armées (jamais une unité hors liste), fait `reset-failed` avant `restart`, compte les échecs sans boucler, et écrit les
métriques Prometheus.
