"""Registre 584, BERTopic (MaartenGr/BERTopic, MIT, 0.17.4) EN SERVICE : regroupe par le sens les générations Langfuse des
7 derniers jours, sans aucun appel de LLM (Ocyan 17/12 13:20 « je veux plus d'appels, c'est du code maintenant »,
FOCUS point 2). Fiche : docs/SLO_MODULES.json numéro 584 ; carte : docs/fonctionnalites/bertopic.md.

Ces tests n'ont besoin ni du réseau ni de BERTopic : Langfuse, Ollama, Gatus et le modèle de BERTopic sont des faux
injectés. Ils vérifient : la lecture officielle de Langfuse (Observations API v2, curseur), les vecteurs locaux
nomic-embed-text (porte LiteLLM d'embeddings, OpenAI /v1/embeddings, préfixe « clustering: »), les réglages de BERTopic (aucune représentation par LLM,
PCA et HDBSCAN de scikit-learn, 85 % des cœurs), le fichier etat/groupes_bertopic.json, le battement Gatus
bertopic-groupes, le déploiement Prefect sans machine imposée et la pose par le rôle prefect_worker."""
import base64
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.parse

import yaml

from conftest import RACINE

FLUX = "roles/prefect_worker/files/bertopic_groupes.py"
JOB = "nomad/jobs/prefect-worker.nomad.hcl"


def _texte(chemin):
    with open(os.path.join(RACINE, chemin), encoding="utf-8") as f:
        return f.read()


class FauxModele:
    """Remplace BERTopic : deux groupes et un isolé, comme get_topic_info et get_topic."""

    def __init__(self):
        self.appels = []

    def fit_transform(self, docs, embeddings=None):
        self.appels.append((list(docs), embeddings))
        return [0 if "juge" in d else (1 if "refus" in d else -1) for d in docs], None

    def get_topic(self, sujet):
        return {0: [("juge", 0.5), ("note", 0.3)], 1: [("refus", 0.6), ("glm", 0.2)]}[sujet]


def _obs(nom, texte, modele="glm-5-3-flash-uncensored"):
    return {"name": nom, "providedModelName": modele, "startTime": "2026-12-19T10:00:00Z",
            "input": [{"role": "system", "content": "SOUL de Hermes, identique partout"},
                      {"role": "user", "content": texte}]}


def test_lecture_officielle_de_langfuse_par_curseur(charger):
    m = charger(FLUX)
    vus = []

    def lire(url, entetes, delai):
        vus.append((url, entetes))
        q = urllib.parse.parse_qs(urllib.parse.urlsplit(url).query)
        if "cursor" not in q:
            return 200, {"data": [{"id": "a"}], "meta": {"cursor": "c2"}}
        return 200, {"data": [{"id": "b"}], "meta": {}}

    env = {"LANGFUSE_PUBLIC_KEY": "pk", "LANGFUSE_SECRET_KEY": "sk"}
    obs, cause = m.generations("2026-12-12T00:00:00Z", "2026-12-19T00:00:00Z", env, lire=lire, base="http://lf")
    assert cause is None and [o["id"] for o in obs] == ["a", "b"]
    url, entetes = vus[0]
    assert url.startswith("http://lf/api/public/v2/observations?")
    q = urllib.parse.parse_qs(urllib.parse.urlsplit(url).query)
    assert q["type"] == ["GENERATION"] and q["fields"] == ["core,basic,io,model"]
    assert entetes["Authorization"] == "Basic " + base64.b64encode(b"pk:sk").decode()
    assert urllib.parse.parse_qs(urllib.parse.urlsplit(vus[1][0]).query)["cursor"] == ["c2"]
    # Sans clés : une cause claire, aucune lecture.
    obs, cause = m.generations("a", "b", {}, lire=lire, base="http://lf")
    assert obs == [] and "clés Langfuse absentes" in cause


