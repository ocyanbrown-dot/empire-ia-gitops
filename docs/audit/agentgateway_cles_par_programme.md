# Appel sans nom : une clé par programme (agentgateway v1.8.1, testé le 16/12 01:00 UTC)

Nom officiel du problème : identité de l'appelant non authentifiée (un en-tête X-Porte-Appelant qu'on peut oublier ou inventer).
Nom officiel de la solution : authentification par clé d'API par client (« API key authentication ») + règle d'autorisation CEL.
Module : agentgateway (déjà décidé, ligne 169), politique `apiKey` + `authorization`, sous `llm.policies`.

Pourquoi c'est mieux qu'un en-tête : sans clé, la passerelle refuse (401) avant tout appel. La clé porte elle-même
le nom du programme, et la passerelle écrit X-Porte-Appelant vers la porte 5799 à partir de la clé, en écrasant
ce que le programme aurait mis. Un programme ne peut donc ni oublier son nom, ni mentir sur son nom.

Essai local (binaire v1.8.1, faux GLM qui renvoie l'en-tête reçu) :
| Appel | Code | En-tête reçu par le modèle |
|---|---|---|
| sans clé | 401 | aucun appel |
| mauvaise clé | 401 | aucun appel |
| clé d'un programme non autorisé sur ce modèle | 403 | aucun appel |
| bonne clé, sans en-tête | 200 | porte=tos_production |
| bonne clé, en-tête menteur « menteur » | 200 | porte=tos_production |
| clé lue d'une variable d'environnement ($CLE_TOS) | 200 | porte=tos_production |

Bloc testé (les clés restent dans ~/.config/agentgateway/env sur le VPS, jamais dans ce dépôt) :
```yaml
llm:
  policies:
    apiKey:
      mode: strict
      keys:
      - key: $CLE_TOS_PRODUCTION
        metadata: {appelant: tos_production}
      - key: $CLE_REA_HEBDO
        metadata: {appelant: rea_hebdo}
    authorization:
      rules: ["apiKey.appelant in ['tos_production', 'rea_hebdo']"]
    transformations:
      request:
        set:
          x-porte-appelant: apiKey.appelant
```
Champs refusés par la validation : `apiKeyAuth`, `policies` sous un modèle, `frontendPolicies.authorization`.

Preuve continue : une sonde Gatus qui appelle sans clé et attend 401, et une avec la clé de test qui attend 200.
Filet dans le code du dépôt : règle Semgrep en pre-commit (ligne 53) qui refuse un appel vers 5798 sans clé.
