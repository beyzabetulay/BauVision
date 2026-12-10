import { eventMessages } from '../events';
const de = {
  events: eventMessages.de,
  app: { name: 'Baufortschritt', subtitle: 'Projektarbeitsplatz', workspace: 'Arbeitsbereich', navigation: 'Hauptnavigation', language: 'Sprache', skip: 'Zum Inhalt', today: 'Heute', demo: 'Demoumgebung', demoNotice: 'Synthetische Projektauswahl. Angebundene synthetische Analysen sind im Bautagebuch sichtbar.', security: 'Lokale Entwicklung · Anmeldung noch nicht verfügbar', notFound: 'Seite nicht gefunden', back: 'Zum Dashboard' },
  nav: { journal: 'Bautagebuch', dashboard: 'Dashboard', projects: 'Projekte', cameras: 'Kameras', import: 'Datenimport', processing: 'Verarbeitung', archive: 'Bildarchiv', comparison: 'Bildvergleich', quality: 'Datenqualität', schedule: 'Terminplan', reports: 'Berichte', settings: 'Einstellungen' },
  descriptions: {
    journal: 'Kamerabeobachtungen und belegte Bauereignisse prüfen.',
    dashboard: 'Projekte im Blick. Datengrundlage zuerst.',
    projects: 'Bauprojekte verwalten und den Arbeitsbereich auswählen.',
    cameras: 'Kameras und ihre Konfigurationsprofile verwalten.',
    import: 'Videos und Bildarchive mit nachvollziehbarer Herkunft importieren.',
    processing: 'Verarbeitungsaufträge, Fortschritt, Fehler und Abbruch verfolgen.',
    archive: 'Gespeicherte und geprüfte Aufnahmen nach Datum und Stunde durchsuchen.',
    comparison: 'Zwei unabhängige Kalendertage und verfügbare Aufnahmezeiten vergleichen.',
    quality: 'Fehlende Aufnahmen und unklare Zeitstempel prüfen.',
    schedule: 'Geplante Termine und belegte Beobachtungen gegenüberstellen.',
    reports: 'Nachvollziehbare Berichte und freigegebene Exporte erstellen.',
    settings: 'Sprache und Darstellung für den Arbeitsplatz auswählen.',
  },
  common: { planned: 'Geplant', unavailable: 'Noch nicht verfügbar', plannedDetail: 'Diese Geschäftsfunktion ist geplant. In dieser Grundlage werden keine Daten verarbeitet oder Ergebnisse erzeugt.', loading: 'Beispielauswahl wird geladen …', error: 'Die lokale API ist nicht erreichbar oder hat ungültige Daten geliefert.', retry: 'Erneut versuchen', empty: 'Keine Beispielprojekte verfügbar.', chooseProject: 'Projekt auswählen', chooseCamera: 'Kamera auswählen', project: 'Ausgewähltes Bauprojekt', camera: 'Ausgewählte Kamera', noProject: 'Kein Projekt ausgewählt', noCamera: 'Keine Kamera ausgewählt', timezone: 'Kamerazeitzone', connected: 'Lokale API verbunden', offline: 'Lokale API nicht verfügbar', checking: 'Verbindung wird geprüft', synthetic: 'Synthetische Auswahl', noData: 'Keine Daten verfügbar', notEvaluated: 'Nicht ausgewertet', noJobs: 'Keine Verarbeitung implementiert', languageHint: 'Die Sprachauswahl wird auf diesem Gerät gespeichert.', storageHint: 'Die Sprachpräferenz konnte nicht gespeichert werden. Sie gilt für diese Sitzung.' },
  dashboard: { selection: 'Arbeitsbereich auswählen', selectionHint: 'Diese Auswahl demonstriert die Trennung von Projekten und Kameras.', images: 'Verfügbare Bilder', imagesHint: 'Es wurde noch kein Bilddatensatz angebunden.', coverage: 'Datensatzabdeckung', coverageHint: 'Ohne geprüfte Aufnahmen ist keine Abdeckung bekannt.', processing: 'Verarbeitungsstatus', processingHint: 'Aufträge werden in einem späteren Schritt ergänzt.', progress: 'Baufortschritt', progressHint: 'Ohne validierte Beobachtungen wird kein Fortschritt angegeben.', deviation: 'Terminabweichung', deviationHint: 'Es ist noch kein Terminplan verknüpft.', next: 'Nächster Entwicklungsschritt', nextTitle: 'Belegte Bauereignisse aus Kamerabildern', nextDetail: 'Bautagebuch und tägliche Ist-Zeitleiste nutzen lokale Analysen. Weitere Detektoren folgen nach unabhängiger Bewertung.', comparisonHint: 'Standardreferenz: 12:00. Fehlende Aufnahmen bleiben sichtbar; Alternativen werden ausdrücklich ausgewählt.' },
  demoLabels: { projectOne: 'Beispielprojekt A', projectTwo: 'Beispielprojekt B', cameraOne: 'Beispielkamera 1', cameraTwo: 'Beispielkamera 2' },
  appearance: {
    title: 'Darstellung', light: 'Hell', dark: 'Dunkel', system: 'System',
    switchToDark: 'Dunkles Design aktivieren', switchToLight: 'Helles Design aktivieren',
    hint: 'Die Darstellung wird auf diesem Gerät gespeichert. System folgt der Browser- oder Betriebssystemeinstellung.',
    resolved: 'Aktuelles Design', storageHint: 'Die Darstellung konnte nicht gespeichert werden. Sie gilt für diese Sitzung.',
  },
  comparison: {
    dateHint: 'Das Datumsfeld folgt der Browserdarstellung. Die gewählten Daten werden zusätzlich in der Anwendungssprache angezeigt.',
    sideA: 'Aufnahme A', sideB: 'Aufnahme B', dateA: 'Datum A', dateB: 'Datum B',
    hourA: 'Aufnahmestunde A', hourB: 'Aufnahmestunde B', selectedDate: 'Gewähltes Datum',
    selectedHour: 'Gewählte Referenzstunde', noDate: 'Kein Datum ausgewählt',
    placeholderA: 'Leerer Bildplatzhalter A', placeholderB: 'Leerer Bildplatzhalter B',
    noImage: 'Kein Bild verfügbar', unavailable: 'Kein Datensatz verbunden. Es werden keine Bilder abgerufen.',
    hoursHint: 'Wählbare Stunden sind Referenzzeiten. Die tatsächliche Verfügbarkeit ist unbestätigt.',
    range: 'Ausgewählter Zeitraum', rangePrompt: 'Zwei Daten auswählen, um den gewählten Zeitraum anzuzeigen.',
    calendarDays: 'Kalendertage', datasetRange: 'Verfügbarer Datensatzzeitraum: unbekannt – kein Datensatz verbunden.',
  },
};

export default de;
