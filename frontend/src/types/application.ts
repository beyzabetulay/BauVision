export const routeIds = ['dashboard', 'projects', 'cameras', 'import', 'processing', 'archive', 'comparison', 'quality', 'schedule', 'journal', 'reports', 'settings'] as const;
export type RouteId = typeof routeIds[number];

export type ComparisonSide = 'left' | 'right';
export interface CaptureSelection {
  date: string;
  hour: number;
}
export type ComparisonSelection = Record<ComparisonSide, CaptureSelection>;

export interface DemoCamera {
  display_name?: string | null;
  id: string;
  label_key: 'cameraOne' | 'cameraTwo';
  timezone: string;
}
export interface DemoProject {
  display_name?: string | null;
  id: string;
  label_key: 'projectOne' | 'projectTwo';
  cameras: DemoCamera[];
}
export interface DemoCatalog {
  mode: 'synthetic-demo' | 'local-operator';
  projects: DemoProject[];
}
