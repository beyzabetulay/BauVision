import { fireEvent, render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, expect, it, vi } from 'vitest';
import App from '../src/App';
import { demoCatalog } from './fixtures';

beforeEach(() => {
  window.history.replaceState({}, '', '/#/comparison');
  vi.stubGlobal('fetch', vi.fn().mockImplementation(() => Promise.resolve(Response.json(demoCatalog))));
});

it('provides independent date/hour controls with noon defaults and honest image placeholders', async () => {
  const user = userEvent.setup();
  render(<App />);
  expect(screen.getByLabelText('Datum A')).toHaveValue('');
  expect(screen.getByLabelText('Datum A')).toHaveAttribute('lang', 'de');
  expect(screen.getByLabelText('Datum B')).toHaveValue('');
  expect(screen.getByLabelText('Aufnahmestunde A')).toHaveValue('12');
  expect(screen.getByLabelText('Aufnahmestunde B')).toHaveValue('12');
  expect(screen.getAllByRole('img')).toHaveLength(2);
  expect(screen.getByText(/Verfügbarer Datensatzzeitraum: unbekannt/)).toBeVisible();

  fireEvent.change(screen.getByLabelText('Datum A'), { target: { value: '2026-05-10' } });
  expect(screen.getByLabelText('Datum B')).toHaveValue('');
  fireEvent.change(screen.getByLabelText('Datum B'), { target: { value: '2026-05-08' } });
  await user.selectOptions(screen.getByLabelText('Aufnahmestunde A'), '7');
  expect(screen.getByLabelText('Aufnahmestunde B')).toHaveValue('12');
  await user.selectOptions(screen.getByLabelText('Aufnahmestunde B'), '19');
  expect(screen.getByLabelText('Datum A')).toHaveValue('2026-05-10');
  expect(screen.getByLabelText('Aufnahmestunde A')).toHaveValue('7');
  expect(screen.getByText('Kalendertage: 3')).toBeVisible();
  expect(screen.getByText('10. Mai 2026')).toBeVisible();
  expect(screen.getByText('8. Mai 2026')).toBeVisible();
  fireEvent.change(screen.getByLabelText('Datum A'), { target: { value: '' } });
  expect(screen.getByLabelText('Datum B')).toHaveValue('2026-05-08');
  expect(screen.queryByText('Kalendertage: 3')).not.toBeInTheDocument();
  expect(await screen.findByLabelText('Ausgewähltes Bauprojekt')).toBeVisible();
  expect(fetch).toHaveBeenCalledTimes(1); // Only the existing demo catalog, no image request.
});

it('preserves project, camera, date and hour across languages, themes and route changes', async () => {
  const user = userEvent.setup();
  render(<App />);
  await user.selectOptions(await screen.findByLabelText('Ausgewähltes Bauprojekt'), 'synthetic-project-a');
  await user.selectOptions(screen.getByLabelText('Ausgewählte Kamera'), 'synthetic-camera-a-2');
  fireEvent.change(screen.getByLabelText('Datum A'), { target: { value: '2026-05-08' } });
  fireEvent.change(screen.getByLabelText('Datum B'), { target: { value: '2026-06-02' } });
  await user.selectOptions(screen.getByLabelText('Aufnahmestunde A'), '9');
  await user.selectOptions(screen.getByLabelText('Aufnahmestunde B'), '17');
  await user.click(screen.getByRole('button', { name: 'Dunkles Design aktivieren' }));
  await user.selectOptions(within(screen.getByRole('banner')).getByRole('combobox'), 'en');
  expect(screen.getByLabelText('Selected construction project')).toHaveValue('synthetic-project-a');
  expect(screen.getByLabelText('Selected camera')).toHaveValue('synthetic-camera-a-2');
  expect(screen.getByLabelText('Date A')).toHaveValue('2026-05-08');
  expect(screen.getByLabelText('Date A')).toHaveAttribute('lang', 'en');
  expect(screen.getByLabelText('Date B')).toHaveValue('2026-06-02');
  expect(screen.getByLabelText('Capture hour A')).toHaveValue('9');
  expect(screen.getByLabelText('Capture hour B')).toHaveValue('17');
  expect(screen.getByText('May 8, 2026')).toBeVisible();
  expect(screen.getByText('June 2, 2026')).toBeVisible();
  expect(document.documentElement.dataset.theme).toBe('dark');
  await user.click(screen.getByRole('link', { name: /Settings/ }));
  await user.selectOptions(screen.getByLabelText('Appearance'), 'light');
  await user.selectOptions(within(screen.getByRole('main')).getByLabelText('Language'), 'tr');
  await user.click(screen.getByRole('link', { name: /Görüntü karşılaştırma/ }));
  expect(screen.getByLabelText('Tarih A')).toHaveValue('2026-05-08');
  expect(screen.getByLabelText('Tarih A')).toHaveAttribute('lang', 'tr');
  expect(screen.getByLabelText('Tarih B')).toHaveValue('2026-06-02');
  expect(screen.getByLabelText('Çekim saati A')).toHaveValue('9');
  expect(screen.getByLabelText('Çekim saati B')).toHaveValue('17');
  expect(screen.getByLabelText('Seçilen kamera')).toHaveValue('synthetic-camera-a-2');
  expect(document.documentElement.dataset.theme).toBe('light');
  expect(fetch).toHaveBeenCalledTimes(1);
});
