#!/usr/bin/env python3
"""preuve_satellites_langfuse.py : sondes RÉELLES des satellites de Langfuse (modules 35 et 259 de docs/SLO_MODULES.json).

Rien écrit à la main, aucune preuve maquillée : chaque battement poussé à Gatus est VRAI (vraie entrée -> vraie sortie),
sinon ROUGE honnête avec la raison. stdlib seulement. Tourne SUR LA TOUR (job Nomad raw_exec canari-satellites-langfuse) :
l'API web de Langfuse n'est publiée que sur 127.0.0.1:3100 (boucle locale), et la vérité des scores est dans ClickHouse
du compose (lue par `docker exec`). En v4 « events_only » le GET /api/public/scores est coupé (vérifié live 24/12) :
la seule source de vérité des scores est donc ClickHouse, jamais une lecture d'API maquillée.

TROIS à QUATRE battements indépendants (un échec n'empêche pas les autres) :

1) juge-temoin-langfuse  (module 259, canari — preuve métier de bout en bout du JUGE sur une VRAIE trace Langfuse) :
   - envoie une trace témoin connue MAUVAISE (REEL_2 : du texte SUR les visages, rejeté par Ocyan 17/12 02:05 UTC)
     à Langfuse en OTLP/HTTP JSON (POST /api/public/otel/v1/traces), 200 exigé ;
   - fait juger ce témoin par le VRAI juge calibré (GLM flash par la passerelle, modèle de la fiche 259) ;
   - écrit le verdict comme un score sur CETTE trace (POST /api/public/scores, name juge-temoin, 0=À REFAIRE) ;
   - RELIT le score dans ClickHouse (vérité terrain, pas un simple 2xx) attaché à la trace.
   VERT seulement si : OTLP 200 ET verdict = À REFAIRE (le mauvais est bien attrapé) ET score relu dans ClickHouse = 0.

2) juge-accord-ocyan  (module 259, travail — objectif Sloth) :
   - lit etat/juge_fiabilite.json (écrit par juge_fiabilite.py, minuterie juge-fiabilite) ;
   - VERT seulement si accord_ocyan >= 0.9 ET n_verdicts >= 10 ET fichier de moins de 26 h.

3) langfuse-evaluateurs  (module 35, travail — objectif Sloth) :
   - compte dans ClickHouse les évaluateurs natifs DISTINCTS (source=EVAL) ayant noté une trace sur 24 h ;
   - VERT seulement si >= 6 (les « 6 en ligne » de la fiche). Aucun évaluateur natif configuré => ROUGE honnête.

4) langfuse-evaluateurs-temoin  (module 35, canari) :
   - VERT seulement si un évaluateur NATIF (source=EVAL) a donné un score d'ÉCHEC sur une trace témoin dans la dernière
     heure (lu dans ClickHouse). La trace témoin du point 1 porte le tag « canari-temoin » pour qu'un évaluateur natif,
     une fois configuré par Ocyan, la note ; tant qu'aucun ne la note => ROUGE honnête.

Variables d'environnement (posées par la variable Nomad du job, jamais dans Git) :
  LANGFUSE_WEB_URL (défaut http://127.0.0.1:3100), LANGFUSE_PUBLIC_KEY, LANGFUSE_SECRET_KEY,
  GATUS_URL (défaut http://127.0.0.1:18090), GATUS_TOKEN,
  OPENAI_BASE_URL, OPENAI_API_KEY (passerelle), JUGE_MODELE (défaut glm-5-3-flash-uncensored),
  CLICKHOUSE_CONTENEUR (défaut langfuse-clickhouse-1 ; APRÈS bascule Nomad : voir runbook),
  JUGE_FIAB_FICHIER (défaut /home/godadmin/empire-ia/etat/juge_fiabilite.json).

Codes de sortie : 0 si les quatre battements ont été POUSSÉS (vert ou rouge honnête) ; 2 si un battement n'a pas pu être
poussé (panne de Gatus). Un ROUGE honnête n'est jamais un code non nul.
"""
import base64
import datetime
import json
import os
import secrets
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

EVAL_MIN = int(os.environ.get("EVAL_MIN", "6"))
ACCORD_MIN = float(os.environ.get("ACCORD_MIN", "0.9"))
VERDICTS_MIN = int(os.environ.get("VERDICTS_MIN", "10"))
FRAICHEUR_H = float(os.environ.get("FRAICHEUR_H", "26"))

# Témoin connu MAUVAIS : parole d'Ocyan 17/12 02:05 UTC (etat/paroles_ocyan.json, rôle production_juge).
TEMOIN = ("Un Reel où une bande de texte est posée PAR-DESSUS les visages des acteurs, cachant leurs expressions "
          "faciales. (Témoin REEL_2 du 16/12, jugé NON par Ocyan : le texte doit toujours être centré et laisser voir "
          "l'expression faciale des acteurs.)")
