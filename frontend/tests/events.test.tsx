/** FR-EVT-007/009: render actual engine output; component execution is not a browser run. */
import { execFileSync } from 'node:child_process';
import { mkdirSync, mkdtempSync } from 'node:fs';
import { resolve } from 'node:path';
import { fireEvent, render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeAll, beforeEach, expect, it, vi } from 'vitest';
import App from '../src/App';
import { addDays, DailyGantt, isoWeek, timelineMark } from '../src/components/DailyGantt';
import { LocaleProvider } from '../src/locales';
import type { ConstructionEvent, EventRun } from '../src/types/events';
import { demoCatalog } from './fixtures';

const root = resolve(process.cwd(), '..') + '/';
const python = `${root}.venv/${process.platform === 'win32' ? 'Scripts/python.exe' : 'bin/python'}`;
let directory: string;
let generated: EventRun;
let current: EventRun;
const environment = { ...process.env, PYTHONPATH: `${root}src` };

beforeAll(() => {
  mkdirSync(`${root}.build-tmp`, { recursive: true });
  directory = `${mkdtempSync(`${root}.build-tmp/frontend-events-`)}/demo`;
  generated = JSON.parse(execFileSync(python, ['-c', `
from pathlib import Path
import json, sys
from baufortschritt.events.demo import create_demo
print(json.dumps(create_demo(Path(sys.argv[1]))))
`, directory], { cwd: root, env: environment, encoding: 'utf8' }));
});

beforeEach(() => {
  current = structuredClone(generated);
  vi.stubGlobal('fetch', vi.fn().mockImplementation(async (path: string, options?: RequestInit) => {
    if (path === '/api/v1/demo/catalog') return Response.json(demoCatalog);
    if (options?.method === 'POST') {
      current = JSON.parse(execFileSync(python, ['-c', `
from pathlib import Path
import json, sys
from baufortschritt.events.storage import ResultStore
print(json.dumps(ResultStore(Path(sys.argv[1])).review('synthetic-demo', **json.load(sys.stdin))))
`, `${directory}/results`], { cwd: root, env: environment, input: String(options.body), encoding: 'utf8' }));
      return Response.json(current);
    }
    if (path.endsWith('/runs')) return Response.json({ runs: [current] });
    return Response.json(current);
  }));
});

async function openDiary() {
  const user = userEvent.setup();
  render(<App />);
  await user.selectOptions(await screen.findByLabelText('Ausgewähltes Bauprojekt'), 'synthetic-project-a');
  await user.selectOptions(screen.getByLabelText('Ausgewählte Kamera'), 'synthetic-camera-a-1');
  await user.click(screen.getByRole('link', { name: /Bautagebuch/ }));
  await screen.findByRole('button', { name: /Kranturm erstmals sichtbar/ });
  return user;
}

it('renders generated event, daily counts, real evidence URL and optional exact time', async () => {
  const user = await openDiary();
  expect(screen.getByText('Synthetische Analyse')).toBeVisible();
  await user.click(screen.getByRole('button', { name: /Kranturm erstmals sichtbar/ }));
  const details = screen.getByRole('region', { name: 'Ereignisdetails' });
  expect(details).toHaveTextContent('1. Januar 2030');
  expect(details).toHaveTextContent('4. Januar 2030');
  expect(details).toHaveTextContent('Nur Kalendertag');
  expect(details).not.toHaveTextContent('00:00');
  expect(within(details).getByRole('img')).toHaveAttribute('src', expect.stringContaining('/images/image-'));
  await user.click(within(details).getByRole('button', { name: 'Nächstes Bild' }));
  await user.click(within(details).getByRole('button', { name: 'Nächstes Bild' }));
  expect(details).toHaveTextContent('14:33:21');
  expect(screen.getByRole('table')).toHaveTextContent('Abwesenheitskandidat');
});

