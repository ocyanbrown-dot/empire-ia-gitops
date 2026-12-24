## 24/12 : nettoyage « une seule réalité » — références mortes et placeholders périmés (FOCUS point 6, Refs #748)

Suite à un audit par 11 agents (lecture seule, défauts vérifiés EN DIRECT) de la pagaille documentaire, correction des
défauts PROUVÉS sûrs (texte/données uniquement, aucune décision de conception, aucun changement de comportement). Chaque
correction a été re-confirmée live avant écriture (un défaut du rapport — #126 traces-hermes-langfuse — a été ÉCARTÉ
parce que la sonde est réellement absente live : retirer « à poser » y aurait créé une fausse info).

Références de fichiers mortes :
- `docs/REGISTRE_MODULES.md` (module 48) : `inventory/modules.yml, registre_modules.md` (inexistants) → les vrais
  registres `docs/SLO_MODULES.json, docs/REGISTRE_MODULES.md`.
- `README.md` (ligne « Nouvel appareil Linux ») : `amorcage/nouvel_appareil.sh` (retiré le 15/12, remplacé par le rôle
  artis3n.tailscale.machine) → la vraie méthode déjà décrite plus bas (Tailscale officiel + hosts.yml + un commit). La
  colonne « Remplace » qui nomme encore le script retiré est laissée (elle documente correctement ce qui a été remplacé).
- `docs/PIECES_MAISON.md` : pointeur dépôt mort `roles/eau_top/files/eau_cause.py` (rôle sans dossier files/) →
  « retiré du dépôt ; nettoyage dans roles/eau_top/tasks/main.yml ».

Placeholders « (à poser) / sonde à poser » PÉRIMÉS (sonde vérifiée live=1 ; module déjà en service) :
- #21 `tunnel-prefect-vps` (niveau 5 ; sonde live=1) ; #115 `nomad-services` (live=1) ; #344 `molecule-barriere` (live=1).
  (#126 `traces-hermes-langfuse` NON corrigé : sonde absente live.)

Chiffres contredits par le live :
- `docs/REGISTRE_MODULES.md` (module 357 Prometheus) : `100.64.0.2:9090` (port mort, 000) → `:9095` (le seul :9090 du dépôt).
- Module 290 (Nomad), dans `docs/REGISTRE_MODULES.md` ET `docs/SLO_MODULES.json` (module + depend_de) : « trois serveurs /
  portables = clients seulement » → « cinq serveurs (tour, VPS, portables 1-3), tolérance 2 » (live : `nomad server members`
  = 5, `count(nomad_raft_appliedIndex)` = 5, `failure_tolerance` = 2 ; [R-29]). L'EliteBook/portable_linux reste client.

- Comportement inchangé : aucun fichier `.py` ni logique touchés ; seules des données JSON et de la documentation.
- Refs #748. Défauts restants (décision/risque/coordination) non traités ici et listés en passation : orphelins SLO
  Zone C, balayage VPS 30 %→55 % (comments+tests couplés), expansion de la matrice maillage, restic #268 (garde du
  template), volume orphelin honcho-postgres (destructif), job relayeur, digests des canaris, redéploiement ollama-embed.
