import { createContext, useContext, useEffect, useState, type ReactNode } from 'react';
import de from './de';
import tr from './tr';

export const dictionaries = { de, tr };
export type Locale = keyof typeof dictionaries;
export const localeNames: Record<Locale, string> = { de: 'Deutsch', tr: 'Türkçe' };
const storageKey = 'baufortschritt.locale';

function initialLocale(): Locale {
  try {
    const saved = localStorage.getItem(storageKey);
    return saved === 'tr' ? 'tr' : 'de';
  } catch {
    return 'de';
  }
}

const LocaleContext = createContext<{
  locale: Locale;
  setLocale: (locale: Locale) => void;
  t: typeof de;
  storageFailed: boolean;
} | null>(null);

export function LocaleProvider({ children }: { children: ReactNode }) {
  const [locale, setLocale] = useState<Locale>(initialLocale);
  const [storageFailed, setStorageFailed] = useState(false);
  useEffect(() => {
    document.documentElement.lang = locale;
    try {
      localStorage.setItem(storageKey, locale);
      setStorageFailed(false);
    } catch {
      setStorageFailed(true);
    }
  }, [locale]);
  return <LocaleContext.Provider value={{ locale, setLocale, t: dictionaries[locale], storageFailed }}>{children}</LocaleContext.Provider>;
}

export function useLocale() {
  const value = useContext(LocaleContext);
  if (!value) throw new Error('LocaleProvider is required');
  return value;
}
