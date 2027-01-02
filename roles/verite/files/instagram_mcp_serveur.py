#!/usr/bin/env python3
"""Module 229 — serveur MCP Instagram (compte pro), CONSOMMATEUR ARGENT phare.

Expose la PUBLICATION Instagram réelle (image, reel, carrousel), la lecture des statistiques (insights), la liste des
publications récentes et la réponse aux commentaires, par l'API officielle Meta Graph, pour les 3 personas
(grace-blair, nicole-jacques, wowproductsclub). C'est le cœur qui fait l'argent : un Reel fini part sur le compte et
produit de l'engagement.

Choix du serveur (patron [D-02] « l'officiel, sinon fastmcp ») : il n'existe AUCUN serveur MCP Instagram/Meta officiel
de Meta ; les serveurs communautaires lus (joinhackyard/instagram-account-mcp ★2, 2 commits, dépend d'un tunnel
Cloudflare ; mikusnuz/meta-mcp ★44, sans file de publication, doc non alignée sur Meta) sont trop jeunes et tiennent les
JETONS « argent » d'un tiers. Pour le cœur argent, wrapper MINCE et auditable sur l'API Graph, enveloppe MCP par le SDK
OFFICIEL (mcp.server.fastmcp) — aucun code tiers ne tient les jetons. Comparaison au PR (esprit [R-25]).

ZÉRO secret en dur : les clés Meta/IG sont LUES AU RUNTIME depuis OpenBao (secret/data/fournisseurs/instagram-meta/*,
rendues par l'OpenBao Agent du job, fichier IG_ENV_FILE) ; jamais dans le code, jamais journalisées. Un jeton de persona
absent = cet outil répond une erreur claire « clés pas déposées » (le dépôt est le tap d'Ocyan), jamais un plantage.

La LOGIQUE MÉTIER (construction des requêtes Graph, lecture des réponses, portes sans-jeton) est pure et testable hors
ligne, sans réseau ni SDK (tests/test_instagram_mcp.py). Le SDK MCP et les appels HTTP sont des EFFETS : toute panne
remonte comme une erreur d'outil. `--selftest` prouve le CÂBLAGE du serveur (il démarre, enregistre ses outils, sait
bâtir une requête Graph valide) sans réseau ni clés — c'est ce que la sonde canari lance dans l'image.
"""
import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

# Les 3 personas (comptes Instagram Business d'Ocyan). Clés dans OpenBao : secret/data/fournisseurs/instagram-meta/<persona>.
PERSONAS = ("grace-blair", "nicole-jacques", "wowproductsclub")
GRAPH_HOTE = "https://graph.facebook.com"
# Version de l'API Graph. v21.0 expire le 21/01/2027 : NE PAS l'utiliser. Version courante sûre par défaut, réglable
# par IG_GRAPH_VERSION (Meta déprécie ~tous les ~2 ans ; l'ops la monte sans toucher au code).
GRAPH_VERSION_DEFAUT = "v23.0"
# Noms des outils MCP exposés (sert aussi au --selftest à dire combien).
NOMS_OUTILS = (
    "ig_personas",
    "ig_publier_image",
    "ig_publier_reel",
    "ig_publier_carousel",
    "ig_lire_insights",
    "ig_publications_recentes",
    "ig_repondre_commentaire",
)


# ------------------------------------------------------------------ configuration des personas (pur, testable)
def slug_env(persona):
    """grace-blair -> GRACE_BLAIR (préfixe des variables d'environnement de ce persona)."""
    return persona.upper().replace("-", "_")


def persona_config(env, persona):
    """Config d'un persona depuis l'environnement, ou None si son jeton d'accès est absent (porte : clés pas déposées).

    Pur : ne lit que `env` (un dict), jamais os.environ en dur, jamais le réseau. Le jeton n'est JAMAIS renvoyé dans un
    message d'erreur ni journalisé."""
    p = slug_env(persona)
    token = (env.get("IG_%s_ACCESS_TOKEN" % p) or "").strip()
    if not token:
        return None
    return {
        "persona": persona,
        "access_token": token,
        "ig_business_id": (env.get("IG_%s_BUSINESS_ID" % p) or "").strip(),
        "page_id": (env.get("IG_%s_PAGE_ID" % p) or "").strip(),
    }


def personas_configurees(env):
    """Personas dont le jeton est présent (prêts à publier)."""
    return [p for p in PERSONAS if persona_config(env, p) is not None]


def graph_version(env=None):
    env = os.environ if env is None else env
    return ((env.get("IG_GRAPH_VERSION") or GRAPH_VERSION_DEFAUT)).strip()