def test_langfuse_injoignable_donne_une_cause_qui_nomme_la_machine(charger):
    m = charger(FLUX)

    def lire(url, entetes, delai):
        raise urllib.error.URLError("refused")

    env = {"LANGFUSE_PUBLIC_KEY": "pk", "LANGFUSE_SECRET_KEY": "sk"}
    obs, cause = m.generations("a", "b", env, lire=lire, base="http://127.0.0.1:3100", machine="portable")
    assert obs == [] and "Langfuse injoignable" in cause and "portable" in cause and "127.0.0.1:3100" in cause


def test_texte_de_l_appel_est_le_dernier_message_de_l_utilisateur(charger):
    m = charger(FLUX)
    assert m.texte_entree(_obs("n", "note ce TOS")) == "note ce TOS"
    parties = {"input": [{"role": "user", "content": [{"type": "text", "text": "a"}, {"type": "image"}]}]}
    assert m.texte_entree(parties) == "a"
    assert m.texte_entree({"input": "texte brut"}) == "texte brut"
    assert m.texte_entree({"input": None}) == ""
    assert m.texte_entree({"input": {"messages": [{"role": "user", "content": "dans messages"}]}}) == "dans messages"


def test_vecteurs_nomic_locaux_dedoublonnes_et_par_lots(charger):
    m = charger(FLUX)
    envois = []

    def poster(url, corps, delai):
        envois.append((url, corps))
        return {"data": [{"embedding": [float(len(t)), 1.0], "index": i} for i, t in enumerate(corps["input"])]}

    textes = ["a", "bb", "a", "ccc"]
    vec, cause = m.vecteurs(textes, "http://ollama:11434", poster=poster, lot=2)
    assert cause is None and len(vec) == 4 and vec[0] == vec[2]
    assert all(u == "http://ollama:11434/v1/embeddings" for u, _ in envois)
    envoyes = [t for _, c in envois for t in c["input"]]
    assert envoyes == ["clustering: a", "clustering: bb", "clustering: ccc"]  # 3 textes uniques, 2 lots
    assert all(c["model"] == "nomic-embed-text" for _, c in envois)

    def casse(url, corps, delai):
        raise urllib.error.URLError("refused")

    vec, cause = m.vecteurs(textes, "http://ollama:11434", poster=casse, dormir=lambda *_: None)
    assert vec is None and "nomic-embed-text injoignable" in cause


def test_vecteurs_reprennent_le_lot_apres_une_coupure_reseau(charger):
    """#755 (FOCUS point 2) : une coupure réseau d'Ollama en plein lot (ConnectionReset/URLError, cold-start du relais)
    ne doit plus perdre toute l'exécution. Le lot est rejoué jusqu'à EMBED_ESSAIS_LOT fois, avec un recul croissant.
    Sur main (sans reprise), la première coupure renvoie tout de suite (None, « injoignable ») : ce test y échoue."""
    m = charger(FLUX)
    appels = {"n": 0}
    reculs = []

    def poster(url, corps, delai):
        appels["n"] += 1
        if appels["n"] < 3:                        # deux coupures, puis le lot passe
            raise urllib.error.URLError("connexion réinitialisée")
        return {"data": [{"embedding": [float(len(t)), 2.0], "index": i} for i, t in enumerate(corps["input"])]}

    vec, cause = m.vecteurs(["a", "bb"], "http://ollama:11434", poster=poster, dormir=lambda s: reculs.append(s))
    assert cause is None and len(vec) == 2 and all(v[1] == 2.0 for v in vec)
    assert appels["n"] == 3                         # 2 lots coupés rejoués, le 3e réussi
    assert reculs == [m.EMBED_RECUL_LOT_S, m.EMBED_RECUL_LOT_S * 2]  # recul croissant, jamais de sommeil réel en test

    # La reprise est bornée : après EMBED_ESSAIS_LOT coupures d'affilée, une cause claire, aucune boucle infinie.
    toujours = {"n": 0}

    def casse(url, corps, delai):
        toujours["n"] += 1
        raise urllib.error.URLError("refused")

    vec, cause = m.vecteurs(["a"], "http://ollama:11434", poster=casse, dormir=lambda *_: None)
    assert vec is None and "injoignable" in cause and ("après %d essais" % m.EMBED_ESSAIS_LOT) in cause
    assert toujours["n"] == m.EMBED_ESSAIS_LOT


