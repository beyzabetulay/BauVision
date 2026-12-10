/** FR-EVT-009: actual engine → persisted results → HTTP → React DOM. No browser claim. */
import { spawn, type ChildProcess } from 'node:child_process';
import { mkdirSync, mkdtempSync } from 'node:fs';
import { createServer } from 'node:net';
import { resolve } from 'node:path';
import { once } from 'node:events';
import { fireEvent, render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterAll, beforeAll, expect, it, vi } from 'vitest';
import App from '../src/App';

const root = resolve(process.cwd(), '..');
const realFetch = globalThis.fetch;
let server: ChildProcess;
let origin: string;

beforeAll(async () => {
  mkdirSync(`${root}/.build-tmp`, { recursive: true });
  const output = `${mkdtempSync(`${root}/.build-tmp/http-ui-`)}/demo`;
  const reservation = createServer();
  reservation.listen(0, '127.0.0.1');
  await once(reservation, 'listening');
  const address = reservation.address();
  if (!address || typeof address === 'string') throw new Error('Loopback reservation failed');
  const port = address.port;
  await new Promise<void>(resolve => reservation.close(() => resolve()));
  origin = `http://127.0.0.1:${port}`;
  const python = `${root}/.venv/${process.platform === 'win32' ? 'Scripts/python.exe' : 'bin/python'}`;
  server = spawn(python, ['-m', 'backend.tests.serve_e2e', '--output', output, '--port', String(port)], {
    cwd: root, env: { ...process.env, PYTHONPATH: `${root}/src`, BAUFORTSCHRITT_ENV: 'test', BAUFORTSCHRITT_LOCAL_CONFIG: '' }, stdio: 'ignore',
  });
  const deadline = Date.now() + 10_000;
  while (Date.now() < deadline) {
    if (server.exitCode !== null) throw new Error('Synthetic HTTP server exited');
    try { if ((await realFetch(`${origin}/api/v1/health`)).ok) return; } catch { /* bounded startup */ }
    await new Promise(resolve => setTimeout(resolve, 40));
  }
  throw new Error('Synthetic HTTP startup timeout');
}, 15_000);

afterAll(async () => {
  if (server?.exitCode === null) {
    server.kill('SIGTERM');
    await Promise.race([once(server, 'exit'), new Promise(resolve => setTimeout(resolve, 5000))]);
    if (server.exitCode === null) server.kill('SIGKILL');
  }
});

it('renders generated events from the live API, reads evidence and persists a reviewed milestone', async () => {
  // Only adapt jsdom's relative URL base; every request reaches the real backend.
  vi.stubGlobal('fetch', (path: string, options?: RequestInit) => realFetch(new URL(path, origin), options));
  const user = userEvent.setup(); render(<App />);
  await user.selectOptions(await screen.findByLabelText('Ausgewähltes Bauprojekt'), 'synthetic-project-a');
  await user.selectOptions(screen.getByLabelText('Ausgewählte Kamera'), 'synthetic-camera-a-1');
  await user.click(screen.getByRole('link', { name: /Bautagebuch/ }));
  await user.click(await screen.findByRole('button', { name: /Kranturm erstmals sichtbar/ }));
  const details = screen.getByRole('region', { name: 'Ereignisdetails' });
  expect(details).toHaveTextContent('Nur Kalendertag');
  expect(details).not.toHaveTextContent('00:00');
  const evidenceUrl = within(details).getByRole('img').getAttribute('src')!;
  const evidence = await realFetch(new URL(evidenceUrl, origin));
  expect(evidence.status).toBe(200);
  expect(evidence.headers.get('content-type')).toBe('image/png');
  await user.click(screen.getByRole('link', { name: /Terminplan/ }));
  expect(screen.getByRole('button', { name: /Unsicheres Erscheinungsintervall/ })).toHaveClass('interval');
  const form = screen.getByRole('heading', { name: 'Ereignis prüfen' }).closest('form')!;
  fireEvent.change(within(form).getByLabelText('Manuell bestätigter Tag'), { target: { value: '2030-01-04' } });
  await user.type(within(form).getByLabelText('Prüferreferenz'), 'synthetic-http-review');
  await user.type(within(form).getByLabelText('Begründung'), 'Synthetic live HTTP inspection');
  await user.click(within(form).getByRole('button', { name: 'Speichern' }));
  await screen.findByText('Änderung gespeichert.');
  expect(screen.getByRole('button', { name: /Bestätigter Tag/ })).toHaveClass('milestone');
  const base = `${origin}/api/v1/events/projects/synthetic-project-a/cameras/synthetic-camera-a-1/runs/synthetic-demo`;
  const persisted = await (await realFetch(base)).json();
  expect(persisted.revision).toBe(1);
  expect(persisted.events[0].interval_start).toBe('2030-01-01');
  expect(persisted.events[0].history).toHaveLength(2);
}, 15_000);
