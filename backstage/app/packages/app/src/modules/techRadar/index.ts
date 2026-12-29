/*
 * Module frontal qui remplace le chargeur de données par défaut du plugin Tech Radar (module 155) par le nôtre,
 * EmpireTechRadarApi, qui lit les niveaux vivants dans Prometheus (aucune donnée écrite à la main).
 *
 * Nouveau système frontal : le plugin (@backstage-community/plugin-tech-radar/alpha) déclare son API par défaut via
 * ApiBlueprint sans nom explicite (id d'extension « api:tech-radar »). Un createFrontendModule visant le même pluginId
 * avec un ApiBlueprint sans nom produit le même id et remplace donc l'API par défaut (doc officielle « Extension
 * overrides »). À placer dans features APRÈS le plugin.
 */
import { ApiBlueprint, createFrontendModule } from '@backstage/frontend-plugin-api';
import { discoveryApiRef, fetchApiRef } from '@backstage/core-plugin-api';
import { techRadarApiRef } from '@backstage-community/plugin-tech-radar';
import { EmpireTechRadarApi } from './EmpireTechRadarApi';

const techRadarApi = ApiBlueprint.make({
  params: defineParams =>
    defineParams({
      api: techRadarApiRef,
      deps: { discoveryApi: discoveryApiRef, fetchApi: fetchApiRef },
      factory: ({ discoveryApi, fetchApi }) =>
        new EmpireTechRadarApi({ discoveryApi, fetchApi }),
    }),
});

export default createFrontendModule({
  pluginId: 'tech-radar',
  extensions: [techRadarApi],
});
