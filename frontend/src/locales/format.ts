/** Format calendar intent without converting it through the browser's time zone. */
export function isCalendarDate(value: string): boolean {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(value) || value.startsWith('0000-')) return false;
  const date = new Date(`${value}T00:00:00Z`);
  return Number.isFinite(date.getTime()) && date.toISOString().slice(0, 10) === value;
}

export function createFormatters(locale: string) {
  locale = ({ de: 'de-DE', en: 'en-US', tr: 'tr-TR' } as Record<string, string>)[locale] ?? locale;
  const date = new Intl.DateTimeFormat(locale, { dateStyle: 'long', timeZone: 'UTC' });
  const hour = new Intl.DateTimeFormat(locale, {
    hour: '2-digit', minute: '2-digit', hourCycle: 'h23', timeZone: 'UTC',
  });
  const number = new Intl.NumberFormat(locale);
  return {
    formatDateTime(value: Date, options: Intl.DateTimeFormatOptions) {
      return new Intl.DateTimeFormat(locale, options).format(value);
    },
    formatCalendarDate(value: string) {
      if (!isCalendarDate(value)) throw new RangeError('Invalid calendar date');
      return date.format(new Date(`${value}T00:00:00Z`));
    },
    formatHour(value: number) {
      if (!Number.isInteger(value) || value < 0 || value > 23) throw new RangeError('Invalid capture hour');
      // UTC is only a formatting anchor for a civil hour, not capture evidence.
      return hour.format(new Date(Date.UTC(2000, 0, 1, value)));
    },
    formatNumber(value: number) { return number.format(value); },
  };
}
