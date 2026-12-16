# Un accès MCP pour chaque service numérique d'Ocyan (15/12, 23:50)

Demande d'Ocyan (23:50) : « je veux pas juste instagram… TOUT services numérique que j'utilise je les veux en mcp d'une manière ou d'une autre ».

Comment j'ai choisi : d'abord le MCP publié par l'éditeur lui-même. S'il n'existe pas, le plus suivi qui passe par l'API officielle du service (pas de grattage de site, pas d'API cachée). Étoiles et dernier envoi de code vérifiés aujourd'hui par la recherche GitHub. Rien n'est installé : chaque ligne attend ton oui, sauf Instagram (ton OK de 23:50).

D'où vient la liste des services : le système (VPS, registre) et ton courriel des 120 derniers jours (reçus, comptes, avis).

## Réseaux sociaux et contenu (Grace, Nicole, ventes)

| Service | Module retenu | De l'éditeur ? | Étoiles, dernier code | Ce qu'il fait pour toi |
|---|---|---|---|---|
| Instagram | joinhackyard/instagram-account-mcp (ton OK 23:50) | non, mais API officielle de Meta | ★2, 11/12/2026 | publier Reels, stories, carrousels ; répondre aux commentaires et DM ; statistiques ; meilleure heure |
| Instagram (comparé) | mikusnuz/meta-mcp | non, API officielle de Meta + Threads | ★39, 19/10/2026, npm 2.2.2 | même travail, un peu plus suivi ; voir la note 1 |
| Pages Facebook | HagaiHen/facebook-mcp-server | non, API officielle (Graph) | ★242, 14/12/2026 | publier, planifier, modérer les commentaires, statistiques |
| Meta Ads | mcp.facebook.com/ads | **oui, Meta** | hébergé, sorti le 16/07/2026 | campagnes, pubs, rapports |
| TikTok | IvanBBaev/tiktok-mcp | non, API officielle de TikTok | ★2, 07/12/2026 | publier vidéos et carrousels, planifier, statistiques |
| TikTok (autre voie) | outils TikTok du connecteur Higgsfield officiel | oui (Higgsfield) | hébergé | publier sur TikTok ; vus dans la liste d'outils, pas testés |
| TikTok Ads | business-api.tiktok.com/open_mcp | **oui, TikTok** | hébergé | pubs seulement |
| YouTube | pauling-ai/youtube-mcp-server | non, API officielles de YouTube | ★44, 23/10/2026, PyPI 0.3.1 | téléverser, miniatures, répondre aux commentaires, statistiques, revenus |
| Canva | api.canva.com/connect/v1/mcp | **oui, Canva** | hébergé, 27/10/2026 | créer, modifier, exporter visuels et vidéos |
| Higgsfield | mcp.higgsfield.ai/mcp | **oui, Higgsfield** | hébergé | images, vidéos, Genjutsu, Soul ; coûte des crédits même sur les modèles illimités |
| Whop (EverSell est vendu par Whop) | mcp.whop.com/mcp | **oui, Whop** | ★5, 15/12/2026 | produits, adhésions, paiements |
| EverSell | **aucun** | | | aucune API publique trouvée ; ça reste ton navigateur |
| Skool | **aucun qui passe par une API officielle** | | | Skool n'a pas d'API publique ; le seul MCP (★65) utilise ton cookie de session : écarté |
| Amazon (affiliation) | houtini-ai/amazon-creators-mcp | non, Creators API officielle | ★4, 12/12/2026, npm 0.4.3 | chercher des produits, faire les liens affiliés ; Amazon exige 10 ventes en 30 jours pour ouvrir cette API |
| Telegram | chigwell/telegram-mcp | non, API officielle de Telegram | ★2 247, 15/12/2026 | lire et envoyer tes messages |

## Outils de travail et système

| Service | Module retenu | De l'éditeur ? | Étoiles, dernier code | Ce qu'il fait pour toi |
|---|---|---|---|---|
| Gmail, Drive, Docs, Sheets, Agenda | serveurs MCP de Google | **oui, Google** | hébergé | courriel, fichiers, agenda ; demande un projet Google Cloud (gratuit) |
| GitHub | github/github-mcp-server | **oui, GitHub** | ★35 301, 15/12/2026 | dépôts, demandes de changement, Actions |
| Cloudflare | mcp.cloudflare.com (cloudflare/mcp) | **oui, Cloudflare** | ★1 269, 15/12/2026 | toute l'API : tunnels, DNS, Access |
| Hostinger | hostinger/mcp | **oui, Hostinger** | ★184, 15/12/2026, npm 10.12.4 | VPS, domaines, DNS, facturation |
| Stripe | mcp.stripe.com (stripe/ai) | **oui, Stripe** | ★2 136, 15/12/2026 | paiements (Défi du 1 $) ; à partir du 11/01/2027 il faudra une clé d'agent ou OAuth |
| Shopify | Shopify MCP (mcp.shopify.com) | **oui, Shopify** | hébergé, accès anticipé | gérer la boutique |
| Railway | `railway mcp` dans la CLI officielle | **oui, Railway** | railwayapp/cli ★638, 5.89.3 | projets, déploiements, journaux |
| Langfuse | point MCP intégré à Langfuse | **oui, Langfuse** | fourni avec Langfuse | prompts, traces, scores |
| Prefect | PrefectHQ/prefect-mcp-server | **oui, Prefect** (bêta, lecture seule) | ★58, 14/12/2026 | surveiller flows et exécutions |
| Nomad | kocierik/mcp-nomad | non (HashiCorp n'en publie pas pour Nomad) | ★61, 13/12/2026 | jobs et nœuds du cluster |
| Microsoft (Outlook, OneDrive) | Softeria/ms-365-mcp-server | non, API officielle (Graph) | ★1 222, 15/12/2026 | courriel, agenda, OneDrive |
| Apple iCloud | **aucun officiel** | | | Apple n'a pas d'API iCloud publique ; seul l'agenda passe par CalDAV (langmail/caldav-mcp ★118) |

Services personnels vus dans ton courriel et laissés de côté (dis-le si tu les veux) : Wealthsimple (argent : je n'agis jamais sur un compte de placement), Aeroplan, ProGym, Qustodio, Supercell.

## Les générateurs que tu as nommés

| Ce que tu as dit | Module réel | Ce qu'il fait | Verdict |
|---|---|---|---|
| « api anything » | **PrefectHQ/fastmcp** (★29 002, 4.2.10 du 15/12/2026), fonction from_openapi | prend la description officielle d'une API et en fait un MCP, avec ta propre clé | **le plus qualifié** pour tout service qui a une API officielle mais pas de MCP |
| « cli anything » | HKUDS/CLI-Anything (★73 894) | fabrique une ligne de commande pour un logiciel qui n'en a pas (GIMP, Blender) ; ne fait pas de MCP | utile seulement pour un logiciel sans API ni CLI |
| « mcp anything » | aucun dépôt de ce nom | | Hermes appelle déjà toute ligne de commande lui-même : une CLI n'a pas besoin d'être emballée en MCP |
| (vu en cherchant) | goodnight000/api-anything (★4 479) | apprend les requêtes cachées d'un site | **écarté** : passe par le site, pas par l'API officielle, risque de bannir tes comptes |
| (vu en cherchant) | ComposioHQ/composio (★31 607) | centaines de connecteurs hébergés chez eux | écarté pour l'instant : tes accès passeraient par leur serveur, l'auto-hébergement est réservé aux entreprises |

## Notes

1. **Instagram** : tu as dit OK pour instagram-account-mcp (★2). J'ai trouvé mikusnuz/meta-mcp (★39), qui passe aussi par l'API officielle et fait aussi Threads. Les deux sont de petits projets. Je garde ton choix et je mets les deux en mode vérifier côte à côte.
2. **Ton étape pour Instagram, Facebook et TikTok** : ces API demandent que tu crées une app chez Meta et chez TikTok (création de compte développeur, conditions, bouton Autoriser). Pour lire et envoyer des DM Instagram, Meta doit aussi approuver la permission instagram_manage_messages, peu importe le module.
3. **Le cache Redis (ligne 103)** : il part le jour où agentgateway remplace LiteLLM. agentgateway n'a pas de cache de réponses (lu dans sa doc à 22:46). Le travail « même appel deux fois » va alors au cache_policy de Prefect (décidé) et aux skills de Hermes.

## Suivi (Ocyan 16/12 00:04 : « je veux un suivi là-dessus »)
| Date | Avancée |
|---|---|
| 15/12 23:50 | 23 services inventoriés, un module retenu par service, inscrits au registre 229 à 252 |
| 16/12 00:20 | Instagram (179, 229) : décidé par Ocyan ; attend son app Meta (son étape). Les autres : en attente de son oui |
| 16/12 00:45 | fastmcp (251) décidé par Ocyan 00:18. Apps Meta et TikTok : Ocyan 00:18 OK pour les créer et cliquer « Autoriser » (étapes données quand on y arrive). |
