import { useEffect, useRef, useState, type FormEvent } from 'react';
import { EventApiError, fetchRun, fetchRuns, imagePath, recordReview } from '../api/events';
import { addDays, DailyGantt } from '../components/DailyGantt';
import { useLocale } from '../locales';
import { isCalendarDate } from '../locales/format';
import type { ConstructionEvent, EventRun, EventSelection, ObservationTime, RunSummary } from '../types/events';

export function EventPage({ projectId, cameraId, timeline, selection, onSelection }: {
  projectId: string; cameraId: string; timeline: boolean; selection: EventSelection; onSelection: (value: EventSelection) => void;
}) {
  const { t, format, locale } = useLocale();
  const e = t.events;
  const [runs, setRuns] = useState<RunSummary[]>([]);
  const [run, setRun] = useState<EventRun | null>(null);
  const [state, setState] = useState('idle');
  const [attempt, setAttempt] = useState(0);
  const [imageIndex, setImageIndex] = useState(0);
  const [imageError, setImageError] = useState(false);
  const [writeState, setWriteState] = useState('');
  const runId = runs.some(r => r.run_id === selection.runId) ? selection.runId : runs[0]?.run_id ?? '';
  const activeScope = useRef('');
  activeScope.current = `${projectId}/${cameraId}/${runId}`;
  useEffect(() => () => { activeScope.current = ''; }, []);
  const change = (patch: Partial<EventSelection>) => onSelection({ ...selection, ...patch });
  const types = e.types as Record<string, string>;
  const statuses = e.statuses as Record<string, string>;
  const summaries = e.summaries as Record<string, string>;
  useEffect(() => {
    setRun(null); setRuns([]); setState('idle');
    if (!projectId || !cameraId) return;
    const controller = new AbortController();
    let active = true;
    setState('loading');
    fetchRuns(projectId, cameraId, controller.signal).then(result => {
      if (active) { setRuns(result); setState(result.length ? 'ready' : 'empty'); }
    }, error => { if (active) setState(error instanceof EventApiError && error.status === 503 ? 'unavailable' : 'error'); });
    return () => { active = false; controller.abort(); };
  }, [projectId, cameraId, attempt]);
  useEffect(() => {
    setRun(null);
    if (!runId) return;
    const controller = new AbortController();
    let active = true;
    setState('loading');
    fetchRun(projectId, cameraId, runId, controller.signal).then(result => {
      if (active) { setRun(result); setState('ready'); }
    }, () => { if (active) setState('error'); });
    return () => { active = false; controller.abort(); };
  }, [projectId, cameraId, runId, attempt]);
  useEffect(() => { setImageIndex(0); setWriteState(''); }, [selection.selectedId, runId]);
  useEffect(() => { setImageError(false); }, [imageIndex, selection.selectedId, runId]);
  if (!projectId || !cameraId) return <section className="panel state-panel" role="status">{e.chooseScope}</section>;
  if (state !== 'ready' || !run) return <section className="panel state-panel" role={state === 'error' ? 'alert' : 'status'}>
    <p>{state === 'loading' ? e.loading : state === 'empty' ? e.noRuns : state === 'unavailable' ? e.unavailable : e.error}</p>
    {state !== 'loading' && <button onClick={() => setAttempt(n => n + 1)}>{e.retry}</button>}
  </section>;
  const dateValues = [...run.daily.map(d => d.day), ...run.events.flatMap(event => [event.confirmed_day, event.interval_start, event.interval_end, event.activity_start, event.activity_end].filter((v): v is string => !!v))].sort();
  const start = selection.start || dateValues[0] || '';
  const end = selection.end || dateValues[dateValues.length - 1] || '';
  const invalidRange = (!!start && !isCalendarDate(start)) || (!!end && !isCalendarDate(end)) || (!!start && !!end && start > end);
  const inRange = (event: ConstructionEvent) => {
    const left = event.confirmed_day || event.activity_start || event.interval_start;
    const right = event.confirmed_day || event.activity_end || event.interval_end;
    return (!start || !right || right >= start) && (!end || !left || left <= end);
  };
  const events = run.events.filter(event => (!selection.eventType || event.event_type === selection.eventType)
    && (!selection.status || event.verification_status === selection.status) && inRange(event))
    .sort((a, b) => (a.confirmed_day || a.interval_end || '9999').localeCompare(b.confirmed_day || b.interval_end || '9999'));
  const selected = run.events.find(event => event.event_id === selection.selectedId);
  const daily = run.daily.filter(d => (!start || d.day >= start) && (!end || d.day <= end));
  const dateLabel = (day: string | null) => day ? format.formatCalendarDate(day) : e.unresolved;
  const timeLabel = (time: ObservationTime | null) => !time ? e.unknown : time.exact_timestamp
    ? format.formatDateTime(new Date(time.exact_timestamp), { dateStyle: 'long', timeStyle: 'medium', timeZone: time.timezone })
    : `${dateLabel(time.day)}${time.hour !== null ? ` · ${format.formatHour(time.hour)} (${e.hourBucket})` : ''}`;
  const related = selected ? run.observations.filter(o => selected.evidence_images.includes(o.image.image_id) || selected.unknown_observations.includes(o.observation_id)) : [];
  const image = related[imageIndex];
  const submit = async (event: FormEvent<HTMLFormElement>, manual: boolean) => {
    event.preventDefault();
    const form = event.currentTarget;
    const data = new FormData(form);
    setWriteState('saving');
    const submittedScope = activeScope.current;
    try {
      const action = manual ? 'manual' : String(data.get('action'));
      const updated = await recordReview(projectId, cameraId, runId, {
        expected_revision: run.revision, reviewer: data.get('reviewer'), reason: data.get('reason'), action,
        event_id: manual ? null : selected?.event_id, confirmed_day: action === 'reject' ? null : data.get('day') || null,
        description: manual ? data.get('description') : null, event_type: manual ? data.get('event_type') : 'MANUAL_OBSERVATION',
        evidence_images: manual && image ? [image.image.image_id] : [],
      });
      if (activeScope.current !== submittedScope) return;
      setRun(updated); setWriteState('saved');
      if (manual) form.reset();
    } catch { if (activeScope.current === submittedScope) setWriteState('error'); }
  };
  return <div className="event-workspace">
    <section className="panel event-controls">
      <div className="section-heading"><h2>{timeline ? e.gantt : e.title}</h2><span className="tag">{run.synthetic ? e.synthetic : e.private}</span></div>
      <div className="event-toolbar">
        <label>{e.run}<select value={runId} onChange={event => change({ runId: event.target.value, selectedId: '' })}>{runs.map(item => <option key={item.run_id} value={item.run_id}>{item.run_id}</option>)}</select></label>
        <label>{e.start}<input type="date" lang={locale} value={start} onChange={event => change({ start: event.target.value })} /></label>
        <label>{e.end}<input type="date" lang={locale} value={end} onChange={event => change({ end: event.target.value })} /></label>
        <label>{e.type}<select value={selection.eventType} onChange={event => change({ eventType: event.target.value })}><option value="">{e.all}</option>{Object.entries(types).map(([id, label]) => <option key={id} value={id}>{label}</option>)}</select></label>
        <label>{e.status}<select value={selection.status} onChange={event => change({ status: event.target.value })}><option value="">{e.all}</option>{Object.entries(statuses).map(([id, label]) => <option key={id} value={id}>{label}</option>)}</select></label>
        <button onClick={() => setAttempt(n => n + 1)}>{e.retry}</button>
      </div>
      <p className="muted">{e.zone}: {run.timezone} · {e.unresolvedCount}: {format.formatNumber(run.unresolved_observations.length)}</p>
      {run.state !== 'completed' && <p role="status" className="demo-notice">{e.partialRun}</p>}
      {invalidRange && <p role="alert">{e.invalidRange}</p>}
    </section>
    {timeline ? <section className="panel event-panel"><h2>{e.observed}</h2><p className="muted">{e.planned}</p>
      <label>{e.scale}<select value={selection.scale} onChange={event => change({ scale: event.target.value as 'day' | 'week' })}><option value="day">{e.day}</option><option value="week">{e.week}</option></select></label>
      {!invalidRange && <DailyGantt events={events} daily={run.daily} start={start} end={end} scale={selection.scale} selected={selection.selectedId}
        onSelect={selectedId => change({ selectedId })} onNavigate={days => change({ start: addDays(start, days), end: addDays(end, days) })} />}
    </section> : <section className="panel event-panel"><h2>{e.title}</h2>
      {!invalidRange && <ol className="event-list">{events.map(event => <li key={event.event_id}>
        <button className={`event-card ${selection.selectedId === event.event_id ? 'selected-event' : ''}`} onClick={() => change({ selectedId: event.event_id })}>
          <strong className="event-date">{dateLabel(event.confirmed_day || event.interval_end)}</strong><span>{types[event.event_type] ?? e.manual}</span>
          <span>{event.origin === 'manual' ? e.manual : e.automatic} · {statuses[event.verification_status] ?? e.unknown}</span>
          {!event.confirmed_day && <small>{e.interval}: {event.interval_start ? dateLabel(event.interval_start) : e.openStart} → {dateLabel(event.interval_end)}</small>}
        </button>
      </li>)}</ol>}{!events.length && <p role="status">{e.noEvents}</p>}
    </section>}
    {selected && <section className="panel event-panel" aria-label={e.details}>
      <h2>{types[selected.event_type] ?? e.manual}</h2><p className="event-date">{dateLabel(selected.confirmed_day || selected.interval_end)}</p>
      <p>{selected.origin === 'manual' ? e.manual : e.automatic} · {statuses[selected.verification_status] ?? e.unknown}</p>
      {selected.description && <p>{selected.description}</p>}
      <dl className="event-facts"><dt>{e.interval}</dt><dd>{selected.interval_start ? dateLabel(selected.interval_start) : e.openStart} → {dateLabel(selected.interval_end)}</dd>
        <dt>{e.firstSeen}</dt><dd>{timeLabel(selected.first_observed)}</dd><dt>{e.lastAbsent}</dt><dd>{timeLabel(selected.last_known_absent)}</dd>
        <dt>{e.confirmedDay}</dt><dd>{dateLabel(selected.confirmed_day)}</dd><dt>{e.support}</dt><dd>{format.formatNumber(selected.independent_support)}</dd></dl>
      <h3>{e.evidence}</h3><p className="muted">{e.imageOrder}</p>
      {image ? <div className="event-evidence"><div className="event-toolbar"><button disabled={imageIndex === 0} onClick={() => setImageIndex(i => i - 1)}>{e.previousImage}</button><span>{format.formatNumber(imageIndex + 1)} / {format.formatNumber(related.length)}</span><button disabled={imageIndex >= related.length - 1} onClick={() => setImageIndex(i => i + 1)}>{e.nextImage}</button></div>
        <p>{timeLabel(image.time)} · {e.timePrecision}: {e.precision[image.time.precision]} · {e.states[image.state]}</p>
        {(image.time.hour_resolution === 'ambiguous' || image.time.hour_resolution === 'nonexistent') && <p>{e.ambiguousHour}</p>}
        {image.processed && image.image.image_sha256 ? <>{!imageError && <img src={imagePath(projectId, cameraId, runId, image.image.image_id)} alt={`${e.evidence}: ${timeLabel(image.time)}`} onError={() => setImageError(true)} />}{imageError && <p role="status">{e.imageError}</p>}</> : <p>{e.evidenceUnavailable}</p>}
        <h3>{e.features}</h3><dl className="event-facts">{[['red_ratio', e.redRatio], ['supported_bands', e.bands], ['median_brightness', e.brightness], ['brightness_contrast', e.contrast]].map(([key, label]) => <div key={key}><dt>{label}</dt><dd>{typeof image.features[key] === 'number' ? format.formatNumber(image.features[key] as number) : e.unknown}</dd></div>)}</dl>
      </div> : <p>{e.evidenceUnavailable}</p>}
      {selected.origin === 'automatic' && <><h3>{e.detector}</h3><p>{e.detectorExplanation}</p></>}
      <h3>{e.limitations}</h3><p>{e.eventLimitations}</p>
      <details><summary>{e.provenance}</summary><pre>{JSON.stringify({ event_id: selected.event_id, detector: selected.detector_id, version: selected.detector_version, configuration: run.detector.configuration_sha256, reasons: selected.reasons, limitations: selected.limitations, frame: image?.image }, null, 2)}</pre></details>
      <details><summary>{e.history}</summary><ol>{selected.history.map((entry, i) => <li key={i}>
        {String(entry.reviewer ?? e.automatic)} · {entry.action === 'verify' ? e.verify : entry.action === 'correct' ? e.correct : entry.action === 'reject' ? e.reject : entry.action === 'manual' ? e.manual : e.automatic}
        {typeof entry.reviewed_at_utc === 'string' && ` · ${format.formatDateTime(new Date(entry.reviewed_at_utc), { dateStyle: 'long', timeStyle: 'medium', timeZone: 'UTC' })} (UTC)`}
        {typeof entry.confirmed_day === 'string' && ` · ${dateLabel(entry.confirmed_day)}`} · {String(entry.reason ?? e.detectorExplanation)}
      </li>)}</ol></details>
      <form className="event-form" onSubmit={event => submit(event, false)}><h3>{e.review}</h3><p>{e.manualHint}</p>
        <label>{e.action}<select name="action"><option value="verify">{e.verify}</option><option value="correct">{e.correct}</option><option value="reject">{e.reject}</option></select></label>
        <label>{e.confirmedDay}<input type="date" name="day" lang={locale} /></label>
        <label>{e.reviewer}<input name="reviewer" required pattern="[a-z0-9][a-z0-9_-]{0,63}" maxLength={64} /></label>
        <label>{e.reason}<input name="reason" required maxLength={1024} /></label><button disabled={writeState === 'saving'}>{writeState === 'saving' ? e.saving : e.save}</button>
      </form>
    </section>}
    <section className="panel event-panel"><h2>{e.daily}</h2><div className="gantt-scroll"><table className="event-table"><thead><tr>{[e.day, e.available, e.processed, e.states.PRESENT, e.states.ABSENT, e.states.UNKNOWN, e.unprocessed, e.status].map(label => <th key={label}>{label}</th>)}</tr></thead><tbody>{daily.map(d => <tr key={d.day}><th>{dateLabel(d.day)}</th>{[d.available_count, d.processed_count, d.present_count, d.absent_count, d.unknown_count, d.unprocessed_count].map((n, i) => <td key={i}>{format.formatNumber(n)}</td>)}<td>{summaries[d.summary] ?? e.unknown}</td></tr>)}</tbody></table></div></section>
    <section className="panel event-panel"><form className="event-form" onSubmit={event => submit(event, true)}><h2>{e.createManual}</h2><p>{e.manualHint}</p>
      <label>{e.type}<select name="event_type" defaultValue="MANUAL_OBSERVATION">{Object.entries(types).map(([id, label]) => <option key={id} value={id}>{label}</option>)}</select></label>
      <label>{e.optionalDay}<input type="date" name="day" lang={locale} /></label><label>{e.descriptionLabel}<textarea name="description" required maxLength={2000} /></label>
      <label>{e.reviewer}<input name="reviewer" required pattern="[a-z0-9][a-z0-9_-]{0,63}" maxLength={64} /></label><label>{e.reason}<input name="reason" required maxLength={1024} /></label>
      <button disabled={writeState === 'saving'}>{writeState === 'saving' ? e.saving : e.save}</button>
    </form></section>
    {writeState && writeState !== 'saving' && <p role={writeState === 'error' ? 'alert' : 'status'}>{writeState === 'error' ? e.writeError : e.saved}</p>}
    <section className="panel event-panel"><h2>{e.metrics}</h2><dl className="event-facts">{[['detector_executions', e.executions], ['cache_hits', e.cache], ['duration_seconds', e.duration]].map(([key, label]) => <div key={key}><dt>{label}</dt><dd>{typeof run.metrics[key] === 'number' ? format.formatNumber(run.metrics[key] as number) : e.unknown}</dd></div>)}</dl></section>
  </div>;
}
