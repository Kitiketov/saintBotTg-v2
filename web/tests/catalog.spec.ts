import { expect, test } from '@playwright/test';

import { waitForArtwork } from './figma';

test('previews reusable controls without a backend', async ({ page }) => {
  await page.goto('/dev/ui.html');

  await expect(page.getByRole('heading', { name: 'Компоненты Kotanta' })).toBeVisible();

  await expect(page.getByRole('img', { name: 'До Нового года 100 дней' })).toBeVisible();
  const digits = page.getByRole('list', { name: 'Авторские цифры' });
  await expect(digits.locator('figcaption')).toHaveText('0123456789'.split(''));
  const glyphs = digits.locator('figure > span');
  await expect(glyphs).toHaveText('0123456789'.split(''));
  await expect(glyphs.first()).toHaveCSS('font-family', '"Kotanta Digits", monospace');
  expect(await page.evaluate(async () => {
    const faces = await document.fonts.load('40px "Kotanta Digits"', '0123456789');
    return faces.some((face) => face.status === 'loaded');
  })).toBe(true);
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

test('aligns Ё and Й with Е and И', async ({ page }) => {
  await page.goto('/dev/ui.html');

  const metrics = await page.evaluate(async () => {
    const font = '100px "Kotanta Display"';
    await document.fonts.load(font, 'ЕЁИЙ');
    const context = document.createElement('canvas').getContext('2d');
    if (!context) throw new Error('Canvas 2D context is unavailable');
    context.font = font;
    return ([['Ё', 'Е'], ['Й', 'И']] as const).map(([accented, plain]) => {
      const first = context.measureText(accented);
      const second = context.measureText(plain);
      return {
        baselineDifference: Math.abs(first.actualBoundingBoxDescent - second.actualBoundingBoxDescent),
        accentHeight: first.actualBoundingBoxAscent - second.actualBoundingBoxAscent,
      };
    });
  });

  for (const { baselineDifference, accentHeight } of metrics) {
    expect(baselineDifference).toBeLessThanOrEqual(1);
    expect(accentHeight).toBeGreaterThan(15);
  }
});
