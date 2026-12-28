# vllm-sr : priorité 50, il n'évince plus Backstage

FOCUS point 6. Refs #838. Le 28/12 à 11:11Z, `vllm-sr` (priorité 60, 4096 Mo) est passé de l'EliteBook à la tour. Backstage
(priorité 50) y a perdu sa place jusqu'à 12:15Z, d'où l'alerte `SloBudgetBackstageCatalogue`. Nomad n'évince un job que si
sa priorité est inférieure d'au moins 10 : `vllm-sr` passe de 60 à 50 dans `nomad/jobs/vllm-sr.nomad.hcl`. Sans place libre,
il attend en file. Test : `tests/test_vllm_sr_priorite.py`. Pas encore posé dans Nomad.