def test_reglages_bertopic_sans_aucun_llm_et_cpu_borne(charger):
    m = charger(FLUX)
    r = m.reglages(200, 8)
    assert r["representation_model"] is None
    assert r["min_topic_size"] == 2 and r["min_cluster_size"] == 2  # un appel qui revient deux fois
    assert r["n_components"] == 5 and r["random_state"] == 42
    assert r["n_jobs"] == 6 and m.coeurs(4) == 3 and m.coeurs(1) == 1 and m.coeurs(None) == 1
    assert m.reglages(4, 8)["n_components"] == 3  # PCA : jamais plus de composantes que de textes moins un
    source = _texte(FLUX)
    for llm in ("OpenAI", "LiteLLM", "TextGeneration", "LlamaCPP", "LangChain", "Cohere"):
        assert not re.search(r"bertopic\.representation import[^\n]*" + llm, source), llm


def test_bout_en_bout_fichier_et_battement(charger, tmp_path):
    m = charger(FLUX)
    obs = [_obs("juge", "juge note ce TOS %d" % i) for i in range(3)] + \
          [_obs("refus", "refus glm bascule %d" % i) for i in range(2)] + [_obs("autre", "rien")] + \
          [{"name": "vide", "input": None}]
    battements = []

    def lire(url, entetes, delai):
        return 200, {"data": obs, "meta": {}}

    def poster(url, corps, delai):
        return {"data": [{"embedding": [1.0, 0.0], "index": i} for i, _ in enumerate(corps["input"])]}

    def pousser(url, entetes):
        battements.append((url, entetes))

    faux = FauxModele()
    env = {"LANGFUSE_PUBLIC_KEY": "pk", "LANGFUSE_SECRET_KEY": "sk", "GATUS_TOKEN": "jeton",
           "EMPIRE_OLLAMA_URL": "http://ollama:11434"}
    res = m.executer(env, dossier=str(tmp_path), lire=lire, poster=poster, pousser=pousser,
                     fabrique=lambda n, c: faux, maintenant=1766140000)
    assert res["causes"] == [] and res["generations_lues"] == 7 and res["documents"] == 6
    assert res["appels_llm"] == 0 and res["isoles"] == 1
    g = {x["mots"][0]: x for x in res["groupes"]}
    assert g["juge"]["n"] == 3 and g["refus"]["n"] == 2 and g["juge"]["noms"] == {"juge": 3}
    assert len(g["juge"]["exemples"]) == 3
    ecrit = json.load(open(tmp_path / "groupes_bertopic.json", encoding="utf-8"))
    assert ecrit["generations_lues"] == 7 and (tmp_path / "groupes_bertopic.txt").read_text(encoding="utf-8")
    url, entetes = battements[-1]
    assert "/api/v1/endpoints/squelette_bertopic-groupes/external?" in url and "success=true" in url
    assert entetes["Authorization"] == "Bearer jeton"

    # Langfuse injoignable : fichier écrit avec la cause, battement rouge tout de suite, aucun regroupement.
    def casse(url, entetes, delai):
        raise urllib.error.URLError("refused")

    faux2 = FauxModele()
    res = m.executer(env, dossier=str(tmp_path), lire=casse, poster=poster, pousser=pousser,
                     fabrique=lambda n, c: faux2, maintenant=1766140000)
    assert res["causes"] and "Langfuse injoignable" in res["causes"][0] and faux2.appels == []
    assert "success=false" in battements[-1][0]
    assert json.load(open(tmp_path / "groupes_bertopic.json", encoding="utf-8"))["causes"]


