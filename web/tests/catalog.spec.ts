import { expect, test } from '@playwright/test';

import { waitForArtwork } from './figma';

test('previews reusable controls without a backend', async ({ page }) => {
  await page.goto('/dev/ui.html');

  await expect(page.getByRole('heading', { name: 'Компоненты Kotanta' })).toBeVisible();

  await expect(page.getByRole('img', { name: 'До Нового года 100 дней' })).toBeVisible();
  const digits = page.getByRole('list', { name: 'Авторские цифры' });
  await expect(digits.locator('figcaption')).toHaveText('0123456789'.split(''));
  await expect(digits.locator('img')).toHaveCount(10);
  await waitForArtwork(page);

  const buttons = page.getByRole('button', { name: 'СОЗДАТЬ КОМНАТУ' });
  await expect(buttons).toHaveCount(2);
  const enabled = buttons.nth(0);
  const disabled = buttons.nth(1);
  await expect(enabled).toBeEnabled();
  await expect(disabled).toBeDisabled();

  await page.keyboard.press('Tab');
  await expect(enabled).toBeFocused();

  const field = page.getByRole('textbox', { name: 'Текст', exact: true });
  await field.fill('Новая комната');
  await expect(field).toHaveValue('Новая комната');
});