RUBRIQUE = ("Tu es le juge de qualité des Reels. Règle dure d'Ocyan : AUCUN texte ne doit couvrir le visage des acteurs ; "
            "le texte doit laisser voir leurs expressions faciales. Rends UNIQUEMENT un objet JSON "
            '{"verdict":"PUBLIABLE"|"A_REFAIRE","raison":"..."} sans autre texte.')
TEMOIN_NAME = "canari-juge-langfuse-temoin"


def _env(cle, defaut=""):
    v = os.environ.get(cle, defaut)
    return v.strip() if isinstance(v, str) else v


def pousser(cle, vert, raison):
    """Pousse un battement à l'endpoint externe Gatus {cle}. Renvoie True si poussé, False si Gatus injoignable."""
    gatus = _env("GATUS_URL", "http://127.0.0.1:18090").rstrip("/")
    jeton = _env("GATUS_TOKEN")
    q = urllib.parse.urlencode({"success": "true" if vert else "false", "error": (raison or "")[:400]})
    rq = urllib.request.Request("%s/api/v1/endpoints/%s/external?%s" % (gatus, cle, q), method="POST",
                                headers={"Authorization": "Bearer " + jeton})
    try:
        urllib.request.urlopen(rq, timeout=10).read()
        print("POUSSE %-34s %s %s" % (cle, "VERT" if vert else "ROUGE", raison))
        return True
    except (urllib.error.URLError, OSError) as e:
        print("ECHEC-POUSSE %s (%s)" % (cle, e))
        return False


def lf_request(chemin, body=None, methode="POST", timeout=20):
    url = _env("LANGFUSE_WEB_URL", "http://127.0.0.1:3100").rstrip("/") + chemin
    pk, sk = _env("LANGFUSE_PUBLIC_KEY"), _env("LANGFUSE_SECRET_KEY")
    auth = base64.b64encode(("%s:%s" % (pk, sk)).encode()).decode()
    data = json.dumps(body).encode() if body is not None else None
    rq = urllib.request.Request(url, data=data, method=methode,
                                headers={"Content-Type": "application/json", "Authorization": "Basic " + auth})
    with urllib.request.urlopen(rq, timeout=timeout) as r:
        return r.status, r.read().decode("utf-8", "replace")


def clickhouse(sql):
    """Lecture seule ClickHouse (vérité terrain des scores), par le conteneur du compose Langfuse."""
    conteneur = _env("CLICKHOUSE_CONTENEUR", "langfuse-clickhouse-1")
    out = subprocess.run(["docker", "exec", conteneur, "clickhouse-client", "-q", sql],
                         capture_output=True, text=True, timeout=30)
    if out.returncode != 0:
        raise RuntimeError("clickhouse rc=%d %s" % (out.returncode, (out.stderr or "").strip()[:200]))
    return out.stdout.strip()


def nano(dt):
    return str(int(dt.timestamp() * 1_000_000_000))


