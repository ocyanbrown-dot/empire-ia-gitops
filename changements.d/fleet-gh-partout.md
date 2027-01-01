# gh (GitHub CLI) déployé sur chaque nœud — outillage any-to-any (FOCUS point 2)

## 01/01 17:58Z : fleet gh-partout, gh (cli/cli) sur chaque nœud dans ~/.local/bin (FOCUS point 2)

Refs #1065.

Ouvrir une issue ou une PR depuis une session dépendait du seul VPS (où `gh` est connecté) ou d'un jeton collé à la
main : un band-aid manuel, un maillon unique. Ce lot ajoute le binaire officiel **GitHub CLI** (`cli/cli`, « gh ») à la
liste `outils_binaires` de `roles/outils_utilisateur`, comme trufflehog et scorecard : n'importe quel nœud fait désormais
les opérations GitHub sans passer par le VPS (any-to-any). C'est de l'outillage, pas un module SLO : **aucune fiche** dans
`docs/SLO_MODULES.json`.

- `roles/outils_utilisateur/defaults/main.yml` : `gh_version` (2.108.0, annotée `# renovate: datasource=github-releases
  depName=cli/cli extractVersion=^v(?<version>.+)$`), `gh_sha256_version` et `gh_sha256` (somme de
  `gh_2.108.0_linux_amd64.tar.gz` lue dans le `gh_2.108.0_checksums.txt` officiel, `09e70fd9…`), et l'entrée `gh` de
  `outils_binaires` (format tgz, `~/.local/bin/gh`).
- **Piège niché** : contrairement à trufflehog/scorecard (binaire à la racine du tar), `gh` est dans
  `gh_<ver>_linux_amd64/bin/gh`. La tâche « Binaire extrait (archive tar.gz) » de `roles/outils_utilisateur/tasks/main.yml`
  est étendue de façon **rétrocompatible** : deux champs optionnels par item — `membre` (chemin du binaire dans l'archive,
  défaut `item.nom`) pour `include`, et `strip` (nombre `--strip-components` via `extra_opts`, omis si absent). Pour gh :
  `membre: gh_{{ gh_version }}_linux_amd64/bin/gh`, `strip: 2` → le binaire atterrit en `outils_cache/gh` puis est installé
  comme les autres. trufflehog et scorecard (ni `membre` ni `strip`) gardent exactement leur comportement (`include:
  [item.nom]`, pas d'`extra_opts`).
- `docs/RENOVATE_COUVERTURE.md` : ligne `cli/cli` ajoutée (Renovate voit la version, somme liée par `gh_sha256_version`).

Version et somme vérifiées en direct contre l'API releases de `cli/cli` (v2.108.0 = dernière) et le fichier de sommes
officiel ; tarball téléchargé et sa somme confirmée avant de la figer.
