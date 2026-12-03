import { expect, test } from '@playwright/test';

import { compareWithFigma } from './figma';

test('preserves the Figma artwork above the segmented invitation field', async ({
  page,
}, testInfo) => {
  await page.goto('/dev/join.html');
  await expect(page.getByRole('textbox', { name: 'Код комнаты' })).toHaveValue('A5EA7C2D');
  await compareWithFigma(page, testInfo, 'join-code-97-7017.png', 0.014, {
    region: { x: 0, y: 0, width: 426, height: 560 },
  });
});

test('matches the Figma join confirmation', async ({ page }, testInfo) => {
  await page.goto('/dev/join.html?preview');
  await expect(page.getByRole('heading', { name: 'ПОДТВЕРДИ ВСТУПЛЕНИЕ' })).toBeVisible();
  await compareWithFigma(page, testInfo, 'join-preview-97-7052.png', 0.016);
});

test('can correct the code and confirm the invitation in the browser fixture', async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 680 });
  await page.goto('/dev/join.html');

  const code = page.getByRole('textbox', { name: 'Код комнаты' });
  const cells = code.locator('..').locator('[data-code-cell]');
  await expect(cells).toHaveCount(8);
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(320);
  const next = page.getByRole('button', { name: /Далее/ });
  await code.clear();
  await expect(next).toBeDisabled();
  await code.pressSequentially('a1б-');
  await expect(code).toHaveValue('A1');
  await expect(cells.nth(1)).toHaveText('1');
  await expect(cells.nth(2)).toHaveAttribute('data-active', 'true');
  await code.press('ArrowLeft');
  await expect(cells.nth(1)).toHaveAttribute('data-active', 'true');
  await expect(next).toBeDisabled();
  await code.fill('12345678');
  await next.click();
  await expect(page.getByRole('alert')).toHaveText('Приглашение не найдено');

  await code.evaluate((input) => {
    const clipboardData = new DataTransfer();
    clipboardData.setData('text/plain', 'a5ea-7c2d');
    input.dispatchEvent(
      new ClipboardEvent('paste', { clipboardData, bubbles: true, cancelable: true }),
    );
  });
  await expect(code).toHaveValue('A5EA7C2D');
  await expect(cells.last()).toHaveText('D');
  await code.press('Enter');
  await expect(page.getByText('Шаг 2 из 3')).toBeVisible();
  await expect(page.getByRole('textbox', { name: 'Твоё имя' })).toHaveValue('Александр');
  await next.click();
  await expect(page.getByText('Шаг 3 из 3')).toBeVisible();
  const comment = page.getByRole('textbox', { name: 'Комментарий для Санты' });
  const save = page.getByRole('button', { name: 'Сохранить и войти' });
  await expect(page.getByText('До 200 символов.')).toBeVisible();
  await comment.fill('🎁'.repeat(201));
  await expect(save).toBeDisabled();
  await comment.fill('🎁'.repeat(200));
  await expect(save).toBeEnabled();
  await comment.fill('Люблю настольные игры');
  await save.click();
  await expect(page.getByRole('heading', { name: 'Комната Друзья_2027' })).toBeVisible();
  await page.getByRole('button', { name: 'Мои пожелания' }).click();
  await expect(page.getByRole('textbox', { name: 'Комментарий для Санты' })).toHaveValue(
    'Люблю настольные игры',
  );
  await page.goto('/dev/rooms.html');
  await expect(page.getByRole('button', { name: /^Друзья_2027.*Код A5EA7C2D/ })).toBeVisible();
});

test('honors can_join and wraps a long room name at 320px', async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 650 });
  await page.goto('/dev/join.html?preview&long&closed');
  await expect(
    page.getByRole('heading', { name: 'СамаяДлиннаяКомнатаДляПроверкиПереноса' }),
  ).toBeVisible();
  const next = page.getByRole('button', { name: /Далее/ });
  await expect(next).toBeDisabled();
  await next.scrollIntoViewIfNeeded();
  await expect(next).toBeInViewport();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(320);
});

test('matches the Figma wishes step', async ({ page }, testInfo) => {
  await page.goto('/dev/join.html?wishes');
  await expect(page.getByRole('textbox', { name: 'Комментарий для Санты' })).toBeVisible();
  await expect(page.getByText('До 200 символов.')).toBeVisible();
  await compareWithFigma(page, testInfo, 'join-wishes-97-7089.png', 0.01, {
    region: { x: 0, y: 200, width: 426, height: 400 },
  });
});