# ---------------------------------------------------------------------------
def check_juge_temoin():
    """Module 259 canari : trace témoin -> vrai juge -> score -> relu dans ClickHouse. VERT iff tout vrai et À REFAIRE."""
    cle = "modules_juge-temoin-langfuse"
    try:
        trace_id = secrets.token_hex(16)
        span_id = secrets.token_hex(8)
        fin = datetime.datetime.now(datetime.timezone.utc)
        debut = fin - datetime.timedelta(seconds=1)
        otlp = {"resourceSpans": [{"resource": {"attributes": [
            {"key": "service.name", "value": {"stringValue": TEMOIN_NAME}}]},
            "scopeSpans": [{"scope": {"name": "preuve_satellites_langfuse"}, "spans": [{
                "traceId": trace_id, "spanId": span_id, "name": TEMOIN_NAME, "kind": 1,
                "startTimeUnixNano": nano(debut), "endTimeUnixNano": nano(fin),
                "attributes": [
                    {"key": "langfuse.trace.tags", "value": {"arrayValue": {"values": [
                        {"stringValue": "canari-temoin"}, {"stringValue": "a-juger"}]}}},
                    {"key": "gen_ai.operation.name", "value": {"stringValue": "generate_content"}},
                    {"key": "langfuse.observation.type", "value": {"stringValue": "generation"}},
                    {"key": "langfuse.observation.input", "value": {"stringValue": "Génère un Reel pour le compte."}},
                    {"key": "langfuse.observation.output", "value": {"stringValue": TEMOIN}}]}]}]}]}
        st, corps = lf_request("/api/public/otel/v1/traces", otlp)
        if st != 200 or '"error"' in corps:
            return pousser(cle, False, "OTLP trace témoin refusée (st=%s) %s" % (st, corps[:120]))

        verdict, raison_juge = juger(TEMOIN)
        if verdict is None:
            return pousser(cle, False, "juge injoignable/illisible : %s" % raison_juge)
        if verdict != "A_REFAIRE":
            return pousser(cle, False, "le juge a laissé passer le témoin MAUVAIS (verdict=%s : %s)" % (verdict, raison_juge))

        val = 0.0  # À REFAIRE = échec
        score = {"id": "juge-temoin-" + trace_id, "traceId": trace_id, "name": "juge-temoin", "value": val,
                 "dataType": "NUMERIC", "comment": raison_juge[:300], "environment": "default"}
        st2, corps2 = lf_request("/api/public/scores", score)
        if st2 not in (200, 201, 207):
            return pousser(cle, False, "POST score refusé (st=%s) %s" % (st2, corps2[:120]))

        # Vérité terrain : le score doit apparaître dans ClickHouse sur CETTE trace, valeur 0 (le worker range en async).
        relu = None
        for _ in range(12):
            time.sleep(5)
            try:
                relu = clickhouse("SELECT value FROM default.scores WHERE trace_id='%s' AND name='juge-temoin' "
                                  "ORDER BY timestamp DESC LIMIT 1 FORMAT TSV" % trace_id)
            except RuntimeError as e:
                return pousser(cle, False, "relecture ClickHouse impossible : %s" % e)
            if relu != "":
                break
        if relu == "" or relu is None:
            return pousser(cle, False, "score non rangé dans ClickHouse après 60 s (2xx accepté ne prouve rien)")
        if abs(float(relu)) > 1e-9:
            return pousser(cle, False, "score relu = %s (attendu 0 = À REFAIRE)" % relu)
        return pousser(cle, True, "témoin MAUVAIS attrapé : juge=A_REFAIRE, score 0 rangé dans ClickHouse (trace %s)" % trace_id[:8])
    except (urllib.error.URLError, OSError, ValueError, RuntimeError) as e:
        return pousser(cle, False, "panne pendant le témoin : %s" % e)


