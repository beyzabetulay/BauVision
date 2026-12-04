import { MetricCard } from '../components/MetricCard';
import { useLocale } from '../locales';

export function Dashboard() {
  const { t } = useLocale();
  return <>
    <section className="metric-grid" aria-label={t.nav.dashboard}>
      <MetricCard title={t.dashboard.images} value={t.common.noData} detail={t.dashboard.imagesHint} />
      <MetricCard title={t.dashboard.coverage} value={t.common.notEvaluated} detail={t.dashboard.coverageHint} />
      <MetricCard title={t.dashboard.processing} value={t.common.unavailable} detail={t.dashboard.processingHint} />
      <MetricCard title={t.dashboard.progress} value={t.common.notEvaluated} detail={t.dashboard.progressHint} />
      <MetricCard title={t.dashboard.deviation} value={t.common.noData} detail={t.dashboard.deviationHint} />
    </section>
    <section className="panel next-panel"><span className="eyebrow">{t.dashboard.next}</span><h2>{t.dashboard.nextTitle}</h2><p>{t.dashboard.nextDetail}</p><span className="tag">{t.common.planned}</span></section>
  </>;
}