def url_graph(version, chemin):
    return "%s/%s/%s" % (GRAPH_HOTE, version, str(chemin).lstrip("/"))


# ------------------------------------------------------------------ construction des requêtes Graph (pur, testable)
def requete_conteneur(ig_user_id, version, media_type=None, image_url=None, video_url=None,
                      caption=None, children=None, is_carousel_item=False):
    """(méthode, url, params) pour POST /{ig-user-id}/media : crée le conteneur d'une image, d'un reel ou d'un carrousel.

    Séquence Meta : créer le conteneur (ici) -> POST /media_publish avec le creation_id rendu. image_url/video_url
    doivent être PUBLIQUES (Meta les télécharge). media_type REELS pour un reel, CAROUSEL pour le parent d'un carrousel
    (children = IDs des conteneurs enfants, chacun is_carousel_item=true)."""
    params = {}
    if media_type:
        params["media_type"] = media_type
    if image_url:
        params["image_url"] = image_url
    if video_url:
        params["video_url"] = video_url
    if caption is not None:
        params["caption"] = caption
    if children:
        params["children"] = ",".join(children)
    if is_carousel_item:
        params["is_carousel_item"] = "true"
    return ("POST", url_graph(version, "%s/media" % ig_user_id), params)


def requete_publication(ig_user_id, version, creation_id):
    """(méthode, url, params) pour POST /{ig-user-id}/media_publish : publie le conteneur (creation_id)."""
    return ("POST", url_graph(version, "%s/media_publish" % ig_user_id), {"creation_id": str(creation_id)})


def requete_statut(creation_id, version):
    """(méthode, url, params) pour GET /{container-id}?fields=status_code : FINISHED avant de publier."""
    return ("GET", url_graph(version, creation_id), {"fields": "status_code,status"})


def requete_insights(media_id, version, metrics):
    """(méthode, url, params) pour GET /{media-id}/insights. Métriques par défaut non dépréciées (reach, views, ...)."""
    metrics = metrics or ["reach", "views", "likes", "comments", "saved", "shares"]
    return ("GET", url_graph(version, "%s/insights" % media_id), {"metric": ",".join(metrics)})


def requete_publications_recentes(ig_user_id, version, limite=25):
    """(méthode, url, params) pour GET /{ig-user-id}/media : les médias du compte (base de la sonde publication-recente)."""
    return ("GET", url_graph(version, "%s/media" % ig_user_id),
            {"fields": "id,caption,media_type,timestamp,permalink", "limit": str(int(limite))})


# ------------------------------------------------------------------ lecture des réponses Graph (pur, testable)
def message_erreur(corps):
    """Message lisible d'une erreur Graph ({"error":{"code","message"}}), ou '' si pas une erreur."""
    d = corps if isinstance(corps, dict) else (json.loads(corps) if corps else {})
    e = d.get("error") if isinstance(d, dict) else None
    if isinstance(e, dict):
        return "Graph API erreur %s : %s" % (e.get("code"), str(e.get("message"))[:200])
    return ""


def extraire_id(corps):
    """ID rendu par Graph (création de conteneur ou publication) ; lève ValueError avec le message d'erreur sinon."""
    d = corps if isinstance(corps, dict) else json.loads(corps)
    if isinstance(d, dict) and d.get("id"):
        return d["id"]
    raise ValueError(message_erreur(d) or "réponse Graph sans id")


def compter_publications_du_jour(medias, jour_iso):
    """Nombre de médias du compte publiés le jour `jour_iso` (AAAA-MM-JJ) — cœur de la sonde plancher-reels-jour.

    Pur : décide sur la liste déjà rendue par GET /media (champ timestamp ISO 8601). Testable sans réseau ni clés."""
    n = 0
    for m in medias or []:
        ts = (m or {}).get("timestamp", "") if isinstance(m, dict) else ""
        if isinstance(ts, str) and ts[:10] == jour_iso:
            n += 1
    return n


# ------------------------------------------------------------------ SLI cadencé (pur, testable) — sondes de la fiche #229
# La fiche #229 mesure le métier par deux sondes lues de l'API de Meta : « publication-recente » (un média est paru dans
# la journée) et « plancher-reels-jour » (>= PLANCHER médias parus aujourd'hui). Ces fonctions décident sur la liste déjà
# rendue par GET /media ; elles ne passent au VERT qu'avec de vrais médias, donc restent illisibles tant qu'aucune clé
# n'est déposée (plafond honnête 4.x, fiche preuve.travail = a_poser). Le producteur les poussera (tranche 2, avec clés).
PLANCHER_REELS_JOUR = 3