def test_deploiement_sans_machine_depuis_git(charger):
    m = charger(FLUX)
    a = m.analyser(["--deployer-nomad", "--pool", "eau"])
    p = m.plan_nomad(a)
    assert p["nom"] == "bertopic-groupes-nomad" and p["file"] == "tour" and p["pool"] == "eau"
    assert p["intervalle"] == 3600 and p["concurrence"] == 1 and p["etiquettes"] == ["reprise"]
    assert p["depot"] == "https://github.com/ocyanbrown-dot/empire-ia-gitops.git" and p["branche"] == "valide"
    assert p["entree"] == FLUX + ":bertopic_groupes"
    r = subprocess.run([sys.executable, os.path.join(RACINE, FLUX), "--tester"], capture_output=True, text=True)
    assert r.returncode == 0 and "BERTOPIC_OK" in r.stdout, r.stdout + r.stderr


def test_pose_par_le_role_prefect_worker():
    taches = yaml.safe_load(_texte("roles/prefect_worker/tasks/main.yml"))
    assert any(t.get("ansible.builtin.import_tasks") == "bertopic.yml" for t in taches)
    b = _texte("roles/prefect_worker/tasks/bertopic.yml")
    assert "bertopic_groupes.py" in b and "--deployer-nomad" in b and "BERTOPIC_NOMAD" in b and "BERTOPIC_OK" in b
    assert "nomad/jobs/prefect-worker/linux/prefect" in _texte("roles/prefect_worker/defaults/main.yml")
    d = yaml.safe_load(_texte("roles/prefect_worker/defaults/main.yml"))
    assert d["prefect_bertopic_version"] == "0.17.4"
    assert {"sentence-transformers", "hdbscan", "umap-learn", "llvmlite"} <= set(d["prefect_bertopic_exclus"])
    main = _texte("roles/prefect_worker/tasks/main.yml")
    assert "--with bertopic=={{ prefect_bertopic_version }}" in main and "--excludes" in main
    gatus = _texte("roles/prefect_worker/templates/61-bertopic.yaml.j2")
    assert re.search(r"name: bertopic-groupes, group: squelette, token: \"\$\{GATUS_TOKEN\}\", heartbeat: "
                     r"\{interval: 70m\}", gatus)
    linux = re.split(r'(?m)^  group "([^"]+)" \{', _texte(JOB))
    linux = dict(zip(linux[1::2], linux[2::2]))["linux"]
    assert 'nomadVarExists "nomad/jobs/prefect-worker/linux/prefect"' in linux
    assert "LANGFUSE_SECRET_KEY={{ .LANGFUSE_SECRET_KEY.Value }}" in linux
    v = _texte("ci/verifs.sh")  # [R-28] : « essai CHEMIN » joue « CHEMIN --tester » quand ce script change
    assert "essai roles/prefect_worker/files/bertopic_groupes.py" in v or "bertopic_groupes.py --tester" in v
    assert FLUX in _texte("ci/regles/pieces_depot.txt").splitlines()


# --- Coordination 19/12 08:53Z (décision prise pour Ocyan) : Langfuse, Ollama et Gatus ouverts au maillage privé
# Headscale seulement, jamais en public, pour que n'importe quel worker Linux de la file nomad exécute le flux.
# Mécanisme officiel déjà en service pour Gatus, Prefect et Backstage : tailscale serve --tcp (rôle maillage_serve),
# qui relaie le port de l'adresse 100.64 de la machine vers 127.0.0.1 sans changer l'écoute du service.

def _maillage():
    return {h: yaml.safe_load(_texte("host_vars/%s.yml" % h))["maillage_ip"] for h in ("vps", "tour")}


def _relais():
    return yaml.safe_load(_texte("roles/maillage_serve/defaults/main.yml"))["maillage_serve_ports"]


def test_flux_lit_les_trois_services_par_le_maillage(charger):
    m = charger(FLUX)
    ip = _maillage()
    assert m.LANGFUSE == "http://%s:3100" % ip["tour"]
    assert m.OLLAMA == "http://%s:4001" % ip["vps"]   # porte LiteLLM d'embeddings (embed-router), sur le maillage du VPS
    assert m.GATUS == "http://%s:8090" % ip["vps"]
    # Plus de lecture dans le Docker de la machine (chemin de la tour seulement) : l'adresse est la même partout.
    assert m.adresse_ollama({}) == (m.OLLAMA, None)
    assert m.adresse_ollama({"EMPIRE_OLLAMA_URL": "http://autre:11434/"}) == ("http://autre:11434", None)
    assert '"docker"' not in _texte(FLUX)


