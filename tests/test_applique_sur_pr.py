"""Ocyan 19/12 17:39Z : « Ansible pull doit écrire appliquer » (méthode d'Anthropic : les chantiers ne relisent plus
l'état, c'est l'application qui les réveille). Chaque passage vert écrit sur chaque PR fusionnée qu'il vient
d'appliquer un commentaire « Appliqué à HH:MM UTC », par l'API REST de GitHub (ansible.builtin.uri). Rouge sur main."""
import yaml

from conftest import RACINE


def _plays():
    return yaml.safe_load(open(RACINE + "/site.yml", encoding="utf-8"))


def _toutes(taches):
    for t in taches or []:
        yield t
        for cle in ("block", "rescue", "always"):
            yield from _toutes(t.get(cle))


def test_passage_vert_commente_appliqué_sur_les_pr():
    plays = _plays()
    noms = [p.get("name") for p in plays]
    jeu = [p for p in plays if (p.get("name") or "").startswith("Passage vert, « Appliqué » écrit sur les PR")]
    assert len(jeu) == 1
    bilan = [i for i, n in enumerate(noms) if n and n.startswith("VPS, bilan du lot 9b")][0]
    assert noms.index(jeu[0]["name"]) > bilan, "seulement après le bilan : un passage rouge n'écrit rien"
    taches = list(_toutes(jeu[0]["tasks"]))
    texte = str(jeu[0])
    assert "not ansible_check_mode" in texte, "jamais pendant l'essai à blanc"
    assert "--merges" in texte and "--first-parent" in texte, "PR lues dans les fusions de main appliquées"
    assert "prs_appliquees.txt" in texte, "chaque PR commentée une seule fois"
    post = [t for t in taches if "/comments" in str((t.get("ansible.builtin.uri") or {}).get("url"))]
    assert len(post) == 1
    u = post[0]["ansible.builtin.uri"]
    assert u["method"] == "POST" and u["status_code"] == 201 and "Appliqué à" in str(u["body"])
    assert post[0]["no_log"] is True, "le jeton ne va jamais dans un journal"
    assert "github_token" in texte
    for t in taches:
        assert t.get("run_once") is True or "run_once" in str(jeu[0]), t.get("name")
