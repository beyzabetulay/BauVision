import { useState } from 'react';
import { LanguageControl } from './components/LanguageControl';
import { WorkspaceSelector } from './components/WorkspaceSelector';
import { useDemoCatalog } from './hooks/useDemoCatalog';
import { useRoute } from './hooks/useRoute';
import { AppShell } from './layouts/AppShell';
import { LocaleProvider, useLocale } from './locales';
import { Dashboard } from './pages/Dashboard';
import { PlannedPage } from './pages/PlannedPage';

function Workspace() {
  const { t } = useLocale();
  const route = useRoute();
  const { state, retry } = useDemoCatalog();
  const [projectId, setProjectId] = useState('');
  const [cameraId, setCameraId] = useState('');
  return <AppShell route={route} connection={state.status}>
    {state.status === 'loading' && <p role="status" className="panel state-panel">{t.common.loading}</p>}
    {state.status === 'error' && <div role="alert" className="panel state-panel error-panel"><p>{t.common.error}</p><button onClick={retry}>{t.common.retry}</button></div>}
    {state.status === 'ready' && (state.catalog.projects.length ? <WorkspaceSelector projects={state.catalog.projects} projectId={projectId} cameraId={cameraId} onProjectChange={id => { setProjectId(id); setCameraId(''); }} onCameraChange={setCameraId} /> : <p className="panel state-panel">{t.common.empty}</p>)}
    {route === 'dashboard' ? <Dashboard /> : route === 'settings' ? <section className="panel settings-panel"><LanguageControl id="settings-language" /><p>{t.common.languageHint}</p><hr /><span className="tag">{t.common.planned}</span><p>{t.common.plannedDetail}</p></section> : route ? <PlannedPage route={route} /> : <section className="panel state-panel"><a href="#/dashboard">{t.app.back}</a></section>}
  </AppShell>;
}

export default function App() {
  return <LocaleProvider><Workspace /></LocaleProvider>;
}
