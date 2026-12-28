## 28/12 ~17:30 (Toronto) : porte d'embeddings — délai court + budget sonde, le vecteur tient malgré un appareil lent (FOCUS point 6)

Réglage de fiabilité de la porte d'embeddings (module 195, affine la PR #847 déjà fusionnée). `Refs #777`, `Refs #845`.
Aucun secret au dépôt ; [D-37]/[R-18].

**Mesuré en live (28/12).** Un embed SEUL par la porte expirait ~25 % du temps à 20 s : le routeur pondéré envoie
~27 % des appels vers un appareil étriqué (2,6 Gio) momentanément figé ; avec un délai par-déploiement de 20 s,
l'appel PEND les 20 s entiers AVANT que `num_retries` ne retombe sur l'appareil capable — et le client (la sonde,
Honcho, Graphiti) expire d'abord. Un étriqué ne finit de toute façon jamais un gros lot, donc le long délai ne lui
servait à rien.

**Correctif (délai court + reprise + budget client), sans retirer aucun appareil ni aucun test :**
- `nomad/jobs/porte-litellm.nomad.hcl` : délai par-déploiement `timeout` 20 → **10 s** (les 4 embedders). Le gros
  (portable_linux, 16 Gio) fait même un gros lot en < 8 s ; 10 s écarte vite un appareil figé pour que `num_retries`
  (6) + `cooldown 180 s` retombent sur le capable dans le budget du client. Aucun repli vers un autre modèle.
- `nomad/jobs/canari-embeddings.nomad.hcl` : `DELAI` 20 → **45 s**. Les étriqués ne sont pas MORTS mais LENTS
  (ils rendent un vrai vecteur en 8-40 s sous pression mémoire) ; 45 s laisse la porte écarter+reprendre et mesure
  l'indisponibilité RÉELLE, pas une reprise en cours. La sonde exige toujours un vrai vecteur de 768 nombres par
  appareil + porte (test inchangé).

**Preuve en live.** Après réglage : 15 embeds seuls par la porte d'affilée = 15/15 (moy ~1,8 s, pire 17 s, 0 échec) ;
canari : les 5 séries (`portable_linux`, `portable1-3`, `porte`) à 1, `count(max_over_time[2h])` = 5. Les appareils
figés sont relancés par le contrôle `vrai-vecteur` (check_restart) et écartés par le routeur — step 3/4 du plan en
action. `docs/erreurs_connues/embeddings_nomic.md` note l'étriqué lent (déjà présent). Jobs déjà en service en live.