def juger(texte):
    """Vrai appel LLM-as-a-judge par la passerelle (GLM flash). -> (verdict|None, raison).

    Depuis la tour, la passerelle (agentgateway du VPS, 127.0.0.1:5798) est vue par le tunnel glm-vers-tour à
    127.0.0.1:25798 ; la variable Nomad standard openai_base_url (100.64.0.1:5798) N'EST PAS joignable de la tour.
    On préfère donc JUGE_BASE_URL (posé par le job au tunnel). L'appelant juge se nomme par l'en-tête X-Porte-Appelant
    (JUGE_APPELANT) : ghost n'admet que les appelants de sa liste appelants_autorises (sinon 403 porte_appelant)."""
    base = (_env("JUGE_BASE_URL") or _env("OPENAI_BASE_URL")).rstrip("/")
    jeton = _env("OPENAI_API_KEY")
    appelant = _env("JUGE_APPELANT", "juge")
    if not base:
        return None, "JUGE_BASE_URL/OPENAI_BASE_URL absent"
    body = {"model": _env("JUGE_MODELE", "glm-5-3-flash-uncensored"), "temperature": 0, "max_tokens": 300,
            "messages": [{"role": "system", "content": RUBRIQUE},
                         {"role": "user", "content": "Juge ce Reel :\n" + texte}]}
    entetes = {"Content-Type": "application/json", "X-Porte-Appelant": appelant}
    if jeton:
        entetes["Authorization"] = "Bearer " + jeton
    rq = urllib.request.Request(base + "/chat/completions", data=json.dumps(body).encode(), method="POST",
                                headers=entetes)
    try:
        with urllib.request.urlopen(rq, timeout=60) as r:
            d = json.loads(r.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        corps = ""
        try:
            corps = e.read().decode("utf-8", "replace")[:200]
        except OSError:
            pass
        return None, "passerelle HTTP %s %s (appelant « %s » admis dans ghost ?)" % (e.code, corps, appelant)
    except (urllib.error.URLError, OSError, ValueError) as e:
        return None, "passerelle injoignable (%s) ; depuis la tour = tunnel 127.0.0.1:25798" % e
    try:
        contenu = d["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError):
        return None, "réponse sans contenu"
    deb, fin = contenu.find("{"), contenu.rfind("}")
    if deb >= 0 and fin > deb:
        try:
            o = json.loads(contenu[deb:fin + 1])
            v = str(o.get("verdict", "")).upper().replace(" ", "_")
            if v in ("A_REFAIRE", "PUBLIABLE"):
                return v, str(o.get("raison", ""))[:300]
        except ValueError:
            pass
    haut = contenu.upper()
    if "A_REFAIRE" in haut or "REFAIRE" in haut:
        return "A_REFAIRE", contenu.strip()[:300]
    if "PUBLIABLE" in haut:
        return "PUBLIABLE", contenu.strip()[:300]
    return None, "verdict illisible : " + contenu.strip()[:160]


def check_accord_ocyan():
    """Module 259 travail : lit etat/juge_fiabilite.json. VERT iff accord>=0.9 et n>=10 et fichier frais (<26 h)."""
    cle = "modules_juge-accord-ocyan"
    p = _env("JUGE_FIAB_FICHIER", "/home/godadmin/empire-ia/etat/juge_fiabilite.json")
    if not os.path.exists(p):
        return pousser(cle, False, "%s absent : lancer juge_fiabilite.py (minuterie juge-fiabilite)" % p)
    try:
        d = json.load(open(p, encoding="utf-8"))
    except (OSError, ValueError) as e:
        return pousser(cle, False, "%s illisible (%s)" % (p, e))
    age_h = (time.time() - os.path.getmtime(p)) / 3600.0
    accord, n = d.get("accord_ocyan"), d.get("n_verdicts")
    if age_h > FRAICHEUR_H:
        return pousser(cle, False, "juge_fiabilite.json vieux de %.1f h (> %g h)" % (age_h, FRAICHEUR_H))
    if not isinstance(accord, (int, float)) or not isinstance(n, int):
        return pousser(cle, False, "champs accord_ocyan/n_verdicts absents ou illisibles")
    if n < VERDICTS_MIN:
        return pousser(cle, False, "seulement %d verdict(s) d'Ocyan comparés (il en faut %d)" % (n, VERDICTS_MIN))
    if accord < ACCORD_MIN:
        return pousser(cle, False, "accord_ocyan %.3f < %g sur %d verdicts" % (accord, ACCORD_MIN, n))
    return pousser(cle, True, "accord_ocyan %.3f >= %g sur %d verdicts (fichier %.1f h)" % (accord, ACCORD_MIN, n, age_h))


def check_evaluateurs():
    """Module 35 travail : évaluateurs natifs (source=EVAL) distincts ayant noté une trace sur 24 h. VERT iff >= 6."""
    cle = "modules_langfuse-evaluateurs"
    try:
        n = clickhouse("SELECT uniqExact(name) FROM default.scores WHERE source='EVAL' "
                       "AND timestamp > now() - INTERVAL 24 HOUR")
        n = int(n or "0")
    except (RuntimeError, ValueError) as e:
        return pousser(cle, False, "lecture ClickHouse impossible : %s" % e)
    if n < EVAL_MIN:
        return pousser(cle, False, "%d évaluateur(s) natif(s) (source=EVAL) sur 24 h, il en faut %d : configurer les "
                                   "évaluateurs LLM-as-a-judge dans Langfuse + trafic de traces" % (n, EVAL_MIN))
    return pousser(cle, True, "%d évaluateurs natifs ont noté une trace sur 24 h (>= %d)" % (n, EVAL_MIN))


def check_evaluateurs_temoin():
    """Module 35 canari : un évaluateur NATIF a-t-il donné un score d'ÉCHEC à une trace témoin dans la dernière heure ?"""
    cle = "modules_langfuse-evaluateurs-temoin"
    try:
        # Trace témoin = celle que ce canari envoie (service.name canari-juge-langfuse-temoin, tag canari-temoin).
        # Échec = score EVAL numérique à 0 (ou string_value fail/À REFAIRE) sur une trace témoin de la dernière heure.
        n = clickhouse(
            "SELECT count() FROM default.scores s WHERE s.source='EVAL' "
            "AND s.timestamp > now() - INTERVAL 1 HOUR "
            "AND ( (s.data_type='NUMERIC' AND s.value=0) OR lower(s.string_value) IN ('fail','a_refaire','à refaire') ) "
            "AND s.trace_id IN (SELECT id FROM default.traces WHERE timestamp > now() - INTERVAL 2 HOUR "
            "AND (has(tags,'canari-temoin') OR name='%s'))" % TEMOIN_NAME)
        n = int(n or "0")
    except (RuntimeError, ValueError) as e:
        return pousser(cle, False, "lecture ClickHouse impossible : %s" % e)
    if n < 1:
        return pousser(cle, False, "aucun évaluateur natif n'a donné de score d'échec à la trace témoin dans l'heure "
                                   "(configurer un évaluateur natif ciblant le tag canari-temoin)")
    return pousser(cle, True, "%d score(s) d'échec d'évaluateur natif sur la trace témoin dans l'heure" % n)


def main():
    pousses = [
        check_juge_temoin(),
        check_accord_ocyan(),
        check_evaluateurs(),
        check_evaluateurs_temoin(),
    ]
    return 0 if all(pousses) else 2


if __name__ == "__main__":
    sys.exit(main())
