import { useLocale } from '../locales';
import type { DemoProject } from '../types/application';

interface Props {
  projects: DemoProject[];
  projectId: string;
  cameraId: string;
  onProjectChange: (id: string) => void;
  onCameraChange: (id: string) => void;
}

export function WorkspaceSelector({ projects, projectId, cameraId, onProjectChange, onCameraChange }: Props) {
  const { t } = useLocale();
  const project = projects.find(item => item.id === projectId);
  const camera = project?.cameras.find(item => item.id === cameraId);
  const localOperator = projects.some(item => !!item.display_name);
  return <section className="panel selection-panel" aria-labelledby="selection-title">
    <div className="section-heading"><div><h2 id="selection-title">{t.dashboard.selection}</h2><p className="muted">{localOperator ? t.events.chooseScope : t.dashboard.selectionHint}</p></div><span className="tag">{localOperator ? t.events.private : t.common.synthetic}</span></div>
    <div className="selection-grid">
      <label>{t.common.project}<select value={projectId} onChange={event => onProjectChange(event.target.value)}><option value="">{t.common.chooseProject}</option>{projects.map(item => <option key={item.id} value={item.id}>{item.display_name ?? t.demoLabels[item.label_key]}</option>)}</select></label>
      <label>{t.common.camera}<select disabled={!project} value={cameraId} onChange={event => onCameraChange(event.target.value)}><option value="">{t.common.chooseCamera}</option>{project?.cameras.map(item => <option key={item.id} value={item.id}>{item.display_name ?? t.demoLabels[item.label_key]}</option>)}</select></label>
    </div>
    {camera && <p className="timezone">{t.common.timezone}: <strong>{camera.timezone}</strong></p>}
  </section>;
}
