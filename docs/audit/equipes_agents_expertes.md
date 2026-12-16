# Équipes d'agents vraiment expertes : quel module ? (16/12 00:40 UTC)

Question d'Ocyan (00:18) : le ou les modules officiels les plus qualifiés du marché pour des équipes d'agents expertes dans leur domaine (production vidéo, équipes qui rapportent de l'argent, entretien des comptes et des boutiques, tous les rôles). Ootto et rea-unlimited ne donnent aucun résultat : les agents restent sous le seuil d'expertise, ne savent pas ce qu'ils font ni pourquoi, et ne vont pas chercher l'expertise avant d'agir.

## La réponse courte
Ce n'est pas le cadre d'agents qui manque. Hermes Agent (★273 013, v0.23.2) fait déjà travailler plusieurs agents ensemble (« Task Delegation », preuve du lot 4).
Ce qui manque, ce sont trois choses que les meilleurs systèmes ont et que les tiens n'ont pas :
1. **Le savoir du métier écrit pour chaque rôle** (règles, exemples gagnants, sources à relire avant d'agir).
2. **Une porte de qualité** qui bloque le travail médiocre avant qu'il sorte.
3. **Des tests qui rejouent les mêmes cas** après chaque changement, pour savoir si c'est mieux ou pire.

## Le nom officiel du problème
- **Fiabilité des agents** (agent reliability).
- **Systèmes multi-agents à procédures écrites** (SOP-encoded multi-agent systems, l'idée de MetaGPT).
- **Développement guidé par l'évaluation** et **analyse d'erreurs** (evaluation-driven development, error analysis).
- **Juge LLM comme porte de qualité** (LLM-as-a-judge quality gate ; « evaluator-optimizer » chez Anthropic).
- **Savoir procédural en compétences d'agent** (Agent Skills).

## Les preuves
- Étude MAST de Berkeley (1 600 traces, 7 cadres d'agents) : 44 % des échecs viennent de consignes et de rôles mal écrits, 32 % de la coordination, 24 % de l'absence de vérification. Ajouter une vérification : +15,6 %. Changer de cadre ne règle pas les 44 %.
- Anthropic, système de recherche multi-agents : +90 % sur leur évaluation interne, pour environ 15 fois plus de jetons. Le multi-agent aide, mais coûte cher.
- Hamel Husain : un juge calibré sur les verdicts réussi/raté d'un seul expert atteint plus de 90 % d'accord en environ 3 tours.
- GEPA : bat MIPROv2 de plus de 10 % et l'apprentissage par renforcement de 6 %, avec jusqu'à 35 fois moins d'essais.

## Comparaison
| Module | Étoiles | Version | Rôle | Verdict |
|---|---|---|---|---|
| Hermes Agent | 273 013 | v0.23.2 | ton agent, délègue à des sous-agents | garder |
| Agent Skills (standard) | 28 172 | standard ouvert | une compétence écrite par rôle, lue par Hermes | **ajouter** (258) |
| Langfuse (juge LLM) | 38 657 | 5.3.0 | porte de qualité, déjà en service chez toi | **allumer** (259) |
| Langfuse (jeux de tests, expériences) | même module | 5.3.0 | non-régression, remplace promptfoo retiré | **allumer** (260) |
| DSPy + GEPA | 39 540 + 7 852 | 3.5.0 + 0.1.4 | réécrit les consignes à partir des verdicts | plus tard (261) |
| CrewAI | 61 921 | 1.15.52 | cadre multi-agents | retiré (Hermes le fait) |
| LangGraph | 46 365 | 1.3.3 | cadre multi-agents | pas besoin |
| MetaGPT | 71 760 | 0.8.2 | procédures écrites | presque abandonné |
| AutoGen | 62 001 | 0.7.5 | cadre multi-agents | archivé |
| DeepEval | 20 266 | 4.3.7 | tests d'agents | Langfuse fait déjà ce travail |

## Ootto et rea-unlimited
- **Ootto** = Ootto-AI/claude-content-skills (★707) et claude-instagram-autopilot (★34, mis à jour le 02/07/2026). Ce sont des paquets de consignes, sans évaluation et sans porte de qualité. Chez toi : etat/ootto_ugc_bak (ootto_nuit.sh, ottoo.db, 5 fichiers d'agents : brand, edit, posting, research, video).
- **rea-unlimited** : introuvable en public. Chez toi : ~/empire-ia/rea (rea_hebdo.py, concurrents.json, Dockerfile), une veille hebdomadaire des concurrents.
- Le lot 5 lit ce qu'ils produisent vraiment.

## Ce que je propose (à toi de décider)
1. Garder Hermes.
2. Écrire une compétence par rôle au format Agent Skills : tes règles (BOITE_A_OUTILS, Kallaway, production ai ugc, qc conversation complete), tes exemples gagnants, et l'obligation de relire ses sources avant d'agir.
3. Allumer le juge de Langfuse comme porte de qualité. Il faut 30 à 50 de tes verdicts réussi/raté sur du vrai travail pour le calibrer au-dessus de 90 % d'accord avec toi. C'est la seule étape qui demande ton œil : personne d'autre ne connaît ton seuil de qualité.
4. Rejouer les mêmes cas avec les jeux de tests de Langfuse après chaque changement.
5. Plus tard : DSPy + GEPA pour améliorer les consignes tout seul à partir des verdicts.

## Sources
- arxiv.org/abs/2503.13657 (MAST)
- anthropic.com/engineering/building-effective-agents
- anthropic.com/engineering/multi-agent-research-system
- hamel.dev/blog/posts/llm-judge/
- arxiv.org/abs/2507.19457 (GEPA)
- arxiv.org/abs/2308.00352 (MetaGPT)
- agentskills.io
- github.com/NousResearch/hermes-agent (README v0.23.2)
