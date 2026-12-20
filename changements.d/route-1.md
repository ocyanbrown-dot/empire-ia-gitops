### Route naturelle, pièce 1 : identité de charge Nomad + variables standard des SDK dans chaque job (issue #635)

- FOCUS point 3 (l'eau : tout ce qui tourne est un job Nomad et prend la même route, sans mur).
- Ocyan 20/12 00:42Z : « Il faut juste que ça se fasse naturellement. Comme de l'eau qui s'en va retrouver une
  rivière… il faut pas que ça rentre dans des murs ».
- Chaque tâche de nomad/jobs reçoit d'office son jeton signé par Nomad (identité « passerelle », audience
  empire-passerelle) et OPENAI_BASE_URL, ANTHROPIC_BASE_URL, OPENAI_API_KEY, ANTHROPIC_AUTH_TOKEN (variable Nomad
  partagée nomad/jobs, posée par le play « Jobs Nomad ») ; les SDK officiels les lisent nativement.
- Serveurs Nomad : oidc_issuer (claim iss, découverte OIDC) pour que agentgateway vérifie le jeton (jwtAuth).
- Preuve : job périodique canari-route (smallstep/step-cli vérifie signature, émetteur, audience), objectif Sloth
  slo/route-naturelle.yaml, fiche 588. Test : tests/test_route_naturelle.py (rouge sur main, vert ici).
