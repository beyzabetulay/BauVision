import type { DemoCamera, DemoCatalog, DemoProject } from '../types/application';

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null;
}
function isCamera(value: unknown): value is DemoCamera {
  return isRecord(value) && typeof value.id === 'string'
    && (value.label_key === 'cameraOne' || value.label_key === 'cameraTwo')
    && typeof value.timezone === 'string';
}
function isProject(value: unknown): value is DemoProject {
  return isRecord(value) && typeof value.id === 'string'
    && (value.label_key === 'projectOne' || value.label_key === 'projectTwo')
    && Array.isArray(value.cameras) && value.cameras.every(isCamera);
}

export async function fetchDemoCatalog(signal: AbortSignal): Promise<DemoCatalog> {
  // Same-origin local REST only. Vite proxies /api during development.
  const response = await fetch('/api/v1/demo/catalog', { signal, headers: { Accept: 'application/json' } });
  if (!response.ok) throw new Error('Demo catalog request failed');
  const value: unknown = await response.json();
  if (!isRecord(value) || (value.mode !== 'synthetic-demo' && value.mode !== 'local-operator') || !Array.isArray(value.projects)
      || !value.projects.every(isProject)) throw new Error('Invalid demo catalog');
  const projects = value.projects as DemoProject[];
  const projectIds = projects.map(project => project.id);
  if (new Set(projectIds).size !== projectIds.length || projects.some(project =>
    new Set(project.cameras.map(camera => camera.id)).size !== project.cameras.length)) {
    throw new Error('Duplicate demo identifiers');
  }
  return { mode: value.mode, projects };
}
