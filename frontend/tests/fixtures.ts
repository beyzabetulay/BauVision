import type { DemoCatalog } from '../src/types/application';

export const demoCatalog: DemoCatalog = {
  mode: 'synthetic-demo',
  projects: [
    { id: 'synthetic-project-a', label_key: 'projectOne', cameras: [
      { id: 'synthetic-camera-a-1', label_key: 'cameraOne', timezone: 'Europe/Berlin' },
      { id: 'synthetic-camera-a-2', label_key: 'cameraTwo', timezone: 'Europe/Berlin' },
    ] },
    { id: 'synthetic-project-b', label_key: 'projectTwo', cameras: [
      { id: 'synthetic-camera-b-1', label_key: 'cameraOne', timezone: 'Europe/Istanbul' },
    ] },
  ],
};
