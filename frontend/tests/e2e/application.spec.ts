import { expect, test } from '@playwright/test';

test('local frontend/backend integration preserves scope when translating', async ({ page }) => {
  await page.goto('/');
  await expect(page.getByText('Lokale API verbunden')).toBeVisible();
  await page.getByRole('combobox', { name: 'Ausgewähltes Bauprojekt' }).selectOption('synthetic-project-a');
  await page.getByRole('combobox', { name: 'Ausgewählte Kamera' }).selectOption('synthetic-camera-a-2');
  await page.getByRole('link', { name: /Bildvergleich/ }).click();
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Bildvergleich');
  await page.getByRole('combobox', { name: 'Sprache' }).selectOption('tr');
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Görüntü karşılaştırma');
  await expect(page.getByRole('combobox', { name: 'Seçilen kamera' })).toHaveValue('synthetic-camera-a-2');
  await page.reload();
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Görüntü karşılaştırma');
  await expect(page.getByRole('combobox', { name: 'Dil' })).toHaveValue('tr');
});
