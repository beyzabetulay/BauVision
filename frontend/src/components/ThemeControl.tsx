import { useLocale } from '../locales';
import { useTheme, type ThemePreference } from '../theme';

export function ThemeToggle() {
  const { t } = useLocale();
  const { resolvedTheme, toggleTheme } = useTheme();
  return <button className="theme-toggle" onClick={toggleTheme}>
    {resolvedTheme === 'dark' ? t.appearance.switchToLight : t.appearance.switchToDark}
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
