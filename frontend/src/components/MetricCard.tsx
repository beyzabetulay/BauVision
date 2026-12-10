export function MetricCard({ title, value, detail }: { title: string; value: string; detail: string }) {
  return <article className="metric-card"><h2>{title}</h2><p className="metric-value">{value}</p><p className="muted">{detail}</p></article>;
}
