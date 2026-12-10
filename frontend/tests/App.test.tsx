import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import App from '../src/App';
import { demoCatalog } from './fixtures';

beforeEach(() => {
  vi.stubGlobal('fetch', vi.fn().mockImplementation(() => Promise.resolve(Response.json(demoCatalog))));
});

describe('application shell — FR-APP-001/005 and FE-NAV-001/002', () => {
  it('navigates all twelve pages and labels future capabilities', async () => {
    const user = userEvent.setup();
    render(<App />);
    await screen.findByRole('combobox', { name: 'Ausgewähltes Bauprojekt' });
    const navigation = screen.getByRole('navigation', { name: 'Hauptnavigation' });
    expect(navigation.querySelectorAll('a')).toHaveLength(12);
    for (const link of navigation.querySelectorAll('a')) {
      const name = link.textContent?.slice(2);
      await user.click(link);
      await waitFor(() => expect(link).toHaveAttribute('aria-current', 'page'));
      expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent(name ?? '');
    }
    await user.click(screen.getByRole('link', { name: /Bildvergleich/ }));
    expect(await screen.findByLabelText('Datum A')).toBeVisible();
    expect(screen.getByLabelText('Aufnahmestunde A')).toHaveValue('12');
    expect(screen.getByRole('img', { name: 'Leerer Bildplatzhalter A' })).toBeVisible();
    expect(screen.getByText(/Standardreferenz: 12:00/)).toBeVisible();
    expect(screen.queryByText(/\d+\s*%/)).not.toBeInTheDocument();
  });

  it('preserves selected scope and route across language changes and navigation', async () => {
    const user = userEvent.setup();
    render(<App />);
    const project = await screen.findByRole('combobox', { name: 'Ausgewähltes Bauprojekt' });
    const camera = screen.getByRole('combobox', { name: 'Ausgewählte Kamera' });
    expect(camera).toBeDisabled();
    await user.selectOptions(project, 'synthetic-project-a');
    await user.selectOptions(camera, 'synthetic-camera-a-2');
    await user.click(screen.getByRole('link', { name: /Bildvergleich/ }));
    await screen.findByRole('heading', { level: 1, name: 'Bildvergleich' });
    await user.selectOptions(screen.getByRole('combobox', { name: 'Sprache' }), 'tr');
    expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent('Görüntü karşılaştırma');
    expect(screen.getByRole('combobox', { name: 'Seçilen inşaat projesi' })).toHaveValue('synthetic-project-a');
    expect(screen.getByRole('combobox', { name: 'Seçilen kamera' })).toHaveValue('synthetic-camera-a-2');
    expect(document.documentElement.lang).toBe('tr');
    expect(localStorage.getItem('baufortschritt.locale')).toBe('tr');
    expect(fetch).toHaveBeenCalledTimes(1);
    await user.click(screen.getByRole('link', { name: /Pano/ }));
    await screen.findByRole('heading', { level: 1, name: 'Pano' });
    expect(camera).toHaveValue('synthetic-camera-a-2');
    await user.selectOptions(project, 'synthetic-project-b');
    expect(camera).toHaveValue('');
    expect(screen.queryByRole('option', { name: 'Örnek kamera 2' })).not.toBeInTheDocument();
  });

  it('restores a valid stored locale and ignores unsupported saved locales', async () => {
    localStorage.setItem('baufortschritt.locale', 'tr');
    const first = render(<App />);
    expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent('Pano');
    await screen.findByRole('combobox', { name: 'Seçilen kamera' });
    first.unmount();
    localStorage.setItem('baufortschritt.locale', 'unsupported');
    render(<App />);
    expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent('Dashboard');
    await screen.findByRole('combobox', { name: 'Ausgewählte Kamera' });
  });

  it('shows recoverable API failure without fabricating a catalog', async () => {
    vi.mocked(fetch).mockRejectedValueOnce(new Error('synthetic internal details'));
    const user = userEvent.setup();
    render(<App />);
    expect(await screen.findByRole('alert')).toHaveTextContent('Die lokale API');
    expect(screen.queryByText('synthetic internal details')).not.toBeInTheDocument();
    expect(screen.queryByRole('combobox', { name: 'Ausgewähltes Bauprojekt' })).not.toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'Erneut versuchen' }));
    expect(await screen.findByRole('combobox', { name: 'Ausgewähltes Bauprojekt' })).toBeVisible();
  });

  it('distinguishes empty catalogs from loading and errors', async () => {
    vi.mocked(fetch).mockResolvedValue(Response.json({ mode: 'synthetic-demo', projects: [] }));
    render(<App />);
    expect(await screen.findByText('Keine Beispielprojekte verfügbar.')).toBeVisible();
    expect(screen.queryByRole('alert')).not.toBeInTheDocument();
  });

  it('supports skip navigation without changing the route', async () => {
    const user = userEvent.setup();
    render(<App />);
    await screen.findByRole('combobox', { name: 'Ausgewähltes Bauprojekt' });
    await user.click(screen.getByRole('link', { name: 'Zum Inhalt' }));
    expect(screen.getByRole('main')).toHaveFocus();
    expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent('Dashboard');
  });

  it('handles unknown routes and browser history changes', async () => {
    window.history.replaceState({}, '', '/#/unknown');
    render(<App />);
    expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent('Seite nicht gefunden');
    window.history.replaceState({}, '', '/#/archive');
    fireEvent(window, new HashChangeEvent('hashchange'));
    expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent('Bildarchiv');
    await screen.findByRole('combobox', { name: 'Ausgewählte Kamera' });
  });

  it('continues switching language when preference storage is blocked', async () => {
    vi.spyOn(Storage.prototype, 'setItem').mockImplementation(() => { throw new Error('blocked'); });
    const user = userEvent.setup();
    render(<App />);
    await user.selectOptions(screen.getByRole('combobox', { name: 'Sprache' }), 'tr');
    expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent('Pano');
    expect(screen.getByText(/Dil tercihi kaydedilemedi/)).toBeVisible();
    await screen.findByRole('combobox', { name: 'Seçilen kamera' });
  });
});
