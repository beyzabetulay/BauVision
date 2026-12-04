import { useLocale } from '../locales';
import type { RouteId } from '../types/application';

export function PlannedPage({ route }: { route: Exclude<RouteId, 'dashboard' | 'settings'> }) {
  const { t } = useLocale();
  return <section className="panel planned-panel"><span className="planned-mark" aria-hidden="true">—</span><span className="tag">{t.common.planned}</span><h2>{t.common.unavailable}</h2><p>{t.common.plannedDetail}</p>{route === 'comparison' && <p>{t.dashboard.comparisonHint}</p>}</section>;
}