def plancher_atteint(medias, jour_iso, plancher=PLANCHER_REELS_JOUR):
    """Vrai ssi au moins `plancher` médias sont parus le jour donné (sonde plancher-reels-jour)."""
    return compter_publications_du_jour(medias, jour_iso) >= plancher


def publication_recente_ok(medias, jour_iso):
    """Vrai ssi au moins un média est paru le jour donné (sonde publication-recente)."""
    return compter_publications_du_jour(medias, jour_iso) >= 1


# ------------------------------------------------------------------ effets HTTP (appelés par les outils, pas testés hors ligne)
def _http(methode, url, params, token, timeout=60):
    """Appel Graph. Le jeton voyage en en-tête Authorization (hors de l'URL, donc hors des journaux)."""
    data = None
    if methode == "GET" and params:
        url = url + "?" + urllib.parse.urlencode(params)
    elif params:
        data = urllib.parse.urlencode(params).encode()
    req = urllib.request.Request(url, data=data, method=methode,
                                 headers={"Authorization": "Bearer %s" % token})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        brut = e.read() or b""
        try:
            return e.code, json.loads(brut or b"{}")
        except ValueError:
            return e.code, {"error": {"code": e.code, "message": brut.decode("utf-8", "replace")[:200]}}


def publier_media(cfg, version, **conteneur):
    """Crée le conteneur puis le publie (séquence Meta) ; renvoie l'ID du média publié, lève sur erreur Graph."""
    _, url, params = requete_conteneur(cfg["ig_business_id"], version, **conteneur)
    _, corps = _http("POST", url, params, cfg["access_token"])
    creation_id = extraire_id(corps)
    _, purl, pparams = requete_publication(cfg["ig_business_id"], version, creation_id)
    _, corps2 = _http("POST", purl, pparams, cfg["access_token"])
    return extraire_id(corps2)


# ------------------------------------------------------------------ enveloppe MCP (SDK officiel ; import paresseux)
def _charger_fastmcp():
    """SDK MCP OFFICIEL d'abord (mcp.server.fastmcp), repli sur le paquet fastmcp. Paresseux : les fonctions pures et la
    CI s'importent sans aucun SDK."""
    try:
        from mcp.server.fastmcp import FastMCP  # SDK officiel modelcontextprotocol/python-sdk
        return FastMCP, "officiel"
    except Exception:  # noqa: BLE001
        from fastmcp import FastMCP  # repli
        return FastMCP, "fastmcp"


def _porte(persona, env):
    cfg = persona_config(env, persona)
    if cfg is None:
        raise ValueError("persona %r non configuré : clés Meta absentes du coffre OpenBao "
                         "(secret/data/fournisseurs/instagram-meta/%s, dépôt d'Ocyan requis)" % (persona, persona))
    if not cfg["ig_business_id"]:
        raise ValueError("persona %r : ig_business_id absent du coffre" % persona)
    return cfg


