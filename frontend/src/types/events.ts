export interface ObservationTime {
  day: string | null; hour: number | null; exact_timestamp?: string | null;
  timezone: string; precision: 'day' | 'hour' | 'exact' | 'unknown'; hour_resolution?: string;
}
export interface EventObservation {
  observation_id: string; processed: boolean; state: 'PRESENT' | 'ABSENT' | 'UNKNOWN';
  time: ObservationTime; reasons: string[]; features: Record<string, unknown>;
  image: { image_id: string; frame_id: string; image_sha256: string | null; pts: number | null; time_base_num: number | null; time_base_den: number | null };
}
export interface ConstructionEvent {
  event_id: string; event_type: string; origin: 'automatic' | 'manual';
  project_id: string; camera_id: string; interval_start: string | null; interval_end: string | null;
  first_observed: ObservationTime | null; last_known_absent: ObservationTime | null;
  confirmed_day: string | null; verification_status: string; evidence_images: string[];
  supporting_observations: string[]; unknown_observations: string[]; independent_support: number;
  reasons: string[]; limitations: string[]; history: Record<string, unknown>[];
  description: string | null; detector_id: string | null; detector_version: string | null;
  activity_start: string | null; activity_end: string | null;
}
export interface DailySummary {
  day: string; summary: string; available_count: number; processed_count: number;
  present_count: number; absent_count: number; unknown_count: number; unprocessed_count: number;
  image_ids: string[]; expected: boolean;
}
export interface RunSummary {
  run_id: string; project_id: string; camera_id: string; state: string; synthetic: boolean; timezone: string;
  revision: number; metrics: Record<string, number | null | Record<string, number>>;
}
export interface EventRun extends RunSummary {
  events: ConstructionEvent[]; daily: DailySummary[]; observations: EventObservation[];
  unresolved_observations: string[]; detector: { configuration_sha256: string; detector_id: string; detector_version: string; parameters: Record<string, unknown> };
}
export interface EventSelection {
  runId: string; start: string; end: string; eventType: string; status: string; selectedId: string; scale: 'day' | 'week';
}
export const initialEventSelection: EventSelection = { runId: '', start: '', end: '', eventType: '', status: '', selectedId: '', scale: 'day' };