def test_services_injoignables_donnent_une_cause_qui_nomme_le_relais(charger, tmp_path):
    m = charger(FLUX)

    def lire(url, entetes, delai):
        raise urllib.error.URLError("refused")

    env = {"LANGFUSE_PUBLIC_KEY": "pk", "LANGFUSE_SECRET_KEY": "sk"}
    _, cause = m.generations("a", "b", env, lire=lire, machine="portable")
    assert "100.64.0.2:3100" in cause and "portable" in cause and "maillage_serve" in cause
    assert "que sur la tour" not in cause

    def casse(url, entetes):
        raise urllib.error.URLError("refused")

    b = m.battre({"GATUS_TOKEN": "j"}, True, "", pousser=casse)
    assert "100.64.0.1:8090" in b and "maillage_serve" in b and "tour seulement" not in b
    vec, cause = m.vecteurs(["a"], m.OLLAMA, poster=lambda u, c, t: (_ for _ in ()).throw(OSError("refused")),
                            dormir=lambda *_: None)
    assert vec is None and "100.64.0.1:4001" in cause and "LiteLLM" in cause


def test_relais_du_maillage_pour_les_trois_services():
    r = _relais()
    assert {"nom": "gatus", "port": 8090} in r["vps"]
    tour = {x["nom"]: x["port"] for x in r["tour"]}
    # Le web Langfuse est publié sur 127.0.0.1:3100 (mesuré le 17/12 20:47Z), pas 3000 : même port que le tunnel
    # langfuse-vers-vps du rôle passage_litellm, sinon le relais vise un port où rien n'écoute.
    assert tour["langfuse"] == 3100
    assert tour["langfuse"] == yaml.safe_load(_texte("roles/passage_litellm/defaults/main.yml"))[
        "passage_litellm_langfuse_port_tour"]
    assert tour["ollama-vecteurs"] == 11434
    for h in r:
        ports = [x["port"] for x in r[h]]
        assert len(ports) == len(set(ports)), h  # un port ne porte qu'un relais (maillage_serve.md ligne 5)
    # Le relais vise 127.0.0.1 de la machine, jamais toutes les adresses ; l'écoute reste sur l'adresse 100.64.
    t = _texte("roles/maillage_serve/tasks/main.yml")
    assert "tailscale serve --bg --tcp={{ item.port }} tcp://127.0.0.1:{{ item.port }}" in t
    assert "0.0.0.0" not in t and "0.0.0.0" not in _texte("roles/maillage_serve/defaults/main.yml")


def test_deploiement_donne_les_adresses_du_maillage(charger):
    m = charger(FLUX)
    a = m.analyser(["--deployer-nomad", "--pool", "eau", "--langfuse", "http://l:1", "--gatus", "http://g:2",
                    "--ollama", "http://o:3"])
    assert m.plan_nomad(a)["variables"] == {"env": {"EMPIRE_LANGFUSE_URL": "http://l:1", "EMPIRE_GATUS_URL": "http://g:2",
                                                    "EMPIRE_OLLAMA_URL": "http://o:3"}}
    env = m.plan_nomad(m.analyser(["--deployer-nomad", "--pool", "eau"]))["variables"]["env"]
    assert env == {"EMPIRE_LANGFUSE_URL": m.LANGFUSE, "EMPIRE_GATUS_URL": m.GATUS, "EMPIRE_OLLAMA_URL": m.OLLAMA}
    assert "job_variables=p[\"variables\"]" in _texte(FLUX)
    # Le rôle passe les adresses tirées de maillage_ip (host_vars), jamais une adresse de toutes les interfaces.
    d = _texte("roles/prefect_worker/defaults/main.yml")
    for cle, attendu in (("prefect_bertopic_langfuse_url", "hostvars['tour'].maillage_ip"),
                         ("prefect_bertopic_ollama_url", "hostvars['vps'].maillage_ip"),
                         ("prefect_bertopic_gatus_url", "hostvars['vps'].maillage_ip")):
        ligne = [l for l in d.splitlines() if l.startswith(cle + ":")]
        assert ligne and attendu in ligne[0], cle
    b = _texte("roles/prefect_worker/tasks/bertopic.yml")
    for opt, var in (("--langfuse", "prefect_bertopic_langfuse_url"), ("--gatus", "prefect_bertopic_gatus_url"),
                     ("--ollama", "prefect_bertopic_ollama_url")):
        assert '%s, "{{ %s }}"' % (opt, var) in b, opt
    for f in (FLUX, "roles/prefect_worker/defaults/main.yml", "roles/prefect_worker/tasks/bertopic.yml"):
        assert "0.0.0.0" not in _texte(f), f


