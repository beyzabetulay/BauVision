import { act, render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, expect, it, vi } from 'vitest';
import App from '../src/App';
import { dictionaries } from '../src/locales';
import { createFormatters, isCalendarDate } from '../src/locales/format';
import { demoCatalog } from './fixtures';

beforeEach(() => {
  vi.stubGlobal('fetch', vi.fn().mockImplementation(() => Promise.resolve(Response.json(demoCatalog))));
});

function mockSystemTheme(dark: boolean) {
  const listeners = new Set<() => void>();
  const query = {
    matches: dark,
    addEventListener: vi.fn((_event: string, listener: () => void) => listeners.add(listener)),
    removeEventListener: vi.fn((_event: string, listener: () => void) => listeners.delete(listener)),
  };
  vi.stubGlobal('matchMedia', vi.fn(() => query as unknown as MediaQueryList));
  return {
    listeners,
    change(value: boolean) {
      query.matches = value;
      listeners.forEach(listener => listener());
    },
  };
}

function leaves(value: object, prefix = ''): [string, string][] {
  return Object.entries(value).flatMap(([key, child]) => {
    const path = `${prefix}${key}`;
    return typeof child === 'string' ? [[path, child] as [string, string]] : leaves(child, `${path}.`);
  });
}

it('keeps German and light as new-user defaults even when the OS is dark', async () => {
  mockSystemTheme(true);
  render(<App />);
  expect(document.documentElement.lang).toBe('de');
  expect(document.documentElement.dataset.theme).toBe('light');
  expect(screen.getByRole('combobox', { name: 'Sprache' })).toHaveValue('de');
  expect(localStorage.getItem('baufortschritt.theme')).toBe('light');
  await screen.findByLabelText('Ausgewähltes Bauprojekt');
});

it('has identical nonempty translation leaves in German, English and Turkish', () => {
  const reference = leaves(dictionaries.de).map(([key]) => key).sort();
  expect(Object.keys(dictionaries)).toEqual(['de', 'en', 'tr']);
  for (const dictionary of Object.values(dictionaries)) {
    const entries = leaves(dictionary);
    expect(entries.map(([key]) => key).sort()).toEqual(reference);
    expect(entries.every(([, value]) => value.trim().length > 0)).toBe(true);
  }
});

it.each([
  ['de', 'Dunkles Design aktivieren', 'Helles Design aktivieren'],
  ['en', 'Switch to dark theme', 'Switch to light theme'],
  ['tr', 'Koyu temayı etkinleştir', 'Açık temayı etkinleştir'],
])('provides an icon-only toggle with localized name and tooltip in %s', async (locale, darkLabel, lightLabel) => {
  localStorage.setItem('baufortschritt.locale', locale);
  const user = userEvent.setup();
  render(<App />);
  const button = screen.getByRole('button', { name: darkLabel });
  expect(button).toHaveAttribute('title', darkLabel);
  expect(button.textContent).toBe('');
  expect(button.querySelector('svg')).toHaveAttribute('data-icon', 'moon');
  expect(button.querySelector('svg')).toHaveAttribute('aria-hidden', 'true');
  button.focus();
  await user.keyboard('{Enter}');
  expect(screen.getByRole('button', { name: lightLabel })).toHaveAttribute('title', lightLabel);
  expect(button.querySelector('svg')).toHaveAttribute('data-icon', 'sun');
  expect(localStorage.getItem('baufortschritt.theme')).toBe('dark');
});

it.each([
  ['de', '8. Mai 2026', '1.234,5'],
  ['en', 'May 8, 2026', '1,234.5'],
  ['tr', '8 Mayıs 2026', '1.234,5'],
])('formats civil dates, 24-hour capture slots and numbers for %s', (locale, date, number) => {
  const format = createFormatters(locale);
  expect(format.formatCalendarDate('2026-05-08')).toBe(date);
  expect(format.formatHour(0)).toBe('00:00');
  expect(format.formatHour(12)).toBe('12:00');
  expect(format.formatNumber(1234.5)).toBe(number);
});

it('rejects invalid calendar values instead of rolling them into another day', () => {
  const format = createFormatters('de');
  for (const value of ['2026-02-29', '2026-02-30', '0000-01-01', '2026-13-01', '2026-5-8', '']) {
    expect(isCalendarDate(value)).toBe(false);
    expect(() => format.formatCalendarDate(value)).toThrow(RangeError);
  }
  expect(isCalendarDate('2028-02-29')).toBe(true);
  expect(isCalendarDate('0001-01-01')).toBe(true);
  expect(() => format.formatHour(24)).toThrow(RangeError);
});

