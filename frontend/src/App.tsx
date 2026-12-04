import { useState } from 'react';
import { WorkspaceSelector } from './components/WorkspaceSelector';
import { useDemoCatalog } from './hooks/useDemoCatalog';
import { useRoute } from './hooks/useRoute';
import { AppShell } from './layouts/AppShell';
import { LocaleProvider, useLocale } from './locales';
import { Dashboard } from './pages/Dashboard';
import { PlannedPage } from './pages/PlannedPage';
import { Comparison } from './pages/Comparison';
import { Settings } from './pages/Settings';
import { ThemeProvider } from './theme';
import type { ComparisonSelection } from './types/application';

function Workspace() {
  const { t } = useLocale();
  const route = useRoute();
  const { state, retry } = useDemoCatalog();
  const [projectId, setProjectId] = useState('');
  const [cameraId, setCameraId] = useState('');
  const [comparison, setComparison] = useState<ComparisonSelection>({
    left: { date: '', hour: 12 }, right: { date: '', hour: 12 },
  });
  return <AppShell route={route} connection={state.status}>
    {state.status === 'loading' && <p role="status" className="panel state-panel">{t.common.loading}</p>}
    {state.status === 'error' && <div role="alert" className="panel state-panel error-panel"><p>{t.common.error}</p><button onClick={retry}>{t.common.retry}</button></div>}
    {state.status === 'ready' && (state.catalog.projects.length ? <WorkspaceSelector projects={state.catalog.projects} projectId={projectId} cameraId={cameraId} onProjectChange={id => { setProjectId(id); setCameraId(''); }} onCameraChange={setCameraId} /> : <p className="panel state-panel">{t.common.empty}</p>)}
    {route === 'dashboard' ? <Dashboard />
      : route === 'settings' ? <Settings />
      : route === 'comparison' ? <Comparison selection={comparison} onChange={(side, capture) => setComparison(previous => ({ ...previous, [side]: capture }))} />
      : route ? <PlannedPage />
      : <section className="panel state-panel"><a href="#/dashboard">{t.app.back}</a></section>}
  </AppShell>;
}

export default function App() {
  return <LocaleProvider><ThemeProvider><Workspace /></ThemeProvider></LocaleProvider>;
}
