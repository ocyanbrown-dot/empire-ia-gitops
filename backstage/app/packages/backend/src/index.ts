/*
 * Hi!
 *
 * Note that this is an EXAMPLE Backstage backend. Please check the README.
 *
 * Happy hacking!
 */

import { createBackend } from '@backstage/backend-defaults';

const backend = createBackend();

backend.add(import('@backstage/plugin-app-backend'));
backend.add(import('@backstage/plugin-proxy-backend'));

// scaffolder plugin
backend.add(import('@backstage/plugin-scaffolder-backend'));
backend.add(import('@backstage/plugin-scaffolder-backend-module-github'));
backend.add(
  import('@backstage/plugin-scaffolder-backend-module-notifications'),
);

// techdocs plugin
backend.add(import('@backstage/plugin-techdocs-backend'));

// auth plugin
backend.add(import('@backstage/plugin-auth-backend'));
// See https://backstage.io/docs/backend-system/building-backends/migrating#the-auth-plugin
backend.add(import('@backstage/plugin-auth-backend-module-guest-provider'));
// See https://backstage.io/docs/auth/guest/provider

// catalog plugin
backend.add(import('@backstage/plugin-catalog-backend'));
backend.add(
  import('@backstage/plugin-catalog-backend-module-scaffolder-entity-model'),
);

// See https://backstage.io/docs/features/software-catalog/configuration#subscribing-to-catalog-errors
backend.add(import('@backstage/plugin-catalog-backend-module-logs'));

// permission plugin
backend.add(import('@backstage/plugin-permission-backend'));
// See https://backstage.io/docs/permissions/getting-started for how to create your own permission policy
backend.add(
  import('@backstage/plugin-permission-backend-module-allow-all-policy'),
);

// search plugin
backend.add(import('@backstage/plugin-search-backend'));

// search engine
// See https://backstage.io/docs/features/search/search-engines
backend.add(import('@backstage/plugin-search-backend-module-pg'));

// search collators
backend.add(import('@backstage/plugin-search-backend-module-catalog'));
backend.add(import('@backstage/plugin-search-backend-module-techdocs'));

// kubernetes plugin
backend.add(import('@backstage/plugin-kubernetes-backend'));

// user settings plugin
backend.add(import('@backstage/plugin-user-settings-backend'));

// notifications and signals plugins
backend.add(import('@backstage/plugin-notifications-backend'));
backend.add(import('@backstage/plugin-signals-backend'));

// mcp actions plugin
backend.add(import('@backstage/plugin-mcp-actions-backend'));

// tech insights plugin (Empire IA, module 227) : backend (ses trois récupérateurs de faits intégrés) et vérificateur
// json-rules-engine (jsonfc), paquets officiels seulement. La fiche de la charte (annotations empire-ia/*) est vérifiée
// par le plugin Scorecard ci-dessous (Tech Insights n'a aucun récupérateur officiel qui lise une annotation).
// See https://github.com/backstage/community-plugins/tree/main/workspaces/tech-insights
backend.add(import('@backstage-community/plugin-tech-insights-backend'));
backend.add(
  import('@backstage-community/plugin-tech-insights-backend-module-jsonfc'),
);

// Scorecard (redhat-developer/rhdh-plugins, Empire IA, issue #636) : la fiche de la charte, ses 13 champs vérifiés un
// par un en configuration (scorecard.metricProviders.catalog dans app-config.yaml) sur les annotations empire-ia/*.
// Paquets officiels seulement ; remplace le TROU *fiche-empire* de docs/PIECES_MAISON.md.
// See https://github.com/redhat-developer/rhdh-plugins/tree/main/workspaces/scorecard
backend.add(import('@red-hat-developer-hub/backstage-plugin-scorecard-backend'));
backend.add(
  import(
    '@red-hat-developer-hub/backstage-plugin-scorecard-backend-module-catalog'
  ),
);

backend.start();
