#!/usr/bin/env python3
"""Lot 9b : fin de LiteLLM (Ocyan 16/12 16:25 UTC « supprime LiteLLM s'il dérange », 19:21 UTC « OUI À TOUT » :
models.dev puis LiteLLM retiré en entier). Le routeur de modèles lit ses prix dans models.dev (table relue chaque jour).
Ordre sûr : 1) routeur basculé et testé, 2) aucune référence restante, 3) archive vérifiée, 4) seulement alors suppression.
Le moindre échec : retour à l'état d'avant, rien n'est supprimé, la raison est écrite.
Usage : python3 fin_litellm_9b.py <dossier du dépôt GitOps>   (sortie = rapport texte)"""
import datetime, glob, json, os, shutil, subprocess, sys, tarfile

G = sys.argv[1]
H = os.path.expanduser("~")
E = H + "/empire-ia"
R = E + "/scripts/routeur_modeles.py"
SAUVE = R + ".avant-modelsdev-9b"
rapport = []
def dit(*a): rapport.append(" ".join(str(x) for x in a))
def fin(code):
    print("\n".join(rapport)); sys.exit(code)

# 1) Bascule du routeur (chaque remplacement doit trouver son texte exactement une fois).
REMPLACEMENTS = [
    ('LITELLM_CLES = {"haiku": "claude-haiku-4-5", "sonnet": "claude-sonnet-4-5", "opus": "claude-opus-4-5"}   # id routeur -> cle litellm.model_cost',
     'MODELSDEV_CLES = {"haiku": "anthropic/@haiku", "sonnet": "anthropic/@sonnet", "opus": "anthropic/@opus"}   # id routeur -> le plus récent de la famille chez models.dev, comme les alias de Claude Code (lot 9b4)'),
    ('''    """{id: (entree, sortie) $/Mtok} lus dans litellm.model_cost (venv litellm) ; {} si litellm absent (repli : prix en dur de MODELES)."""
    if not os.path.exists(V + "/_venvs/litellm/bin/python"):
        return {}
    d = _cache_venv("prix_litellm.json", [V + "/_venvs/litellm/bin/python", V + "/prix_litellm.py"] + [f"{k}={v}" for k, v in LITELLM_CLES.items()])''',
     '''    """{id: (entree, sortie) $/Mtok} lus dans models.dev (etat/models_dev.json, relu chaque jour) ; {} si table absente (repli : prix en dur de MODELES)."""
    if not os.path.exists(V + "/prix_modelsdev.py"):
        return {}
    d = _cache_venv("prix_modelsdev.json", ["python3", V + "/prix_modelsdev.py"] + [f"{k}={v}" for k, v in MODELSDEV_CLES.items()])'''),
    ('tuple(pl.get(mid, p))   # litellm.model_cost, repli = table en dur', 'tuple(pl.get(mid, p))   # models.dev, repli = table en dur'),
    ('("litellm.model_cost" if mid in pl else "table interne")', '("models.dev" if mid in pl else "table interne")'),
]
src = open(R, encoding="utf-8").read()
if "MODELSDEV_CLES" in src:
    dit("routeur : déjà basculé sur models.dev")
else:
    neuf = src
    for avant, apres in REMPLACEMENTS:
        n = neuf.count(avant)
        if n != 1:
            dit(f"ARRÊT : texte attendu trouvé {n} fois dans le routeur ({avant[:60]}...). Rien changé, rien supprimé.")
            fin(1)
        neuf = neuf.replace(avant, apres)
    shutil.copy2(R, SAUVE)
    shutil.copy2(G + "/amorcage/fichiers/prix_modelsdev.py", E + "/vole/prix_modelsdev.py")
    open(R, "w", encoding="utf-8").write(neuf)
    dit("routeur : basculé sur models.dev (copie d'avant :", SAUVE, ")")

# 2) Test réel : le routeur obtient ses 3 prix depuis models.dev.
test = subprocess.run(["python3", "-c",
    "import importlib.util as u,json; s=u.spec_from_file_location('r','" + R + "'); m=u.module_from_spec(s); s.loader.exec_module(m); print(json.dumps(m.prix_litellm()))"],
    capture_output=True, text=True, timeout=120)
try:
    prix = json.loads(test.stdout.strip().splitlines()[-1])
except Exception:
    prix = {}
