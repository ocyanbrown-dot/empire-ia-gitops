# Passerelle agentgateway sous Nomad (NOMAD_PARTOUT)

FOCUS point 5 (zéro maison, une seule réalité) : la porte LLM unique du VPS — agentgateway v1.8.1, GLM flash +
budgets par appelant — était un service systemd --user hors de Nomad et hors GitOps, en contradiction avec la règle
« TOUT doit être un job nomad » (Ocyan 20/12). Cette étape pose son job Nomad `nomad/jobs/agentgateway.nomad.hcl`,
**DORMANT** par la contrainte `meta.agentgateway_nomad` : tant que la bascule n'a pas coupé le service systemd et posé
le meta sur le VPS, aucune allocation n'est placée, aucun port n'est disputé, la porte vivante reste intacte.

La configuration et les secrets (clé amont Ghost, clé de session, clés Langfuse) passeront par la variable Nomad
`nomad/jobs/agentgateway`, rendue par le rôle `bascule_glm` depuis les fichiers 0600 du VPS — jamais dans Git. La base
de budgets `data.db` (ADR 0012) est montée depuis le dossier hôte existant, au même chemin : mêmes octets, zéro-perte.

La bascule elle-même (arrêt du service systemd, pose de la variable et du meta, essai à blanc d'une copie sur d'autres
ports avant toute coupure, retour prêt) suit dans une étape dédiée. Preuve rouge→vert : `tests/test_agentgateway_nomad.py`.
