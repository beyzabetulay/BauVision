import { useLocale } from '../locales';

export function PlannedPage() {
  const { t } = useLocale();
  return <section className="panel planned-panel"><span className="planned-mark" aria-hidden="true">—</span><span className="tag">{t.common.planned}</span><h2>{t.common.unavailable}</h2><p>{t.common.plannedDetail}</p></section>;
}
