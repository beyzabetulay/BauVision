import type { EventRun, RunSummary } from '../types/events';
import { isCalendarDate } from '../locales/format';

const id = (value: string) => {
  if (!/^[a-z0-9][a-z0-9_-]{0,63}$/.test(value)) throw new Error('Invalid event identifier');
  return encodeURIComponent(value);
};
export const scopePath = (project: string, camera: string) => `/api/v1/events/projects/${id(project)}/cameras/${id(camera)}`;
export const runPath = (project: string, camera: string, run: string) => `${scopePath(project, camera)}/runs/${id(run)}`;
export const imagePath = (project: string, camera: string, run: string, image: string) => `${runPath(project, camera, run)}/images/${id(image)}`;

export class EventApiError extends Error {
  constructor(public status: number) { super('Local event request failed'); }
}

async function request(path: string, options: RequestInit) {
  const response = await fetch(path, options);
  if (!response.ok) throw new EventApiError(response.status);
  return response.json();
}

export async function fetchRuns(project: string, camera: string, signal: AbortSignal): Promise<RunSummary[]> {
  const value = await request(`${scopePath(project, camera)}/runs`, { signal });
  if (!Array.isArray(value.runs) || value.runs.some((r: RunSummary) => r.project_id !== project || r.camera_id !== camera || typeof r.run_id !== 'string')) throw new Error('Invalid event runs');
  return value.runs;
}

export function checkRun(value: EventRun, project: string, camera: string, run: string): EventRun {
  if (value.project_id !== project || value.camera_id !== camera || value.run_id !== run || !Number.isInteger(value.revision)
    || !Array.isArray(value.events) || !Array.isArray(value.daily) || !Array.isArray(value.observations)
    || !Array.isArray(value.unresolved_observations) || !value.detector
    || value.events.some(e => e.project_id !== project || e.camera_id !== camera || !Array.isArray(e.history)
      || (e.confirmed_day !== null && !isCalendarDate(e.confirmed_day)))
    || value.daily.some(d => !isCalendarDate(d.day))) throw new Error('Invalid construction event result');
  for (const event of value.events) {
    id(event.event_id);
    if (!Array.isArray(event.evidence_images) || !Array.isArray(event.reasons) || !Array.isArray(event.limitations)
      || !Array.isArray(event.unknown_observations) || !['automatic', 'manual'].includes(event.origin)) throw new Error('Invalid event evidence');
    event.evidence_images.forEach(id);
    for (const day of [event.interval_start, event.interval_end, event.activity_start, event.activity_end]) {
      if (day !== null && !isCalendarDate(day)) throw new Error('Invalid event day');
    }
  }
  for (const observation of value.observations) {
    id(observation.image.image_id);
    if (!['PRESENT', 'ABSENT', 'UNKNOWN'].includes(observation.state)
      || !['day', 'hour', 'exact', 'unknown'].includes(observation.time.precision)
      || (observation.time.day !== null && !isCalendarDate(observation.time.day))
      || (observation.time.hour !== null && (!Number.isInteger(observation.time.hour) || observation.time.hour < 0 || observation.time.hour > 23))) throw new Error('Invalid image observation');
  }
  return value;
}

export async function fetchRun(project: string, camera: string, run: string, signal: AbortSignal): Promise<EventRun> {
  return checkRun(await request(runPath(project, camera, run), { signal }), project, camera, run);
}

export async function recordReview(project: string, camera: string, run: string, payload: Record<string, unknown>): Promise<EventRun> {
  return checkRun(await request(`${runPath(project, camera, run)}/reviews`, {
    method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Baufortschritt-Local': '1' }, body: JSON.stringify(payload),
  }), project, camera, run);
}
