### Modules : plan de mise en service de LiteLLM (23 et 52), erreurs connues lues dans BerriAI/litellm

- FOCUS point 6 (socle de [F-17], « LiteLLM porte + cache ») : docs/plans/litellm_23_52.md donne les étapes jusqu'au
  niveau 5 (preuves de la fiche, tags `passage` et `verite`) et, pour chaque étape, les erreurs connues tirées des
  issues de BerriAI/litellm et de docs/erreurs_connues, avec leur correctif.
- docs/erreurs_connues/passage_litellm.md n° 17 : budget de Sloth négatif juste après la naissance de l'objectif
  litellm-cache-sert (moyenne sur 30 j de quelques envois). Rien à pousser : on attend que le canari ait accumulé
  assez d'envois.
