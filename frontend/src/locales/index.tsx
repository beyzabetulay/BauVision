import { createContext, useContext, useEffect, useMemo, useState, type ReactNode } from 'react';
import de from './de';
import en from './en';
import tr from './tr';
import { createFormatters } from './format';

export const dictionaries = { de, en, tr };
export type Locale = keyof typeof dictionaries;
export const localeNames: Record<Locale, string> = { de: 'Deutsch', en: 'English', tr: 'Türkçe' };
const storageKey = 'baufortschritt.locale';

function initialLocale(): Locale {
  try {
    const saved = localStorage.getItem(storageKey);
    return saved === 'en' || saved === 'tr' ? saved : 'de';
  } catch {
    return 'de';
  }
}

const LocaleContext = createContext<{
  locale: Locale;
  setLocale: (locale: Locale) => void;
  t: typeof de;
  storageFailed: boolean;
  format: ReturnType<typeof createFormatters>;
} | null>(null);

export function LocaleProvider({ children }: { children: ReactNode }) {
  const [locale, setLocale] = useState<Locale>(initialLocale);
  const [storageFailed, setStorageFailed] = useState(false);
  const format = useMemo(() => createFormatters(locale), [locale]);
  useEffect(() => {
    document.documentElement.lang = locale;
    try {
      localStorage.setItem(storageKey, locale);
      setStorageFailed(false);
    } catch {
      setStorageFailed(true);
    }
  }, [locale]);
  return <LocaleContext.Provider value={{ locale, setLocale, t: dictionaries[locale], storageFailed, format }}>{children}</LocaleContext.Provider>;
}

export function useLocale() {
  const value = useContext(LocaleContext);
  if (!value) throw new Error('LocaleProvider is required');
  return value;
}
