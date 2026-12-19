/*
 * Plugin Prometheus de Roadie (@roadiehq/backstage-plugin-prometheus, module 393) dans le nouveau système frontal :
 * il n'existe qu'en plugin « hérité », branché par les adaptateurs officiels de Backstage (convertLegacyPlugin de
 * @backstage/core-compat-api, convertLegacy*Extension de @backstage/plugin-catalog-react/alpha), doc « Migrating
 * plugins » du nouveau système frontal. Onglet et carte n'apparaissent que sur une entité qui porte l'annotation
 * prometheus.io/rule (isPrometheusAvailable) : le OUI/NON en direct de son module (série lue par les sondes slo-*).
 */
import { convertLegacyPlugin } from '@backstage/core-compat-api';
import {
  convertLegacyEntityCardExtension,
  convertLegacyEntityContentExtension,
} from '@backstage/plugin-catalog-react/alpha';
import {
  backstagePluginPrometheusPlugin,
  EntityPrometheusContent,
  EntityPrometheusGraphCard,
  isPrometheusAvailable,
} from '@roadiehq/backstage-plugin-prometheus';

export const prometheusPlugin = convertLegacyPlugin(
  backstagePluginPrometheusPlugin,
  {
    extensions: [
      convertLegacyEntityContentExtension(EntityPrometheusContent, {
        name: 'prometheus',
        path: '/prometheus',
        title: 'Prometheus',
        filter: isPrometheusAvailable,
      }),
      convertLegacyEntityCardExtension(EntityPrometheusGraphCard, {
        name: 'prometheus-graph',
        filter: isPrometheusAvailable,
      }),
    ],
  },
);
