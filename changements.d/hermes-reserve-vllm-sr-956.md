### Hermes : la réserve CPU de vllm-sr n'est plus signalée avant sa première décision (FOCUS point 3, #956)

- roles/verite/templates/regles_verite.yml.j2 : ReservationCpuFantome écarte vllm-sr tant que
  llm_decision_evaluation_total vaut 0. L'alerte revient seule dès que la porte appelle le routeur.
- roles/verite/templates/alertmanager.yml.j2 : le groupe à part de vllm-sr, devenu inutile, est retiré.
- resources.cpu de vllm-sr ne change pas : son besoin au travail n'a jamais été mesuré.
