## 28/12 : Hermes (alertes), Langfuse illisible ne met plus LiteLLM au rouge (FOCUS point 4)

Closes #808. slo-litellm rouge le 28/12 à 06:35Z alors que le proxy répondait.

- roles/passage_litellm/files/preuve_passage.py : Langfuse pas lu = ILLISIBLE, aucun battement poussé, pour les deux
  sondes (charte, règle 3). Proxy muet et contournement du proxy restent rouges.
- tests/test_passage_langfuse_illisible.py : les deux premiers tests échouent sur main.