def test_liste_des_exclusions_uv_une_ligne_par_paquet(tmp_path):
    """Molecule 19/12 09:01Z : uv refusait « Unnamed requirements are not allowed as exclusions » parce que la liste
    était écrite sur une seule ligne avec des « \\n » littéraux. La tâche réelle est jouée par ansible-playbook."""
    import shutil
    import subprocess
    import pytest
    import yaml
    if not shutil.which("ansible-playbook"):
        pytest.skip("ansible-playbook absent")
    taches = yaml.safe_load(open(os.path.join(RACINE, "roles/prefect_worker/tasks/main.yml"), encoding="utf-8"))
    t = [x for x in taches if "Paquets écartés" in x.get("name", "")][0]
    copie = dict(t["ansible.builtin.copy"], dest=str(tmp_path / "exclus.txt"))
    pb = [{"hosts": "localhost", "gather_facts": False,
           "vars": {"prefect_bertopic_exclus": ["sentence-transformers", "hdbscan", "umap-learn", "llvmlite"]},
           "tasks": [{"ansible.builtin.copy": copie}]}]
    f = tmp_path / "pb.yml"
    f.write_text(yaml.safe_dump(pb, allow_unicode=True), encoding="utf-8")
    r = subprocess.run(["ansible-playbook", "-i", "localhost,", "-c", "local", str(f)], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout[-500:]
    assert (tmp_path / "exclus.txt").read_text().split() == ["sentence-transformers", "hdbscan", "umap-learn", "llvmlite"]
    assert "\\" not in (tmp_path / "exclus.txt").read_text()


def test_deux_textes_au_meme_debut_ne_sont_envoyes_qu_une_fois(charger, tmp_path):
    """#755 : seuls les 2 000 premiers caractères partent à Ollama, donc deux textes au même début ont le même vecteur.
    Rouge sur main : vecteurs() les envoyait tous les deux (eau-ecart rouge le 24/12 pendant ces calculs)."""
    m = charger(FLUX)
    envoyes = []

    def poster(url, corps, delai):
        envoyes.extend(corps["input"])
        return {"data": [{"embedding": [float(len(envoyes)), float(i)], "index": i} for i, _ in enumerate(corps["input"])]}

    debut = "x" * m.CARACTERES_MAX
    cache = tmp_path / "vecteurs.jsonl"
    textes = [debut + "fin A", "autre", debut + "fin B"]
    vec, cause = m.vecteurs(textes, "http://ollama:11434", poster=poster, cache=str(cache))
    assert cause is None and len(vec) == 3 and vec[0] == vec[2] != vec[1]
    assert envoyes == [m.PREFIXE + debut, m.PREFIXE + "autre"]
    cles = [json.loads(ligne)["k"] for ligne in cache.read_text(encoding="utf-8").splitlines()]
    assert len(cles) == len(set(cles)) == 2
    envoyes.clear()
    assert m.vecteurs(textes, "http://ollama:11434", poster=poster, cache=str(cache)) == (vec, None)
    assert envoyes == []
