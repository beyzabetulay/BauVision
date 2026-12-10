import { useLocale } from '../locales';
import { isCalendarDate } from '../locales/format';
import type { ConstructionEvent, DailySummary } from '../types/events';

export function addDays(day: string, count: number) {
  const value = new Date(`${day}T00:00:00Z`);
  value.setUTCDate(value.getUTCDate() + count);
  if (value.getUTCFullYear() < 1) return '0001-01-01';
  if (value.getUTCFullYear() > 9999) return '9999-12-31';
  return value.toISOString().slice(0, 10);
}

export function isoWeek(day: string) {
  const thursday = new Date(`${day}T00:00:00Z`);
  thursday.setUTCDate(thursday.getUTCDate() + 4 - (thursday.getUTCDay() || 7));
  const year = thursday.getUTCFullYear();
  const first = new Date(`${String(year).padStart(4, '0')}-01-01T00:00:00Z`);
  return { year, week: Math.ceil(((thursday.getTime() - first.getTime()) / 86400000 + 1) / 7) };
}

export function timelineMark(event: ConstructionEvent) {
  if (event.activity_start && event.activity_end) return { kind: 'activity', start: event.activity_start, end: event.activity_end };
  if (event.confirmed_day) return { kind: 'milestone', start: event.confirmed_day, end: event.confirmed_day };
  if (event.interval_start && event.interval_end) return { kind: 'interval', start: event.interval_start, end: event.interval_end };
  return { kind: 'open', start: event.interval_end, end: event.interval_end };
}

export function DailyGantt({ events, daily, start, end, scale, selected, onSelect, onNavigate }: {
  events: ConstructionEvent[]; daily: DailySummary[]; start: string; end: string; scale: 'day' | 'week';
  selected: string; onSelect: (id: string) => void; onNavigate: (days: number) => void;
}) {
  const { t, format } = useLocale();
  const e = t.events;
  if (!isCalendarDate(start) || !isCalendarDate(end) || start > end) return <p role="status">{e.noRange}</p>;
  const step = scale === 'week' ? 7 : 1;
  const windowStart = scale === 'week' ? addDays(start, -((new Date(`${start}T00:00:00Z`).getUTCDay() + 6) % 7)) : start;
  const days: string[] = [];
  let day = windowStart;
  while (day <= end && days.length < (scale === 'week' ? 12 : 42)) {
    days.push(day);
    const next = addDays(day, step);
    if (next <= day) break;
    day = next;
  }
  const visibleEnd = addDays(days[days.length - 1], step - 1);
  const dateIndex = (value: string) => Math.floor((Date.parse(`${value}T00:00:00Z`) - Date.parse(`${windowStart}T00:00:00Z`)) / 86400000 / step);
  const types = e.types as Record<string, string>;
  const legend = e.marks as Record<string, string>;
  const summaries = e.summaries as Record<string, string>;
  const statuses = e.statuses as Record<string, string>;
  return <section className="daily-gantt" aria-label={e.gantt}>
    <div className="event-toolbar"><button onClick={() => onNavigate(-days.length * step)}>{e.previousRange}</button><strong>{format.formatCalendarDate(start)} – {format.formatCalendarDate(visibleEnd)}</strong><button onClick={() => onNavigate(days.length * step)}>{e.nextRange}</button></div>
    <p className="muted">{e.ganttHint}</p>
    <p>{Object.values(e.marks).join(' · ')}</p>
    {visibleEnd < end && <p role="status">{e.windowLimited}</p>}
    <div className="gantt-scroll" role="region" tabIndex={0} aria-label={e.gantt}>
      <div className="gantt-grid" role="table" aria-label={e.gantt} style={{ gridTemplateColumns: `240px repeat(${days.length}, minmax(${scale === 'week' ? 100 : 56}px, 1fr))` }}>
        <div role="row" className="gantt-row"><strong role="columnheader">{e.observed}</strong>{days.map(value => <span role="columnheader" key={value} title={format.formatCalendarDate(value)}>{scale === 'week' ? `${e.calendarWeek} ${format.formatNumber(isoWeek(value).week)} · ${isoWeek(value).year}` : format.formatCalendarDate(value)}</span>)}</div>
        <div role="row" className="gantt-row"><span role="rowheader">{e.dailyAvailability}</span>{days.map(value => {
          const records = daily.filter(d => d.day >= value && d.day <= addDays(value, step - 1));
          return <span role="cell" className="gantt-availability" key={value}>{records.length ? records.map(d => summaries[d.summary] ?? e.unknown).join(' / ') : e.unavailableDay}</span>;
        })}</div>
        {events.map(event => {
          const mark = timelineMark(event);
          const left = mark.start ? dateIndex(mark.start) : -1;
          const right = mark.end ? dateIndex(mark.end) : -1;
          const visible = mark.start && mark.end && right >= 0 && left < days.length;
          return <div role="row" className="gantt-row" key={event.event_id}>
            <button role="rowheader" className={selected === event.event_id ? 'selected-event' : ''} onClick={() => onSelect(event.event_id)}>{types[event.event_type] ?? e.manual} · {event.origin === 'manual' ? e.manual : e.automatic} · {statuses[event.verification_status] ?? e.unknown}</button>
            <div role="cell" className="gantt-track" style={{ gridColumn: `2 / span ${days.length}` }}>
              {visible ? <button className={`gantt-mark ${mark.kind} ${event.verification_status === 'rejected' ? 'rejected' : ''}`} onClick={() => onSelect(event.event_id)}
                style={{ left: `${Math.max(0, left) / days.length * 100}%`, width: `${(Math.min(days.length - 1, right) - Math.max(0, left) + 1) / days.length * 100}%` }}
                title={`${types[event.event_type] ?? e.manual}: ${legend[mark.kind]}`} aria-label={`${types[event.event_type] ?? e.manual}: ${legend[mark.kind]}`}>
                {mark.kind === 'milestone' ? '◆' : mark.kind === 'open' ? '○' : legend[mark.kind]}
              </button> : <span className="gantt-unresolved">{!mark.start ? e.unresolved : e.outsideRange}</span>}
            </div>
          </div>;
        })}
      </div>
    </div>
    {!events.length && <p role="status">{e.noEvents}</p>}
  </section>;
}
