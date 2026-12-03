import { expect, test } from '@playwright/test';

import { waitForArtwork } from './figma';

test('previews reusable controls without a backend', async ({ page }) => {
  await page.goto('/dev/ui.html');

  await expect(page.getByRole('heading', { name: 'Компоненты Kotanta' })).toBeVisible();
  await expect(
    page.getByRole('textbox', { name: 'Код комнаты' }).locator('..').locator('[data-code-cell]'),
  ).toHaveCount(8);

  await expect(page.getByRole('img', { name: 'До Нового года 100 дней' })).toBeVisible();
  const digits = page.getByRole('list', { name: 'Авторские цифры' });
  await expect(digits.locator('figcaption')).toHaveText('0123456789'.split(''));
  const glyphs = digits.locator('figure > span');
  await expect(glyphs).toHaveText('0123456789'.split(''));
  await expect(glyphs.first()).toHaveCSS('font-family', /^"?Kotanta Digits"?, monospace$/);
  expect(
    await page.evaluate(async () => {
      const faces = await document.fonts.load('40px "Kotanta Digits"', '0123456789');
      return faces.some((face) => face.status === 'loaded');
    }),
  ).toBe(true);
  await waitForArtwork(page);

  const buttons = page.getByRole('button', { name: 'СОЗДАТЬ КОМНАТУ' });
  await expect(buttons).toHaveCount(2);
  const enabled = buttons.nth(0);
  const disabled = buttons.nth(1);
  await expect(enabled).toBeEnabled();
  await expect(disabled).toBeDisabled();

  await page.keyboard.press('Tab');
  await expect(enabled).toBeFocused();
  await expect(enabled).toHaveCSS('outline-style', 'solid');
  await page.keyboard.press('Enter');
  const status = page.getByRole('status');
  await expect(status).toHaveText('«СОЗДАТЬ КОМНАТУ» · нажатий: 1');
  await enabled.hover();
  await expect(enabled).toHaveCSS('background-image', /0\.12/);
  await page.mouse.down();
  await expect(enabled).toHaveCSS('background-image', /0\.2/);
  await page.mouse.up();
  await expect(status).toHaveText('«СОЗДАТЬ КОМНАТУ» · нажатий: 2');
  await disabled.hover();
  await expect(disabled).toHaveCSS('background-image', 'none');
  await disabled.evaluate((button: HTMLButtonElement) => button.click());
  await expect(status).toHaveText('«СОЗДАТЬ КОМНАТУ» · нажатий: 2');

  const field = page.getByRole('textbox', { name: 'Текст', exact: true });
  await field.fill('Новая комната');
  await expect(field).toHaveValue('Новая комната');

  await expect(page.getByRole('button', { name: 'Далее', exact: true })).toHaveCount(2);
  const next = page.getByRole('button', { name: 'Далее →', exact: true });
  await expect(next.nth(0)).toBeEnabled();
  await expect(next.nth(1)).toBeDisabled();

  const participation = page.getByRole('switch', { name: 'Я тоже участвую' });
  await expect(participation).not.toBeChecked();
  await participation.hover();
  await expect(participation.locator('..')).toHaveCSS('filter', 'brightness(0.92)');
  await expect(participation).not.toBeChecked();
  await participation.focus();
  await page.keyboard.press('Space');
  await expect(participation).toBeChecked();
  await participation.click();
  await expect(participation).not.toBeChecked();

  const draw = page.getByRole('switch', { name: 'Участвую в жеребьёвке' });
  await expect(draw).toBeChecked();
  await draw.click();
  await expect(draw).not.toBeChecked();
});

test('aligns Ё and Й with Е and И', async ({ page }) => {
  await page.goto('/dev/ui.html');

  const metrics = await page.evaluate(async () => {
    const font = '100px "Kotanta Display"';
    await document.fonts.load(font, 'ЕЁИЙ');
    const context = document.createElement('canvas').getContext('2d');
    if (!context) {
      throw new Error('Canvas 2D context is unavailable');
    }
    context.font = font;
    return (
      [
        ['Ё', 'Е'],
        ['Й', 'И'],
      ] as const
    ).map(([accented, plain]) => {
      const first = context.measureText(accented);
      const second = context.measureText(plain);
      return {
        baselineDifference: Math.abs(
          first.actualBoundingBoxDescent - second.actualBoundingBoxDescent,
        ),
        accentHeight: first.actualBoundingBoxAscent - second.actualBoundingBoxAscent,
      };
    });
  });

  for (const { baselineDifference, accentHeight } of metrics) {
    expect(baselineDifference).toBeLessThanOrEqual(1);
    expect(accentHeight).toBeGreaterThan(15);
  }
});

test('previews the icon variants used on screens', async ({ page }) => {
  await page.goto('/dev/ui.html#icons');

  const gallery = page.getByRole('region', { name: 'Иконки' });
  await expect(gallery.getByRole('heading', { name: 'Иконки' })).toBeInViewport();
  await waitForArtwork(page);

  const gifts = gallery
    .locator('figure')
    .filter({ hasText: /^Подарок$/ })
    .locator('img');
  const coins = gallery
    .locator('figure')
    .filter({ hasText: /^Монеты$/ })
    .locator('img');
  await expect(gifts).toHaveCount(3);
  await expect(coins).toHaveCount(2);
  expect(await gifts.evaluateAll((images) => images.map((image) => image.clientWidth))).toEqual([
    24, 28, 32,
  ]);
  expect(await coins.evaluateAll((images) => images.map((image) => image.clientWidth))).toEqual([
    28, 32,
  ]);
});
