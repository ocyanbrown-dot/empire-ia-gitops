## 31/12 15:45Z : verite, le préavis CPU du VPS ne réveille plus Hermes (FOCUS points 2 et 3)

Mesuré dans Prometheus à 15:38Z : `EauVpsVaDepasser55` s'est allumée 25 fois en 7 jours. Le 31/12, elle a réveillé Hermes
alors que le VPS était à 44 %, et renvoyé avec elle deux alertes déjà traitées (#826, #838). Or `hermes-gateway` est le plus
gros service du VPS pendant cette montée : environ 15 % des 2 coeurs, contre 1 % au repos. Le réveil ajoute donc à la charge
qu'il annonce.

Le préavis part sur ntfy seulement ; la page `SloBudgetEauVpsSous55` (vrai dépassement) réveille toujours Hermes. Test :
tests/test_alertes_preavis_vps_sans_reveil.py. Refs #17, #724.
