import { useLocale } from '../locales';
import { isCalendarDate } from '../locales/format';
import type { CaptureSelection, ComparisonSelection, ComparisonSide } from '../types/application';

interface Props {
  selection: ComparisonSelection;
  onChange: (side: ComparisonSide, selection: CaptureSelection) => void;
}

export function Comparison({ selection, onChange }: Props) {
  const { t, format, locale } = useLocale();
  const dates = [selection.left.date, selection.right.date];
  const range = dates.every(isCalendarDate) ? [...dates].sort() : null;
  const days = range
    ? (Date.parse(`${range[1]}T00:00:00Z`) - Date.parse(`${range[0]}T00:00:00Z`)) / 86_400_000 + 1
    : null;

  return <>
    <div className="panel comparison-notice">
      <span className="tag">{t.common.planned}</span>
      <p>{t.comparison.unavailable}</p>
      <p className="muted">{t.dashboard.comparisonHint}</p>
      <p className="muted" id="comparison-hours-hint">{t.comparison.hoursHint}</p>
    </div>
    <div className="comparison-grid">
      {(['left', 'right'] as const).map(side => {
        const capture = selection[side];
        const isLeft = side === 'left';
        return <section className="panel comparison-side" key={side} aria-labelledby={`comparison-${side}-title`}>
          <h2 id={`comparison-${side}-title`}>{isLeft ? t.comparison.sideA : t.comparison.sideB}</h2>
          <div className="comparison-controls">
            <label htmlFor={`comparison-${side}-date`}>
              {isLeft ? t.comparison.dateA : t.comparison.dateB}
              <input
                id={`comparison-${side}-date`} type="date" min="0001-01-01" max="9999-12-31"
                lang={locale} aria-describedby="comparison-date-hint"
                value={capture.date}
                onChange={event => {
                  const date = event.target.value;
                  onChange(side, { ...capture, date: isCalendarDate(date) ? date : '' });
                }}
              />
            </label>
            <label htmlFor={`comparison-${side}-hour`}>
              {isLeft ? t.comparison.hourA : t.comparison.hourB}
              <select
                id={`comparison-${side}-hour`} value={capture.hour} aria-describedby="comparison-hours-hint"
                onChange={event => onChange(side, { ...capture, hour: Number(event.target.value) })}
              >
                {Array.from({ length: 24 }, (_, hour) => <option key={hour} value={hour}>{format.formatHour(hour)}</option>)}
              </select>
            </label>
          </div>
          <dl className="comparison-selection">
            <dt>{t.comparison.selectedDate}</dt>
            <dd>{isCalendarDate(capture.date) ? format.formatCalendarDate(capture.date) : t.comparison.noDate}</dd>
            <dt>{t.comparison.selectedHour}</dt>
            <dd>{format.formatHour(capture.hour)}</dd>
          </dl>
          <div className="image-placeholder" role="img" aria-label={isLeft ? t.comparison.placeholderA : t.comparison.placeholderB}>
            <strong>{t.comparison.noImage}</strong>
            <p>{t.comparison.unavailable}</p>
          </div>
        </section>;
      })}
    </div>
    <p className="muted comparison-date-hint" id="comparison-date-hint">{t.comparison.dateHint}</p>
    <section className="panel comparison-range" aria-labelledby="comparison-range-title">
      <h2 id="comparison-range-title">{t.comparison.range}</h2>
      {range && days !== null ? <>
        <p>{format.formatCalendarDate(range[0])} – {format.formatCalendarDate(range[1])}</p>
        <p>{t.comparison.calendarDays}: {format.formatNumber(days)}</p>
      </> : <p>{t.comparison.rangePrompt}</p>}
      <p className="muted">{t.comparison.datasetRange}</p>
    </section>
  </>;
}
