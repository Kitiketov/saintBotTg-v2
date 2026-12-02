import { expect, test } from '@playwright/test';

test('starts the Mini App in a browser', async ({ page }) => {
  const pageErrors: Error[] = [];
  page.on('pageerror', (error) => pageErrors.push(error));

  const response = await page.goto('/');

  expect(response?.ok()).toBe(true);
  await expect(page).toHaveTitle('Тайный Санта');
  await expect(page.locator('#root')).toBeAttached();
  expect(pageErrors).toEqual([]);
});
