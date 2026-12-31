## 31/12 : #98 Renovate restauré EN SERVICE — 3 PR de dépendances qui pourrissaient, réglées à la racine (FOCUS point 6)

Renovate (#98) était retombé au niveau 1 avec une alerte **page** `SloBudgetRenovateTravail`. La sonde
`preuve-renovate-tableau` ne passe au vert que si le tableau de Renovate (issue #2) est relu depuis moins de 26 h
**ET** qu'aucune PR de `renovate[bot]` n'est ouverte depuis plus de 7 jours. Le tableau était à jour ; ce sont
trois PR ouvertes depuis le 19/12 (12 jours) qui tenaient la sonde rouge, toutes contre l'app Backstage
(`backstage/app`, module #110) :

- **#257** `react-router`/`react-router-dom` v6→v7 **[SECURITY]** (GHSA-337j-9hxr-rhxg / CVE-2026-53666, CVSS 6.1).
  L'avis lui-même précise que seules les applications **Framework Mode ou Data Mode faisant du SSR/hydratation
  manuels** sont visées ; Backstage est une **SPA en mode déclaratif, sans SSR** → **non concernée**. Et le passage
  v7 (fusion avec Remix) casse le routage de Backstage 1.58, qui épingle react-router v6. Décision : **rester en
  v6**, règle `renovate.json` (`react-router`/`react-router-dom` `allowedVersions: "<7"`) avec la raison
  documentée, exactement comme `ansible-core <2.22`. La règle part quand Backstage lui-même passera à v7.
  (Détail : `docs/erreurs_connues/backstage.md`, ligne 45.)
- **#258 / #259** : remplacements `@material-ui/core`→`@mui/material` et `@material-ui/icons`→`@mui/icons-material`.
  `@material-ui` v4 est en fin de vie ; Backstage 1.58 utilise déjà `@mui` v5 en interne. Les deux déps v4 ne
  servaient plus qu'à 4 fichiers de navigation maison (`backstage/app/packages/app/src/modules/nav/`).
  **Migration faite :**
  - `LogoIcon`, `LogoFull`, `SidebarLogo` : `makeStyles` (API de style v4) → styles en ligne (`style={{…}}`),
    plus aucune dépendance `@material-ui/core`.
  - `Sidebar` : `@material-ui/icons/{Menu,Search}` → `@mui/icons-material/{Menu,Search}`.
  - `package.json` : `@material-ui/core` et `@material-ui/icons` retirés, `@mui/icons-material ^5.12.2` ajouté
    (même version que `@mui/material` déjà tiré en transitif : 5.18.0). `yarn.lock` régénéré par `yarn install`
    sur node 24 (même majeur que le `FROM` du Dockerfile de Backstage) et vérifié par `yarn tsc`.

La quatrième PR `renovate[bot]` ouverte depuis plus de 7 jours est **#140 « mises à jour de la semaine »** (le
regroupement hebdomadaire, immortel : Renovate le recrée s'il est fermé). Elle est bloquée depuis le 18/12 par
**deux bogues d'infra du dépôt** qui reviennent à chaque passage de Renovate — exactement le pourrissement que
vise le FOCUS point 6. Les deux sont corrigés ici, à la racine, pour que le regroupement puisse enfin fusionner :

- **pre-commit `trailing-whitespace` reformatait `backstage/app/.yarn/releases/yarn-4.19.0.cjs`** (bundle figé de
  Yarn, monté de 4.13 à 4.19 par #140). On ne reformate pas un artefact tiers vendu tel quel ; les hooks
  `trailing-whitespace` et `end-of-file-fixer` écartent désormais `^backstage/app/\.yarn/`.
- **lychee (barrière « 1. ansible-lint ») tombait sur un 404 réel** :
  `https://pkgs.tailscale.com/stable/tailscale-setup-1.106.7-amd64.msi`. Tailscale a bien l'étiquette Git 1.106.7
  mais **n'a pas publié le .msi Windows** correspondant (vérifié : 1.106.7 → 404, 1.106.6 → 200). Le bump était
  donc faux (install Windows cassée aussi). On **ne touche pas** lychee (il a trouvé un vrai lien mort) : une règle
  `renovate.json` désactive le bump automatique de `tailscale_version_windows` (le datasource GitHub ne sait pas
  si le .msi existe ; cette version se monte à la main après vérification, comme le notait déjà le rôle). Sur la
  branche #140, `tailscale_version_windows` est ramené à 1.106.6 (dont le .msi existe).

Résultat visé : les trois PR #257/#258/#259 **fermées** (reprises par celle-ci), #140 **rebasée + fusionnée** après
ces correctifs → plus aucune PR `renovate[bot]` de plus de 7 jours. `preuve-renovate-tableau` repasse au vert et
#98 remonte. **Rien d'affaibli** : chaque PR est tranchée (une épinglée avec raison documentée, deux migrées, le
regroupement débloqué à la racine), lychee garde toute sa couverture, le SLO mesure toujours « aucune PR ne
pourrit ». `automerge` reste à `false` ; il revient à `true` quand ansible-pull (#16) sera EN SERVICE
(aujourd'hui 4.5), comme `renovate.json` l'indique déjà.
