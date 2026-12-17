"""R1 de la porte (sentinelle) aligné sur l'ADR 0009 / 0011 / 0012 : une URL de Hermes vers agentgateway compte comme
« passe par la porte » SEULEMENT si agentgateway lui-même ne sort que vers la porte.

Géré par empire-ia-gitops (rôle issues_unites). Chargé par test_r1_contournement.sh, section d) configuration.
Échec fermé : config d'agentgateway illisible, hôte distant, hôte pris dans une variable, ou aucune sortie vers la porte
= URL refusée (la ligne FUITE de R1 reste). Aucune valeur de clé n'est lue ni écrite ici.
"""
import ipaddress
import os
import re
import sys

H = os.environ.get("PORTE_R1_HOME") or "/home/godadmin"
CONFIG = os.environ.get("PORTE_R1_PASSERELLE_CONFIG") or os.path.join(H, ".config/agentgateway/config_prod.yaml")
PORTS_PASSERELLE = {p.strip() for p in (os.environ.get("PORTE_R1_PASSERELLE_PORTS") or "5798").split(",") if p.strip()}
PORT_PORTE = int(os.environ.get("PORTE_R1_PORTE_PORT") or 5799)

URL = re.compile(r"^https?://(\[[^\]]+\]|[^/:]+)(?::(\d+))?(/|$)", re.I)
# valeur qui EST une cible : « hôte », « hôte:port » ou une URL (nom de domaine avec TLD, IPv4, localhost ou [::1]).
# Les chemins de fichiers (cert.pem, config_prod.yaml) et les textes libres ne sont pas des cibles.
HOTE = re.compile(r"(?i)(?:https?://)?(\[[0-9a-f:]+\]|localhost|\d{1,3}(?:\.\d{1,3}){3}|(?:[a-z0-9-]+\.)+[a-z]{2,})"
                  r"(?::(\d{1,5}))?(?:/\S*)?")
CLE_CIBLE = re.compile(r"(?i)host|url|address|addr|backend|target|endpoint")

_verdict = None  # (bool, raison) calculé une fois par passage


def local(h):
    h = h.strip("[]").lower()
    if h == "localhost":
        return True
    try:
        a = ipaddress.ip_address(h)
    except ValueError:
        return False
    return a.is_loopback or a.is_unspecified  # 0.0.0.0 = adresse d'écoute, pas une sortie


def lire_config(chemin):
    import yaml  # même module que la section d) de R1
    with open(chemin, encoding="utf-8") as f:
        return yaml.safe_load(f)


def juger(c):
    """(True, raison) si toutes les sorties d'agentgateway sont locales et qu'au moins une va à la porte."""
    distants, variables, implicites, porte = set(), set(), set(), False

    def a_un_hote(n):
        if isinstance(n, dict):
            return any(re.search(r"(?i)host", str(k)) or a_un_hote(v) for k, v in n.items())
        return False

    def marche(n, chemin, cible):
        nonlocal porte
        if isinstance(n, dict):
            # backend IA d'agentgateway (« provider: {openAI: …} ») sans hôte écrit = sortie implicite chez le fournisseur
            if isinstance(n.get("provider"), dict) and not a_un_hote(n):
                implicites.add(chemin or "racine")
            for k, v in n.items():
                sous = f"{chemin}.{k}" if chemin else str(k)
                c = bool(CLE_CIBLE.search(str(k)))
                if isinstance(v, str) and "$" in v and c:
                    variables.add(sous)
                if isinstance(v, int) and not isinstance(v, bool) and v == PORT_PORTE and (c or cible):
                    porte = True
                marche(v, sous, c or (cible and isinstance(v, (list, dict))))
        elif isinstance(n, list):
            for j, v in enumerate(n):
                marche(v, f"{chemin}[{j}]", cible)
        elif isinstance(n, str) and (cible or re.match(r"(?i)https?://", n.strip())):
            m = HOTE.fullmatch(n.strip())
            if m:
                h, p = m.group(1), m.group(2)
                if not local(h):
                    distants.add(h)
                elif p and int(p) == PORT_PORTE:
                    porte = True

    marche(c, "", False)
    if distants:
        return False, "agentgateway sort vers " + ", ".join(sorted(distants)) + " sans passer par la porte"
    if implicites:
        return False, "backend IA sans hôte écrit (" + ", ".join(sorted(implicites)) + ") : sortie directe chez le fournisseur"
    if variables:
        return False, "hôte d'agentgateway pris dans une variable (" + ", ".join(sorted(variables)) + ") : invérifiable"
    if not porte:
        return False, f"aucune sortie d'agentgateway vers la porte (port {PORT_PORTE})"
    return True, f"toutes les sorties d'agentgateway vont à la porte {PORT_PORTE} (ADR 0009, 0012)"


def verdict():
    global _verdict
    if _verdict is None:
        try:
            _verdict = juger(lire_config(CONFIG))
        except Exception as e:  # échec fermé : rien n'est admis sans preuve
            _verdict = (False, f"{CONFIG} illisible ({e.__class__.__name__})")
        tete = "OK    " if _verdict[0] else "AVERT "
        print(f"{tete} passerelle agentgateway : {_verdict[1]}")
        sys.stdout.flush()
    return _verdict


def admise(url):
    """URL de fournisseur de Hermes vers agentgateway (loopback, port de la passerelle), et agentgateway jugé sûr."""
    m = URL.match(url or "")
    if not m or not local(m.group(1)) or (m.group(2) or "") not in PORTS_PASSERELLE:
        return False
    return verdict()[0]


INTEGRES = {p.strip() for p in (os.environ.get("PORTE_R1_INTEGRES") or "claude-subscription-directsdk-experimental").split(",")
            if p.strip()}


def integre(prov, proxy):
    """Fournisseur intégré de Hermes (abonnement Claude) admis SEULEMENT si ~/.hermes/.env l'envoie à la porte :
    ANTHROPIC_BASE_URL = <porte>/claude (CONTRAT § 11, porte.env_claude). Sinon la ligne FUITE de R1 reste."""
    if prov not in INTEGRES:
        return False
    base = None
    try:
        with open(os.path.join(H, ".hermes/.env"), encoding="utf-8", errors="replace") as f:
            for l in f:
                l = l.strip()
                if l.startswith("export "):
                    l = l[7:].strip()
                if l.startswith("ANTHROPIC_BASE_URL="):
                    base = l.split("=", 1)[1].strip().strip("\"'")
    except OSError:
        base = None
    ok = bool(base) and base.rstrip("/") == proxy.rstrip("/") + "/claude"
    print(("OK     " if ok else "AVERT  ") + "config.yaml model.provider = %s : ANTHROPIC_BASE_URL de ~/.hermes/.env %s"
          % (prov, "va à la porte (" + base + ")" if ok else "ne va pas à la porte (" + (base or "absent") + ")"))
    sys.stdout.flush()
    return ok
