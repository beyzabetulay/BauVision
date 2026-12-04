import { useLocale } from '../locales';
import { useTheme, type ThemePreference } from '../theme';

export function ThemeToggle() {
  const { t } = useLocale();
  const { resolvedTheme, toggleTheme } = useTheme();
  const label = resolvedTheme === 'dark' ? t.appearance.switchToLight : t.appearance.switchToDark;
  return <button className="theme-toggle" onClick={toggleTheme} aria-label={label} title={label}>
    <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" focusable="false" data-icon={resolvedTheme === 'dark' ? 'sun' : 'moon'}>
      {resolvedTheme === 'dark' ? <>
        <circle cx="12" cy="12" r="4" />
        <path d="M12 2v2m0 16v2M2 12h2m16 0h2M4.93 4.93l1.42 1.42m11.3 11.3 1.42 1.42M4.93 19.07l1.42-1.42m11.3-11.3 1.42-1.42" />
      </> : <path d="M20.9 13A9 9 0 0 1 11 3.1 9 9 0 1 0 20.9 13Z" />}
    </svg>
  </button>;
}

export function ThemeControl() {
  const { t } = useLocale();
  const { preference, setPreference, resolvedTheme } = useTheme();
  return <div>
    <label className="language-control" htmlFor="settings-theme">
      {t.appearance.title}
      <select id="settings-theme" value={preference} onChange={event => setPreference(event.target.value as ThemePreference)}>
        {(['light', 'dark', 'system'] as const).map(theme => <option key={theme} value={theme}>{t.appearance[theme]}</option>)}
      </select>
    </label>
    <p>{t.appearance.hint}</p>
    <p>{t.appearance.resolved}: {t.appearance[resolvedTheme]}</p>
  </div>;
}
