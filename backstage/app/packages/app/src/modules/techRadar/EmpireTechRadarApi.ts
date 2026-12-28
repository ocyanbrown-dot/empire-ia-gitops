/*
 * Chargeur de données du plugin Tech Radar (@backstage-community/plugin-tech-radar, module 155) pour Empire IA.
 *
 * Aucune donnée écrite à la main : le radar lit la seule source de vérité, Prometheus. Pour chaque module décidé,
 * empire:module:niveau porte son niveau vivant (1 DÉCIDÉ, 2 INSTALLÉ, 3 DÉMARRÉ, 4 RÉPOND, 4.5 PROBATION EN SERVICE,
 * 5 EN SERVICE), calculé par la charte v2. Le navigateur passe par le proxy du backend Backstage (/prometheus/api,
 * déjà déclaré pour le plugin Prometheus de Roadie, module 393 : target http://100.64.0.2:9095/api/v1/). Prometheus
 * périme une série non réévaluée depuis 5 min ; un module présent ici est donc aussi frais. Le verdict (anneau) vient
 * du niveau, pas d'un jugement écrit.
 */
import { DiscoveryApi, FetchApi } from '@backstage/frontend-plugin-api';
import { TechRadarApi } from '@backstage-community/plugin-tech-radar';
import {
  RadarEntry,
  TechRadarLoaderResponse,
} from '@backstage-community/plugin-tech-radar-common';

// Anneaux = le verdict de la charte (raison d'être de la fiche 155) ; l'anneau d'un module vient de son niveau vivant.
const RINGS = [
  {
    id: 'adopter',
    name: 'Adopter',
    color: '#1f9d55',
    description: 'EN SERVICE ou PROBATION (niveau 4,5 ou 5).',
  },
  {
    id: 'essayer',
    name: 'Essayer',
    color: '#2779bd',
    description: 'RÉPOND : la surface est là, le travail reste à prouver (niveau 4).',
  },
  {
    id: 'evaluer',
    name: 'Évaluer',
    color: '#8795a1',
    description: 'INSTALLÉ ou DÉMARRÉ (niveau 2 ou 3).',
  },
  {
    id: 'retirer',
    name: 'Retirer',
    color: '#cc1f1a',
    description: 'DÉCIDÉ seulement ou dégradé (niveau sous 2).',
  },
];

// Quadrants = bandes de numéro du registre. Partition factuelle, aucune catégorie inventée : le numéro du module,
// tel quel, décide du quadrant. L'axe qui porte le sens est l'anneau (le verdict).
const QUADRANTS = [
  { id: 'q1', name: 'Modules 1 à 99' },
  { id: 'q2', name: 'Modules 100 à 199' },
  { id: 'q3', name: 'Modules 200 à 299' },
  { id: 'q4', name: 'Modules 300 et plus' },
];

function anneauPour(niveau: number): string {
  if (niveau >= 4.5) return 'adopter';
  if (niveau >= 4) return 'essayer';
  if (niveau >= 2) return 'evaluer';
  return 'retirer';
}

function quadrantPour(numero: number): string {
  if (numero < 100) return 'q1';
  if (numero < 200) return 'q2';
  if (numero < 300) return 'q3';
  return 'q4';
}

export class EmpireTechRadarApi implements TechRadarApi {
  private readonly discoveryApi: DiscoveryApi;
  private readonly fetchApi: FetchApi;

  constructor(opts: { discoveryApi: DiscoveryApi; fetchApi: FetchApi }) {
    this.discoveryApi = opts.discoveryApi;
    this.fetchApi = opts.fetchApi;
  }

  async load(_id: string | undefined): Promise<TechRadarLoaderResponse> {
    const proxyBase = await this.discoveryApi.getBaseUrl('proxy');
    const query = encodeURIComponent('empire:module:niveau');
    const res = await this.fetchApi.fetch(
      `${proxyBase}/prometheus/api/query?query=${query}`,
    );
    if (!res.ok) {
      throw new Error(
        `Tech Radar : lecture de Prometheus échouée (${res.status} ${res.statusText}).`,
      );
    }
    const body = await res.json();
    const results: Array<{
      metric?: { numero?: string; module?: string };
      value?: [number, string];
    }> = body?.data?.result ?? [];
    const now = new Date();

    const entries: RadarEntry[] = results
      .map(r => {
        const numero = Number(r.metric?.numero);
        const module = String(r.metric?.module ?? `module ${numero}`);
        const niveau = Number(r.value?.[1]);
        if (!Number.isFinite(numero) || !Number.isFinite(niveau)) {
          return undefined;
        }
        const entry: RadarEntry = {
          key: `module-${numero}`,
          id: `module-${numero}`,
          title: `${numero} · ${module}`,
          quadrant: quadrantPour(numero),
          description: `Niveau vivant ${niveau} (empire:module:niveau).`,
          timeline: [
            {
              date: now,
              ringId: anneauPour(niveau),
              description: `Niveau ${niveau} au dernier passage.`,
            },
          ],
        };
        return entry;
      })
      .filter((e): e is RadarEntry => Boolean(e))
      .sort((a, b) => a.title.localeCompare(b.title, 'fr'));

    return { quadrants: QUADRANTS, rings: RINGS, entries };
  }
}
