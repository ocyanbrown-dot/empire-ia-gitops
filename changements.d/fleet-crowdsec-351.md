# CrowdSec (#351) — bâti de bout en bout : décision → blocage réel dans le pare-feu — FOCUS point 6

Refs #337.

Module 351 **CrowdSec** (garde active : bloque les adresses qui attaquent, là où Falco ne fait que les voir). Live avant
cette PR : niveau 1 (décidé), `illisible = 2` ; aucune installation (ni rôle, ni unité, ni sonde), seulement la fiche.
Décidé par Ocyan le 16/12 21:59 UTC « je dis oui! » ([D-12], registre 351). Cette PR **bâtit l'installation complète et
sa preuve de TRAVAIL** (la charte : le travail, pas « le service répond). Elle ne peut pas atteindre EN SERVICE
elle-même : l'agent sera posé au prochain passage root (réconciliation `empire-gitops-racine`, qui applique les plays
`root` dont le rôle a changé), puis le module montera seul quand le canari battra vert (palier de probation ~1 h).

- `roles/crowdsec/` (nouveau) : dépôt apt officiel du projet (packagecloud), agent `crowdsec` installé et démarré
  **avant** le videur `crowdsec-firewall-bouncer-nftables` (pour que le postinst enregistre le bouncer auprès de l'API
  locale). Le rôle ne touche jamais la config du videur (elle porte la clé api_key ; mode nftables par défaut du paquet).
  Calqué sur `roles/falco` (vérif avant tout redémarrage) et `roles/osquery` (install officiel).
- Canari horaire root (`empire-crowdsec-canari` : programme + service + timer) : pose une VRAIE décision de ban sur
  `192.0.2.10` (TEST-NET-1, RFC 5737, jamais routée), attend jusqu'à 60 s que le videur l'écrive dans le pare-feu
  nftables, la retire, puis écrit `empire_crowdsec_canari_ok{machine=…}` (collecteur textfile de node_exporter) et pousse
  le battement Gatus `crowdsec-canari-<machine>`. Vraie entrée (décision) → vraie sortie (blocage réel). Calqué sur le
  bilan Falco (root, pousse Gatus, jeton lu sur l'hôte jamais dans Git).
- `roles/gatus_preuves/templates/50-lot9b.yaml.j2` : battements `crowdsec-canari-vps` et `crowdsec-canari-tour` (group
  garde, 70 min) — noms neufs, aucun doublon name+group.
- `slo/crowdsec.yaml` (nouveau) : objectif Sloth `crowdsec-travail` (service `crowdsec`), SLI = part du temps où la
  décision devient blocage sur **chaque** machine (min des deux canaris), alertes page + ticket. Calqué sur `slo/osquery.yaml`.
- `roles/verite/defaults/main.yml` : `crowdsec` ajouté à `verite_slo` (génère la sonde `slo-crowdsec`, preuve niveau 5).
- `docs/SLO_MODULES.json` fiche 351 : `preuve.travail.sloth = [["crowdsec","crowdsec-travail"]]` (remplace `a_poser`),
  preuves installe/démarré/répond sur les battements par machine (sans `=~`, règle 9), `preuve.canari` sur
  `empire_crowdsec_canari_ok{machine="tour"}` (fraîcheur < 4500 s), `sli_requete` réécrite sur la mesure live.
- `docs/erreurs_connues/crowdsec.md` (nouveau, [R-15]) : base d'erreurs connues lue avant l'installation (9 pannes).
- `ci/regles/pieces_depot.txt` : le programme du canari inscrit (zéro maison, [F-05]).
- `site.yml` : play « Garde active (CrowdSec) » (`hosts: vps:tour`, `tags: [root, crowdsec]`), après osquery.
- `molecule/default/converge.yml` : le rôle `crowdsec` rejoue dans le lot `noyau` (à côté de falco) — parité exigée
  par `ci/molecule_lots.sh` (converge.yml et lots.json listent les mêmes rôles). Les tâches couplées à l’hôte (dépôt apt,
  agent, videur nftables, cscli, minuterie) portent le tag `molecule-notest`, comme les tâches Nomad de `roles/falco`.
- `policy/maillage/ip_publique.rego` : `192.0.2.10` (TEST-NET-1, RFC 5737) ajoutée aux adresses de tiers (comme le
  `1.1.1.1` du canari verite) — fausse IP « attaquante » du canari, jamais un appareil du maillage ; la garde adresses
  (Issue #37) refusait cette IP écrite en clair dans `roles/crowdsec/defaults/main.yml`.

Reste au lead : **fusionner**. L'installation et la montée en niveau se font ensuite seules (passage root + canari +
probation) ; aucune valeur de secret n'est dans le dépôt (jeton Gatus lu sur l'hôte).
