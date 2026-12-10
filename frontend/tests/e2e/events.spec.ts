import { expect, test } from '@playwright/test';

test('generated crane event, image evidence and reviewed daily milestone', async ({ page }) => {
  await page.goto('/');
  await page.getByLabel('Ausgewähltes Bauprojekt').selectOption('synthetic-project-a');
  await page.getByLabel('Ausgewählte Kamera').selectOption('synthetic-camera-a-1');
  await page.getByRole('link', { name: /Bautagebuch/ }).click();
  await page.getByRole('button', { name: /Kranturm erstmals sichtbar/ }).click();
  const details = page.getByRole('region', { name: 'Ereignisdetails' });
  await expect(details).toContainText('Nur Kalendertag');
  const image = details.getByRole('img');
  await expect(image).toBeVisible();
  await expect.poll(() => image.evaluate(node => (node as HTMLImageElement).naturalWidth)).toBeGreaterThan(0);
  await page.getByRole('link', { name: /Terminplan/ }).click();
  await expect(page.getByRole('button', { name: /Unsicheres Erscheinungsintervall/ })).toBeVisible();
  const form = page.getByRole('heading', { name: 'Ereignis prüfen' }).locator('..');
  await form.getByLabel('Manuell bestätigter Tag').fill('2030-01-04');
  await form.getByLabel('Prüferreferenz').fill('synthetic-browser-review');
  await form.getByLabel('Begründung').fill('Synthetic browser evidence review');
  await form.getByRole('button', { name: 'Speichern' }).click();
  await expect(page.getByText('Änderung gespeichert.')).toBeVisible();
  await expect(page.getByRole('button', { name: /Bestätigter Tag/ })).toBeVisible();
  await expect(page.getByText('Soll-Terminplan nicht verfügbar')).toBeVisible();
});
