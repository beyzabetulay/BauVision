export const routeIds = ['dashboard', 'projects', 'cameras', 'import', 'processing', 'archive', 'comparison', 'quality', 'schedule', 'reports', 'settings'] as const;
export type RouteId = typeof routeIds[number];

export type ComparisonSide = 'left' | 'right';
export interface CaptureSelection {
  date: string;
  hour: number;
}
export type ComparisonSelection = Record<ComparisonSide, CaptureSelection>;

export interface DemoCamera {
  id: string;
  label_key: 'cameraOne' | 'cameraTwo';
  timezone: string;
}
export interface DemoProject {
  id: string;
  label_key: 'projectOne' | 'projectTwo';
  cameras: DemoCamera[];
}
export interface DemoCatalog {
  mode: 'synthetic-demo';
  projects: DemoProject[];
}
