### Pièces maison : eau_cause.py, deux tâches de Hermes et faire-un-reel.py retirés (oui d'Ocyan du 19/12 16:01Z)

- FOCUS point 5. Issue #19.
- eau_cause.py retiré du dépôt et des machines, avec ses relevés figés (etat/eau_cause_*, etat/eau_pointes_*) : cAdvisor
  le remplace (règle service_systemd:cpu:coeurs). La minuterie empire-eau-cause garde seulement la lecture du swap.
  Ocyan : « règle moi ça. Et en autant que ya pas de homemade et que du officiel [...] Donc oui ».
- Tâches de Hermes audit-doctrine-integrite et strangler-executeur retirées par `hermes cron remove` (« je dis oui aux
  deux ») ; faire-un-reel.py retiré de l'archive (« je dis oui a tout »).
- Rouge puis vert : tests/test_retraits_oui_19dec_16h.py (4 rouges sur main) ; essais de eau_cause.py retirés avec lui.