it('daily Gantt uses an uncertainty interval and no invented duration or Soll data', async () => {
  const user = await openDiary();
  await user.click(screen.getByRole('link', { name: /Terminplan/ }));
  const chart = await screen.findByRole('table', { name: 'Täglicher Ist-Terminplan' });
  expect(within(chart).getByRole('button', { name: /Unsicheres Erscheinungsintervall/ })).toHaveClass('interval');
  expect(chart.querySelector('.activity')).toBeNull();
  expect(chart.querySelector('.milestone')).toBeNull();
  expect(screen.getByText('Soll-Terminplan nicht verfügbar')).toBeVisible();
  expect(chart).toHaveTextContent('Keine Datumsinformation');
});

it('retains date filters, project and camera across language and theme changes', async () => {
  const user = await openDiary();
  fireEvent.change(screen.getByLabelText('Von'), { target: { value: '2030-01-02' } });
  await user.selectOptions(screen.getByLabelText('Sprache'), 'en');
  expect(screen.getByLabelText('From')).toHaveValue('2030-01-02');
  await user.click(screen.getByRole('button', { name: 'Switch to dark theme' }));
  expect(document.documentElement).toHaveAttribute('data-theme', 'dark');
  await user.click(screen.getByRole('link', { name: /Schedule/ }));
  expect(screen.getByLabelText('From')).toHaveValue('2030-01-02');
  expect(screen.getByLabelText('Selected camera')).toHaveValue('synthetic-camera-a-1');
  await user.selectOptions(screen.getByLabelText('Language'), 'tr');
  expect(screen.getByLabelText('Başlangıç')).toHaveValue('2030-01-02');
  expect(screen.getByText('Planlanan iş programı mevcut değil')).toBeVisible();
});

it('manual observations use the real persistence contract and remain manual', async () => {
  const user = await openDiary();
  const form = screen.getByRole('heading', { name: 'Manuelle Beobachtung erfassen' }).closest('form')!;
  await user.selectOptions(within(form).getByLabelText('Ereignistyp'), 'WALLS_VISIBLE');
  await user.type(within(form).getByLabelText('Beobachtungsbeschreibung'), 'Synthetic wall observation');
  await user.type(within(form).getByLabelText('Prüferreferenz'), 'synthetic-reviewer');
  await user.type(within(form).getByLabelText('Begründung'), 'Synthetic independent inspection');
  await user.click(within(form).getByRole('button', { name: 'Speichern' }));
  await screen.findByText('Änderung gespeichert.');
  expect(current.events.at(-1)?.origin).toBe('manual');
  expect(screen.getByRole('button', { name: /Neue Wände sichtbar/ })).toHaveTextContent('Manuell erfasst');
  expect(current.events.at(-1)?.confirmed_day).toBeNull();
  await user.click(screen.getByRole('button', { name: /Kranturm erstmals sichtbar/ }));
  const review = screen.getByRole('heading', { name: 'Ereignis prüfen' }).closest('form')!;
  fireEvent.change(within(review).getByLabelText('Manuell bestätigter Tag'), { target: { value: '2030-01-04' } });
  await user.type(within(review).getByLabelText('Prüferreferenz'), 'synthetic-reviewer');
  await user.type(within(review).getByLabelText('Begründung'), 'Synthetic explicit visual verification');
  await user.click(within(review).getByRole('button', { name: 'Speichern' }));
  await screen.findByText('Änderung gespeichert.');
  expect(current.events[0].interval_start).toBe('2030-01-01');
  expect(current.events[0].history).toHaveLength(2);
  await user.click(screen.getByRole('link', { name: /Terminplan/ }));
  expect(await screen.findByRole('button', { name: /Bestätigter Tag/ })).toHaveClass('milestone');
});