dit("test prix routeur :", prix if prix else (test.stderr.strip()[-300:] or "vide"))
if len(prix) != 3:
    if os.path.exists(SAUVE):
        shutil.copy2(SAUVE, R)
        try: os.remove(E + "/etat/prix_modelsdev.json")
        except OSError: pass
    dit("ARRÊT : le routeur n'a pas ses 3 prix via models.dev ; routeur remis comme avant, LiteLLM gardé.")
    fin(1)

# 3) Plus aucune référence active à LiteLLM (commentaires, copies et archives exclus).
MOTIFS = ("_venvs/litellm", "litellm-glm", "import litellm", "prix_litellm.py", "litellm.model_cost")
EXCLUS = (".git/", "/archives", "sauvegarde", ".avant-", "/_venvs/", "/litellm-glm/", "/node_modules/", "JOURNAL.md", "CHANGEMENTS", ".jsonl", ".log", "/etat/")
restes = []
for racine in (E, H + "/.hermes", H + "/.config/systemd/user"):
    for dossier, sous, fichiers in os.walk(racine):
        if any(x in dossier + "/" for x in EXCLUS):
            sous[:] = []; continue
        for f in fichiers:
            chemin = os.path.join(dossier, f)
            if any(x in chemin for x in EXCLUS) or chemin == E + "/vole/prix_litellm.py":
                continue
            try:
                if os.path.getsize(chemin) > 2_000_000: continue
                lignes = open(chemin, encoding="utf-8", errors="ignore").read().splitlines()
            except OSError:
                continue
            for i, l in enumerate(lignes, 1):
                code = l.split("#", 1)[0] if chemin.endswith((".py", ".sh", ".yaml", ".yml", ".service", ".timer", ".conf", ".env")) else l
                if any(m in code for m in MOTIFS):
                    restes.append(f"{chemin}:{i}: {l.strip()[:120]}")
if restes:
    dit("LiteLLM GARDÉ : il reste des références actives (à basculer avant suppression) :")
    for r in restes[:40]: dit("  ", r)
    fin(2)

# 4) Archive vérifiée, puis suppression (chemins écrits en entier).
cibles = [p for p in ("/home/godadmin/empire-ia/litellm-glm", "/home/godadmin/empire-ia/vole/_venvs/litellm", "/home/godadmin/empire-ia/vole/prix_litellm.py") if os.path.exists(p)]
for u in glob.glob(H + "/.config/systemd/user/litellm*.service"):
    subprocess.run(["systemctl", "--user", "disable", "--now", os.path.basename(u)], capture_output=True)
    dit("unité arrêtée et désactivée :", os.path.basename(u))
if not cibles:
    dit("rien à supprimer : LiteLLM déjà absent")
    fin(0)
os.makedirs(H + "/sauvegardes", exist_ok=True)
arc = H + "/sauvegardes/litellm-fin-9b-" + datetime.datetime.now().strftime("%Y%m%d-%H%M") + ".tar.gz"
with tarfile.open(arc, "w:gz") as t:
    for c in cibles: t.add(c)
with tarfile.open(arc) as t:
    noms = t.getnames()
if not noms:
    dit("ARRÊT : archive vide, rien supprimé :", arc); fin(1)
dit("archive vérifiée :", arc, f"({len(noms)} entrées, {os.path.getsize(arc)//1024} Ko)")
subprocess.run(["rm", "-rf", "--", "/home/godadmin/empire-ia/litellm-glm"], check=False)
subprocess.run(["rm", "-rf", "--", "/home/godadmin/empire-ia/vole/_venvs/litellm"], check=False)
subprocess.run(["rm", "-f", "--", "/home/godadmin/empire-ia/vole/prix_litellm.py"], check=False)
for c in cibles:
    dit(("ENCORE LÀ : " if os.path.exists(c) else "supprimé : ") + c)
subprocess.run(["systemctl", "--user", "daemon-reload"], capture_output=True)
subprocess.run("cd ~/empire-ia && git add -A scripts/routeur_modeles.py vole/prix_modelsdev.py vole/prix_litellm.py litellm-glm 2>/dev/null; "
               "git -c user.name='lot 9b' -c user.email=noreply@anthropic.com commit -q -m 'Fin de LiteLLM : prix du routeur lus dans models.dev (accord Ocyan 16/12 16:25 et 19:21 UTC), archive dans ~/sauvegardes' || true",
               shell=True)
dit("commit ~/empire-ia fait (raison : fin de LiteLLM, accord Ocyan)")
fin(0)
