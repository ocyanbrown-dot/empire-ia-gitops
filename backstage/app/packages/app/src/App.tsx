import { createApp } from '@backstage/frontend-defaults';
import catalogPlugin from '@backstage/plugin-catalog/alpha';
import techRadarPlugin from '@backstage-community/plugin-tech-radar/alpha';
import '@backstage/ui/css/styles.css';
import { navModule } from './modules/nav';
import { homeModule } from './modules/home';
import { prometheusPlugin } from './modules/prometheus';
import techRadarApiModule from './modules/techRadar';

export default createApp({
  features: [
    catalogPlugin,
    navModule,
    homeModule,
    prometheusPlugin,
    techRadarPlugin,
    techRadarApiModule,
  ],
});