it('ignores a late review response after changing project scope', async () => {
  const user = await openDiary();
  await user.click(screen.getByRole('button', { name: /Kranturm erstmals sichtbar/ }));
  const review = screen.getByRole('heading', { name: 'Ereignis prüfen' }).closest('form')!;
  await user.type(within(review).getByLabelText('Prüferreferenz'), 'reviewer');
  await user.type(within(review).getByLabelText('Begründung'), 'Synthetic review');
  let resolveResponse!: (response: Response) => void;
  const delayed = new Promise<Response>(resolve => { resolveResponse = resolve; });
  const previous = vi.mocked(fetch).getMockImplementation()!;
  vi.mocked(fetch).mockImplementation((path, options) => options?.method === 'POST' ? delayed : previous(path, options));
  await user.click(within(review).getByRole('button', { name: 'Speichern' }));
  await user.selectOptions(screen.getByLabelText('Ausgewähltes Bauprojekt'), 'synthetic-project-b');
  resolveResponse(Response.json(generated));
  expect(await screen.findByText(/Projekt und Kamera auswählen/)).toBeVisible();
  expect(screen.queryByRole('region', { name: 'Ereignisdetails' })).not.toBeInTheDocument();
});

it('scope prompt, unavailable results and empty filters stay explicit', async () => {
  const user = userEvent.setup(); render(<App />);
  await user.click(screen.getByRole('link', { name: /Bautagebuch/ }));
  expect(screen.getByText(/Projekt und Kamera auswählen/)).toBeVisible();
  await user.selectOptions(await screen.findByLabelText('Ausgewähltes Bauprojekt'), 'synthetic-project-a');
  await user.selectOptions(screen.getByLabelText('Ausgewählte Kamera'), 'synthetic-camera-a-1');
  await screen.findByRole('button', { name: /Kranturm erstmals sichtbar/ });
  await user.selectOptions(screen.getAllByLabelText('Ereignistyp')[0], 'EXCAVATION_VISIBLE');
  expect(screen.getByText('Keine passenden Ereignisse.')).toBeVisible();
});

it.each([503, 422])('handles unavailable or malformed persisted data (%i)', async status => {
  vi.mocked(fetch).mockImplementation(async (path) => path === '/api/v1/demo/catalog' ? Response.json(demoCatalog) : new Response('', { status }));
  const user = userEvent.setup(); render(<App />);
  await user.selectOptions(await screen.findByLabelText('Ausgewähltes Bauprojekt'), 'synthetic-project-a');
  await user.selectOptions(screen.getByLabelText('Ausgewählte Kamera'), 'synthetic-camera-a-1');
  await user.click(screen.getByRole('link', { name: /Bautagebuch/ }));
  expect(await screen.findByText(status === 503 ? 'Keine lokalen Analyseergebnisse angebunden.' : /Analyse konnte nicht gelesen/)).toBeVisible();
});

it('milestone and activity contracts require explicit supplied bounds', () => {
  const event = generated.events[0];
  expect(timelineMark(event).kind).toBe('interval');
  expect(timelineMark({ ...event, confirmed_day: '2030-01-04' }).kind).toBe('milestone');
  expect(timelineMark({ ...event, activity_start: '2030-01-01', activity_end: '2030-01-04', origin: 'manual' } as ConstructionEvent).kind).toBe('activity');
  expect(timelineMark({ ...event, interval_start: null, interval_end: null }).start).toBeNull();
});

it.each([['2021-01-01', 2020, 53], ['2021-01-04', 2021, 1]] as const)('uses calendar week-year boundaries for %s', (day, year, week) => {
  expect(isoWeek(day)).toEqual({ year, week });
});

it('keeps valid calendar-edge navigation bounded without crashing the daily chart', () => {
  expect(addDays('0001-01-01', -1)).toBe('0001-01-01');
  render(<LocaleProvider><DailyGantt events={[]} daily={[]} start="9999-12-31" end="9999-12-31" scale="day" selected="" onSelect={() => {}} onNavigate={() => {}} /></LocaleProvider>);
  expect(screen.getByRole('columnheader', { name: '31. Dezember 9999' })).toBeVisible();
});
