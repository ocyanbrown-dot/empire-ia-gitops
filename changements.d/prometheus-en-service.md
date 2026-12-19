### Prometheus (357) : la cible cAdvisor de la tour collectée à nouveau (FOCUS point 6, [F-19])

- FOCUS point 6 : objectif prometheus-collecte en échec (budget 30 j à -0,48, lu 19/12 23:03Z) ; 99 % des erreurs venaient
  de cAdvisor sur la tour : /metrics de 31,9 Mo (étiquettes Docker container_label_* copiées sur chaque série), 18 à
  27 s par collecte pour un délai de 10 s, puis OOM. cAdvisor lancé avec --store_container_labels=false (oui d'Ocyan
  19/12 23:1xZ pour toucher le job du module 583). Rien ne lisait ces étiquettes. Test tests/test_cadvisor_etiquettes.py.
