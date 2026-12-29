### BERTopic : lots de 4 textes, sous le délai de 10 s de la porte d'embeddings (Refs #755)

- FOCUS point 2. Chaque flux `bertopic-groupes` échouait au lot 1 : la porte LiteLLM coupe un appareil à 10 s et
  l'écarte 180 s, un lot de 16 en demande 12 à 16 sur la machine la plus rapide. `LOT` passe de 16 à 4 (3 à 5 s).
- Trois tests simulaient encore la réponse d'Ollama, rouges sur main depuis le passage à `/v1/embeddings` (#847) :
  remis au format réel.
