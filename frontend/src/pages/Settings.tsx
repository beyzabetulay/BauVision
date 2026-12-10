import { LanguageControl } from '../components/LanguageControl';
import { ThemeControl } from '../components/ThemeControl';
import { useLocale } from '../locales';

export function Settings() {
  const { t } = useLocale();
  return <section className="panel settings-panel">
    <LanguageControl id="settings-language" />
    <p>{t.common.languageHint}</p>
    <hr />
    <ThemeControl />
  </section>;
}
