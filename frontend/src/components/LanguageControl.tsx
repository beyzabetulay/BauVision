import { localeNames, useLocale, type Locale } from '../locales';

export function LanguageControl({ id }: { id: string }) {
  const { locale, setLocale, t } = useLocale();
  return <label className="language-control" htmlFor={id}>{t.app.language}<select id={id} value={locale} onChange={event => setLocale(event.target.value as Locale)}>{Object.entries(localeNames).map(([code, name]) => <option key={code} value={code}>{name}</option>)}</select></label>;
}
