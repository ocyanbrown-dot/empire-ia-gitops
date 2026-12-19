/*
 * Module Tech Insights « fiche-empire » (Empire IA, charte des statuts, docs/CHARTE_STATUTS.md du dépôt).
 *
 * Seul code ajouté à l'application create-app : Tech Insights n'a que trois récupérateurs de faits intégrés
 * (entityMetadataFactRetriever, entityOwnershipFactRetriever, techdocsFactRetriever) et aucun ne lit une annotation
 * choisie ; le README officiel de @backstage-community/plugin-tech-insights-backend (« Creating custom implementations
 * of FactRetrievers ») dit de passer par ce point d'extension, avec ce gabarit (catalogue lu au nom du plugin).
 *
 * Aucune règle ici : chaque fait est la valeur telle quelle de l'annotation empire-ia/<champ> de l'entité (posée par
 * le gabarit des fiches du job Nomad backstage), chaîne vide si elle manque. Ce qu'est une fiche complète est écrit
 * dans app-config.yaml (techInsights.factChecker.checks, vérificateur json-rules-engine officiel, module jsonfc).
 */
import { createBackendModule } from '@backstage/backend-plugin-api';
import { CatalogClient } from '@backstage/catalog-client';
import {
  FactRetriever,
  techInsightsFactRetrieversExtensionPoint,
} from '@backstage-community/plugin-tech-insights-node';

// Les 13 champs de « La fiche obligatoire de chaque module » (docs/CHARTE_STATUTS.md), dans l'ordre de la charte.
export const CHAMPS_FICHE = [
  'raison_d_etre',
  'mission',
  'question_live',
  'type',
  'objectif',
  'sli_requete',
  'slo_seuil',
  'fenetre',
  'verificateur',
  'canari',
  'sens_attendu',
  'proprietaire',
  'depend_de',
] as const;

const annotation = (champ: string) => `empire-ia/${champ.replace(/_/g, '-')}`;

export const ficheEmpireFactRetriever: FactRetriever = {
  id: 'ficheEmpireFactRetriever',
  version: '0.1.0',
  title: 'Fiche de la charte',
  description:
    'Les 13 champs de la fiche obligatoire (annotations empire-ia/*), valeur telle quelle',
  entityFilter: [{ kind: 'component', 'spec.type': 'module' }],
  schema: Object.fromEntries(
    CHAMPS_FICHE.map(champ => [
      champ,
      { type: 'string', description: `Annotation ${annotation(champ)}` },
    ]),
  ),
  handler: async ({ discovery, entityFilter, auth }) => {
    const { token } = await auth.getPluginRequestToken({
      onBehalfOf: await auth.getOwnServiceCredentials(),
      targetPluginId: 'catalog',
    });
    const catalog = new CatalogClient({ discoveryApi: discovery });
    const entities = await catalog.getEntities(
      { filter: entityFilter },
      { token },
    );
    return entities.items.map(entity => ({
      entity: {
        namespace: entity.metadata.namespace ?? 'default',
        kind: entity.kind,
        name: entity.metadata.name,
      },
      facts: Object.fromEntries(
        CHAMPS_FICHE.map(champ => [
          champ,
          String(entity.metadata.annotations?.[annotation(champ)] ?? ''),
        ]),
      ),
    }));
  },
};

export const techInsightsModuleFicheEmpire = createBackendModule({
  pluginId: 'tech-insights',
  moduleId: 'fiche-empire',
  register(reg) {
    reg.registerInit({
      deps: { retrievers: techInsightsFactRetrieversExtensionPoint },
      async init({ retrievers }) {
        retrievers.addFactRetrievers({ ficheEmpireFactRetriever });
      },
    });
  },
});
