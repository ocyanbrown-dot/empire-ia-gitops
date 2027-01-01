## 17/12 : cinq unités --user en échec sans panne (FOCUS points 4 et 5), ADR 0015 (renuméroté à l'intégration : 0012 pris par bascule_quota)
- porte-sentinelle : R1 aligné sur l'ADR 0009. Les 4 fuites = providers ghost, ghost-tos, gratuit vers agentgateway
  (5798) + model.provider lu comme appel direct. R1 admet 5798 seulement si config_prod.yaml d'agentgateway ne sort que
  vers la porte 5799 (passerelle_r1.py, échec fermé), et un model.provider nommé par son entrée de providers ou, pour
  l'abonnement Claude, envoyé à la porte par ~/.hermes/.env. Sentinelle gardée : Gatus + ntfy ne la remplacent pas.
- lot-1-10-pointer, lot-21-30-pointer : ECHEC de Mem0 (retiré, remplacé par Honcho) et de honcho-ollama (LLM de la tour
  retiré) rendus succès seulement si les sondes du remplaçant sont vertes, sinon « TROU » et échec gardé ; l05-montage-mpt
  hors focus (chaîne Reel obsolète, 16:21), son verdict reste une donnée.
- branchements-sonde : ligne 73b en échec pendant un quota Ghost épuisé (ghost_quota.json frais) = code 75, succès
  déclaré ; toute autre ligne, ou 73b après le reset, reste un échec.
- coeur-veille : exit 3 sans lancement en échec = « rien à lancer », code 0 ; un lancement raté reste un échec.
- Rôle `issues_unites` (enveloppe issue_unite.py par surcharge systemd, commande d'origine inchangée) ; issue de chaque
  passage dans etat/issues_unites.json. Unités en échec relancées une fois, jamais de reset-failed.
- Testé dans le bac à sable : 31 cas des règles, section d) de R1 rejouée sur la config Hermes exportée (4 fuites avant,
  0 après ; agentgateway vers Ghost en direct : fuites gardées), rôle appliqué deux fois (idempotent), ansible-lint
  profil production. Non testé ici : systemd utilisateur et le vrai VPS.
