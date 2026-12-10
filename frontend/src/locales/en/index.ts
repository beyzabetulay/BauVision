import { eventMessages } from '../events';
import type de from '../de';

const en: typeof de = {
  events: eventMessages.en,
  app: { name: 'Baufortschritt', subtitle: 'Project workspace', workspace: 'Workspace', navigation: 'Main navigation', language: 'Language', skip: 'Skip to content', today: 'Today', demo: 'Demo environment', demoNotice: 'Synthetic project selection. Connected synthetic analyses are available in the construction diary.', security: 'Local development · Sign-in is not available yet', notFound: 'Page not found', back: 'Back to dashboard' },
  nav: { journal: 'Construction diary', dashboard: 'Dashboard', projects: 'Projects', cameras: 'Cameras', import: 'Data import', processing: 'Processing', archive: 'Image archive', comparison: 'Image comparison', quality: 'Data quality', schedule: 'Schedule', reports: 'Reports', settings: 'Settings' },
  descriptions: {
    journal: 'Review camera observations and evidence-linked construction events.',
    dashboard: 'Projects at a glance. Reliable data comes first.',
    projects: 'Manage construction projects and select your workspace.',
    cameras: 'Manage cameras and their configuration profiles.',
    import: 'Import videos and image archives with traceable provenance.',
    processing: 'Track processing jobs, progress, errors and cancellation.',
    archive: 'Browse stored, verified images by date and capture hour.',
    comparison: 'Compare two independent calendar dates and capture-hour selections.',
    quality: 'Review missing images and ambiguous timestamps.',
    schedule: 'Compare planned dates with evidence-backed observations.',
    reports: 'Create traceable reports and approved exports.',
    settings: 'Choose your language and appearance preferences.',
  },
  common: { planned: 'Planned', unavailable: 'Not available yet', plannedDetail: 'This business function is planned. This foundation does not process data or generate results.', loading: 'Loading example selections …', error: 'The local API is unavailable or returned invalid data.', retry: 'Try again', empty: 'No example projects available.', chooseProject: 'Select a project', chooseCamera: 'Select a camera', project: 'Selected construction project', camera: 'Selected camera', noProject: 'No project selected', noCamera: 'No camera selected', timezone: 'Camera time zone', connected: 'Local API connected', offline: 'Local API unavailable', checking: 'Checking connection', synthetic: 'Synthetic selection', noData: 'No data available', notEvaluated: 'Not evaluated', noJobs: 'Processing is not implemented', languageHint: 'Your language preference is stored on this device.', storageHint: 'Your language preference could not be saved. It applies to this session.' },
  dashboard: { selection: 'Select a workspace', selectionHint: 'These selections demonstrate project and camera separation.', images: 'Available images', imagesHint: 'No image dataset has been connected yet.', coverage: 'Dataset coverage', coverageHint: 'Coverage is unknown without verified images.', processing: 'Processing status', processingHint: 'Jobs will be added in a later step.', progress: 'Construction progress', progressHint: 'No progress is reported without validated observations.', deviation: 'Schedule deviation', deviationHint: 'No schedule has been linked yet.', next: 'Next development step', nextTitle: 'Evidence-linked camera construction events', nextDetail: 'The construction diary and daily observed timeline use local analyses. Further detectors follow independent evaluation.', comparisonHint: 'Default reference: 12:00. Missing images stay visible; alternatives require explicit selection.' },
  demoLabels: { projectOne: 'Example project A', projectTwo: 'Example project B', cameraOne: 'Example camera 1', cameraTwo: 'Example camera 2' },
  appearance: {
    title: 'Appearance', light: 'Light', dark: 'Dark', system: 'System',
    switchToDark: 'Switch to dark theme', switchToLight: 'Switch to light theme',
    hint: 'Your appearance preference is stored on this device. System follows your browser or operating system preference.',
    resolved: 'Current theme', storageHint: 'Your appearance preference could not be saved. It applies to this session.',
  },
  comparison: {
    dateHint: 'Date fields follow browser presentation. Selected dates are also displayed in the application language.',
    sideA: 'Capture A', sideB: 'Capture B', dateA: 'Date A', dateB: 'Date B',
    hourA: 'Capture hour A', hourB: 'Capture hour B', selectedDate: 'Selected date',
    selectedHour: 'Selected reference hour', noDate: 'No date selected',
    placeholderA: 'Empty image placeholder A', placeholderB: 'Empty image placeholder B',
    noImage: 'No image available', unavailable: 'No dataset is connected. No images are retrieved.',
    hoursHint: 'Selectable hours are reference slots. Actual image availability is unverified.',
    range: 'Selected date range', rangePrompt: 'Select two dates to display the chosen range.',
    calendarDays: 'Calendar days', datasetRange: 'Available dataset date range: unknown – no dataset connected.',
  },
};

export default en;
