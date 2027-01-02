# Module 338 changedetection.io jusqu'à EN SERVICE

Nouveau service Nomad `changedetection` (image dgtlmoon/changedetection.io 0.71.5 figée par empreinte, tour, réseau
host confiné à 127.0.0.1:5338 par LISTEN_HOST — le registre Docker occupe déjà :5000 —, datastore persistant monté
`/var/lib/changedetection-nomad`), qui surveille les pages de nouveautés qui n'ont pas de flux. Plus sa sonde de
travail cadencée `changedetection-releve` (job Nomad Docker, toutes les 6 h, tour) : elle pilote l'API v1 (jeton
auto-généré lu dans le datastore monté en lecture seule), s'assure que les 4 pages suivies (Z.ai/zai-org, OpenAI,
Anthropic, NousResearch) sont surveillées, force leur relecture, et ne pousse le battement Gatus vert que si les 4 ont
été relues depuis moins de 7 h ET sans erreur.

SLO `changedetection-travail` (slo/changedetection.yaml) ajouté à `verite_slo` ; fiche #338 passée en direct
(sli_requete sans « sonde à poser », preuve.travail Sloth) ; endpoint Gatus `changedetection-releve` (battement 7 h).
La détection de changement est faite par l'outil officiel ; la sonde ne fait que configurer, déclencher et juger — une
preuve de travail, pas de logique maison. Refs #405.

FOCUS point 6 : un module décidé de plus poussé jusqu'à EN SERVICE, vers le chapitre terminé (tous les modules EN
SERVICE).
