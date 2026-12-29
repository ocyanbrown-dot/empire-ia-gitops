## Vérité : le passage LiteLLM ne coupe plus le réconciliateur quand le Langfuse de la tour est inconnu du VPS — FOCUS point 6

Sur le VPS, `passage_litellm_langfuse_web` tombait à `None` (et non `''`) quand le fait `langfuse_web_url` de la tour
n'était pas propagé : `hostvars[tour].langfuse_web_url | default(langfuse_web_url) | default('')` laisse passer un
`None` défini (le filtre `default` sans `true` ne remplace que l'indéfini). Le `when: ... | length > 0` de l'assertion
plantait alors (`object of type 'NoneType' has no len()`), faisant échouer le play du VPS à chaque cycle du
réconciliateur — donc aucune convergence dépôt→live.

Correctif : `default('', true)` (mode booléen, qui remplace aussi `None`/vide) à la définition du défaut
(`roles/passage_litellm/defaults/main.yml`) et au garde de l'assertion (`roles/passage_litellm/tasks/main.yml`).
Le VPS, qui ne connaît pas l'URL publique du Langfuse de la tour, saute proprement l'assertion de port au lieu de
casser. Aucun changement de comportement sur la tour (où le fait est défini).
