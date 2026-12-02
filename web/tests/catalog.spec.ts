import { expect, test } from '@playwright/test';

test('previews reusable controls without a backend', async ({ page }) => {
  await page.goto('/dev/ui.html');

  await expect(page.getByRole('heading', { name: 'Компоненты Kotanta' })).toBeVisible();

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