it('switches all three languages and restores English after remount', async () => {
  const user = userEvent.setup();
  const first = render(<App />);
  await screen.findByLabelText('Ausgewähltes Bauprojekt');
  for (const [locale, label] of [['en', 'Language'], ['tr', 'Dil'], ['de', 'Sprache'], ['en', 'Language']]) {
    await user.selectOptions(within(screen.getByRole('banner')).getByRole('combobox'), locale);
    expect(document.documentElement.lang).toBe(locale);
    expect(screen.getByLabelText(label)).toHaveValue(locale);
    expect(localStorage.getItem('baufortschritt.locale')).toBe(locale);
  }
  expect(screen.getByRole('navigation', { name: 'Main navigation' })).toBeVisible();
  expect(screen.getByText('Local API connected')).toBeVisible();
  first.unmount();
  render(<App />);
  expect(screen.getByLabelText('Language')).toHaveValue('en');
  await screen.findByLabelText('Selected construction project');
});

it('synchronizes header and Settings preferences and supports keyboard toggling', async () => {
  const user = userEvent.setup();
  render(<App />);
  await screen.findByLabelText('Ausgewähltes Bauprojekt');
  await user.click(screen.getByRole('link', { name: /Einstellungen/ }));
  const settings = within(screen.getByRole('main'));
  const header = within(screen.getByRole('banner'));
  await user.selectOptions(settings.getByLabelText('Sprache'), 'en');
  expect(header.getByLabelText('Language')).toHaveValue('en');
  await user.selectOptions(header.getByLabelText('Language'), 'tr');
  expect(settings.getByLabelText('Dil')).toHaveValue('tr');
  await user.selectOptions(settings.getByLabelText('Görünüm'), 'dark');
  expect(document.documentElement.dataset.theme).toBe('dark');
  expect(localStorage.getItem('baufortschritt.theme')).toBe('dark');
  const toggle = header.getByRole('button', { name: 'Açık temayı etkinleştir' });
  toggle.focus();
  await user.keyboard('{Enter}');
  expect(settings.getByLabelText('Görünüm')).toHaveValue('light');
  expect(document.documentElement.dataset.theme).toBe('light');
});

it('persists dark theme and tolerates corrupt saved preferences', async () => {
  const user = userEvent.setup();
  const first = render(<App />);
  await user.click(screen.getByRole('button', { name: 'Dunkles Design aktivieren' }));
  first.unmount();
  const second = render(<App />);
  expect(document.documentElement.dataset.theme).toBe('dark');
  await screen.findByLabelText('Ausgewähltes Bauprojekt');
  second.unmount();
  localStorage.setItem('baufortschritt.theme', 'corrupt');
  render(<App />);
  expect(document.documentElement.dataset.theme).toBe('light');
  await screen.findByLabelText('Ausgewähltes Bauprojekt');
});

it('follows OS updates only in System mode and removes the listener', async () => {
  const system = mockSystemTheme(true);
  const user = userEvent.setup();
  const view = render(<App />);
  await user.click(screen.getByRole('link', { name: /Einstellungen/ }));
  const theme = screen.getByLabelText('Darstellung');
  await user.selectOptions(theme, 'system');
  expect(document.documentElement.dataset.theme).toBe('dark');
  expect(localStorage.getItem('baufortschritt.theme')).toBe('system');
  expect(system.listeners.size).toBe(1);
  act(() => system.change(false));
  expect(document.documentElement.dataset.theme).toBe('light');
  act(() => system.change(true));
  expect(document.documentElement.dataset.theme).toBe('dark');
  await user.click(screen.getByRole('button', { name: 'Helles Design aktivieren' }));
  expect(theme).toHaveValue('light');
  expect(system.listeners.size).toBe(0);
  act(() => system.change(false));
  act(() => system.change(true));
  expect(document.documentElement.dataset.theme).toBe('light');
  await user.selectOptions(theme, 'system');
  view.unmount();
  expect(system.listeners.size).toBe(0);
});

it('restores System preference against current OS state and handles unavailable matchMedia', async () => {
  localStorage.setItem('baufortschritt.theme', 'system');
  mockSystemTheme(true);
  const first = render(<App />);
  expect(document.documentElement.dataset.theme).toBe('dark');
  await screen.findByLabelText('Ausgewähltes Bauprojekt');
  first.unmount();
  vi.stubGlobal('matchMedia', undefined);
  render(<App />);
  expect(document.documentElement.dataset.theme).toBe('light');
  expect(localStorage.getItem('baufortschritt.theme')).toBe('system');
  await screen.findByLabelText('Ausgewähltes Bauprojekt');
});

it('keeps language and theme usable when browser storage fails', async () => {
  vi.spyOn(Storage.prototype, 'setItem').mockImplementation(() => { throw new Error('blocked'); });
  const user = userEvent.setup();
  render(<App />);
  await user.click(screen.getByRole('button', { name: 'Dunkles Design aktivieren' }));
  await user.selectOptions(screen.getByLabelText('Sprache'), 'en');
  expect(document.documentElement.dataset.theme).toBe('dark');
  expect(screen.getByText(/appearance preference could not be saved/)).toBeVisible();
  expect(screen.getByText(/language preference could not be saved/)).toBeVisible();
  await screen.findByLabelText('Selected construction project');
});