def construire_serveur(env=None, host="0.0.0.0", port=8000):
    """Bâtit le serveur FastMCP et enregistre les outils. Nécessite le SDK MCP (non requis pour les fonctions pures)."""
    env = os.environ if env is None else env
    FastMCP, _ = _charger_fastmcp()
    try:
        mcp = FastMCP("instagram-mcp", host=host, port=port)
    except TypeError:  # SDK sans host/port au constructeur
        mcp = FastMCP("instagram-mcp")
    version = graph_version(env)

    @mcp.tool()
    def ig_personas() -> dict:
        """Personas Instagram configurés (clés présentes dans le coffre) et ceux en attente du dépôt des clés d'Ocyan."""
        conf = personas_configurees(env)
        return {"configures": conf, "en_attente_de_cles": [p for p in PERSONAS if p not in conf],
                "graph_version": version}

    @mcp.tool()
    def ig_publier_image(persona: str, image_url: str, caption: str = "") -> dict:
        """Publie une IMAGE (image_url publique) sur le compte Business du persona, par l'API Graph de Meta."""
        cfg = _porte(persona, env)
        return {"persona": persona, "media_id": publier_media(cfg, version, image_url=image_url, caption=caption)}

    @mcp.tool()
    def ig_publier_reel(persona: str, video_url: str, caption: str = "") -> dict:
        """Publie un REEL (video_url publique) sur le compte Business du persona, par l'API Graph de Meta."""
        cfg = _porte(persona, env)
        return {"persona": persona,
                "media_id": publier_media(cfg, version, media_type="REELS", video_url=video_url, caption=caption)}

    @mcp.tool()
    def ig_publier_carousel(persona: str, media_urls: list, caption: str = "") -> dict:
        """Publie un CARROUSEL (2 à 20 images/vidéos, URLs publiques) sur le compte Business du persona."""
        cfg = _porte(persona, env)
        enfants = []
        for u in media_urls:
            video = str(u).lower().endswith((".mp4", ".mov"))
            kw = {"video_url": u} if video else {"image_url": u}
            _, url, params = requete_conteneur(cfg["ig_business_id"], version, is_carousel_item=True, **kw)
            _, corps = _http("POST", url, params, cfg["access_token"])
            enfants.append(extraire_id(corps))
        return {"persona": persona,
                "media_id": publier_media(cfg, version, media_type="CAROUSEL", children=enfants, caption=caption)}

    @mcp.tool()
    def ig_lire_insights(persona: str, media_id: str, metrics: list = None) -> dict:
        """Lit les statistiques (insights) d'un média : reach, views, likes, comments, saved, shares."""
        cfg = _porte(persona, env)
        _, corps = _http("GET", *requete_insights(media_id, version, metrics)[1:], token=cfg["access_token"])
        return corps

    @mcp.tool()
    def ig_publications_recentes(persona: str, limite: int = 25) -> dict:
        """Liste les publications récentes du compte (id, légende, type, horodatage) — base des sondes de publication."""
        cfg = _porte(persona, env)
        _, corps = _http("GET", *requete_publications_recentes(cfg["ig_business_id"], version, limite)[1:],
                         token=cfg["access_token"])
        return corps

    @mcp.tool()
    def ig_repondre_commentaire(persona: str, comment_id: str, message: str) -> dict:
        """Répond à un commentaire (POST /{comment-id}/replies) au nom du persona."""
        cfg = _porte(persona, env)
        _, corps = _http("POST", url_graph(version, "%s/replies" % comment_id), {"message": message},
                         cfg["access_token"])
        return {"persona": persona, "reply": corps}

    return mcp


def selftest(env=None):
    """Prouve le CÂBLAGE hors ligne et sans clés : une requête Graph se construit bien ET le serveur MCP s'initialise
    avec ses outils. C'est ce que la sonde canari lance dans l'image (docker run ... --selftest)."""
    env = {} if env is None else dict(env)
    version = graph_version(env)
    methode, url, params = requete_conteneur("17890000000000000", version, media_type="REELS",
                                             video_url="https://exemple.invalid/reel.mp4", caption="canari")
    assert methode == "POST" and url.endswith("/media") and params.get("media_type") == "REELS", "requête conteneur malformée"
    pmethode, purl, _ = requete_publication("17890000000000000", version, "CREATION_ID")
    assert pmethode == "POST" and purl.endswith("/media_publish"), "requête publication malformée"
    construire_serveur(env)  # lève si le SDK MCP manque ou si un outil est mal déclaré
    print("INSTAGRAM_MCP_SELFTEST OK : %d outils (%s), Graph %s, requete=%s"
          % (len(NOMS_OUTILS), ",".join(NOMS_OUTILS), version, url))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Serveur MCP Instagram (#229)")
    ap.add_argument("--selftest", action="store_true", help="prouve le câblage hors ligne puis sort")
    ap.add_argument("--host", default=os.environ.get("IG_MCP_HOST", "0.0.0.0"))
    ap.add_argument("--port", type=int,
                    default=int(os.environ.get("NOMAD_PORT_mcp") or os.environ.get("PORT") or 8000))
    a = ap.parse_args(argv)
    # Clés de persona rendues par l'OpenBao Agent dans un fichier (IG_ENV_FILE) : chargées dans l'environnement au
    # démarrage. Jamais dans le code ni les journaux.
    fichier = os.environ.get("IG_ENV_FILE")
    if fichier and os.path.isfile(fichier):
        with open(fichier, encoding="utf-8") as f:
            for ligne in f:
                ligne = ligne.strip()
                if ligne and not ligne.startswith("#") and "=" in ligne:
                    cle, val = ligne.split("=", 1)
                    os.environ.setdefault(cle.strip(), val.strip())
    if a.selftest:
        return selftest(os.environ)
    mcp = construire_serveur(os.environ, host=a.host, port=a.port)
    try:
        mcp.run(transport="streamable-http")  # SDK officiel : sert /mcp sur host:port
    except TypeError:
        mcp.run(transport="http", host=a.host, port=a.port)  # paquet fastmcp
    return 0


if __name__ == "__main__":
    sys.exit(main())
