import { readFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { expect, it } from 'vitest';

const css = readFileSync(resolve(dirname(fileURLToPath(import.meta.url)), '../src/theme/tokens.css'), 'utf8');
const palettes = [...css.matchAll(/:root[^{}]*\{([^}]+)\}/g)].map(([, body]) =>
  Object.fromEntries([...body.matchAll(/(--color-[\w-]+):\s*(#[\da-f]{6})/g)].map(([, key, value]) => [key, value])),
);

function luminance(hex: string) {
  const channels = [1, 3, 5].map(offset => parseInt(hex.slice(offset, offset + 2), 16) / 255)
    .map(value => value <= 0.04045 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4);
  return channels[0] * 0.2126 + channels[1] * 0.7152 + channels[2] * 0.0722;
}

function contrast(first: string, second: string) {
  const values = [luminance(first), luminance(second)].sort((a, b) => b - a);
  return (values[0] + 0.05) / (values[1] + 0.05);
}

it('provides the same semantic tokens for both palettes, including future tables/charts', () => {
  expect(palettes).toHaveLength(2);
  expect(Object.keys(palettes[0]).sort()).toEqual(Object.keys(palettes[1]).sort());
  expect(palettes[1]).toHaveProperty('--color-table-header');
  expect(palettes[1]).toHaveProperty('--color-visualization-grid');
  expect(palettes[0]['--color-accent']).toBe('#cb571c');
  expect(palettes[1]['--color-accent']).toBe('#cb571c');
});

it.each(palettes)('keeps key text and focus combinations readable', palette => {
  for (const [foreground, background] of [
    ['text-primary', 'background'], ['text-primary', 'surface'], ['text-secondary', 'surface'],
    ['text-secondary', 'surface-muted'], ['input-text', 'input-background'],
    ['button-text', 'button-background'], ['selected-text', 'selected-background'],
    ['warning-text', 'warning-surface'], ['error', 'error-surface'], ['success', 'success-surface'],
  ]) {
    expect(contrast(palette[`--color-${foreground}`], palette[`--color-${background}`]), `${foreground}/${background}`).toBeGreaterThanOrEqual(4.5);
  }
  expect(contrast(palette['--color-focus'], palette['--color-surface'])).toBeGreaterThanOrEqual(3);
});

it('uses the requested neutral charcoal surfaces without changing the light background', () => {
  expect(palettes[0]['--color-background']).toBe('#f4f5f7');
  expect(palettes[1]).toMatchObject({
    '--color-background': '#212121', '--color-sidebar': '#181818',
    '--color-surface': '#2b2b2b', '--color-surface-muted': '#333333',
    '--color-border': '#424242', '--color-text-primary': '#ececec',
    '--color-text-secondary': '#b4b4b4', '--color-hover': '#333333',
  });
});
