import { useEffect, useRef, type ReactNode } from 'react';
import { LanguageControl } from '../components/LanguageControl';
import { ThemeToggle } from '../components/ThemeControl';
import { useTheme } from '../theme';
import { useLocale } from '../locales';
import { routeIds, type RouteId } from '../types/application';

export function AppShell({ route, connection, localOperator = false, children }: { route: RouteId | null; connection: 'loading' | 'error' | 'ready'; localOperator?: boolean; children: ReactNode }) {
  const { t, format, storageFailed } = useLocale();
  const { storageFailed: themeStorageFailed } = useTheme();
  const heading = useRef<HTMLHeadingElement>(null);
  const title = route ? t.nav[route] : t.app.notFound;
  useEffect(() => { heading.current?.focus(); }, [route]);
  useEffect(() => { document.title = `${title} · ${t.app.name}`; }, [title, t.app.name]);
  return <div className="app-shell">
    <a className="skip-link" href="#main-content" onClick={event => { event.preventDefault(); document.getElementById('main-content')?.focus(); }}>{t.app.skip}</a>
    <aside className="sidebar">
      <div className="brand"><span className="brand-symbol" aria-hidden="true">B</span><div><strong>{t.app.name}</strong><span>{t.app.subtitle}</span></div></div>
      <span className="nav-caption">{t.app.workspace}</span>
      <nav aria-label={t.app.navigation}>{routeIds.map((id, index) => <a key={id} href={`#/${id}`} aria-current={route === id ? 'page' : undefined}><span className="nav-number" aria-hidden="true">{String(index + 1).padStart(2, '0')}</span>{t.nav[id]}</a>)}</nav>
      <div className="sidebar-footer"><span className="tag">{localOperator ? t.events.private : t.app.demo}</span><p>{t.app.security}</p></div>
    </aside>
    <div className="workspace">
      <header className="topbar"><div><span className="eyebrow">{t.app.today}</span><p>{format.formatDateTime(new Date(), { dateStyle: 'long' })}</p></div><div className="header-controls"><LanguageControl id="header-language" /><ThemeToggle /></div></header>
      <main id="main-content" tabIndex={-1}>
        <div className="page-heading"><div><span className="eyebrow">{t.app.workspace}</span><h1 ref={heading} tabIndex={-1}>{title}</h1>{route && <p className="muted">{t.descriptions[route]}</p>}</div><span className={`connection ${connection}`} role="status">{connection === 'ready' ? t.common.connected : connection === 'error' ? t.common.offline : t.common.checking}</span></div>
        <div className="demo-notice"><strong>{localOperator ? t.events.private : t.app.demo}</strong><span>{localOperator ? t.events.localNotice : t.app.demoNotice}</span></div>
        {storageFailed && <p role="status">{t.common.storageHint}</p>}
        {themeStorageFailed && <p role="status">{t.appearance.storageHint}</p>}
        {children}
      </main>
    </div>
  </div>;
}
