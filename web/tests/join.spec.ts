import { expect, test } from '@playwright/test';

import { compareWithFigma } from './figma';

test('matches the Figma invitation entry', async ({ page }, testInfo) => {
  await page.goto('/dev/join.html');
  await expect(page.getByRole('textbox', { name: 'Код комнаты' })).toHaveValue('A5EA');
  await compareWithFigma(page, testInfo, 'join-code-97-7017.png', 0.012);
});

test('matches the Figma join confirmation', async ({ page }, testInfo) => {
  await page.goto('/dev/join.html?preview');
  await expect(page.getByRole('heading', { name: 'ПОДТВЕРДИ ВСТУПЛЕНИЕ' })).toBeVisible();
  await compareWithFigma(page, testInfo, 'join-preview-97-7052.png', 0.016);
});

test('can correct the code and confirm the invitation in the browser fixture', async ({ page }) => {
  await page.goto('/dev/join.html');

  const code = page.getByRole('textbox', { name: 'Код комнаты' });
  const next = page.getByRole('button', { name: /Далее/ });
  await code.clear();
  await expect(next).toBeDisabled();
  await code.fill('incorrect');
  await next.click();
  await expect(page.getByRole('alert')).toHaveText('Приглашение не найдено');

  await code.fill('A5EA');
  await code.press('Enter');
  await expect(page.getByText('Шаг 2 из 3')).toBeVisible();
  await expect(page.getByRole('textbox', { name: 'Твоё имя' })).toHaveValue('Александр');
  await next.click();
  await expect(page.getByText('Шаг 3 из 3')).toBeVisible();
  const comment = page.getByRole('textbox', { name: 'Комментарий для Санты' });
  await comment.fill('Люблю настольные игры');
  await page.getByRole('button', { name: 'Сохранить и войти' }).click();
  await expect(page.getByRole('heading', { name: 'Комната Друзья_2027' })).toBeVisible();
  await page.getByRole('button', { name: 'Мои пожелания' }).click();
  await expect(page.getByRole('textbox', { name: 'Комментарий для Санты' })).toHaveValue('Люблю настольные игры');
  await page.goto('/dev/rooms.html');
  await expect(page.getByRole('button', { name: /^Друзья_2027.*Код A5EA/ })).toBeVisible();
});

test('honors can_join and wraps a long room name at 320px', async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 650 });
  await page.goto('/dev/join.html?preview&long&closed');
  await expect(page.getByRole('heading', { name: 'СамаяДлиннаяКомнатаДляПроверкиПереноса' })).toBeVisible();
  const next = page.getByRole('button', { name: /Далее/ });
  await expect(next).toBeDisabled();
  await next.scrollIntoViewIfNeeded();
  await expect(next).toBeInViewport();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(320);
});

test('matches the Figma wishes step', async ({ page }, testInfo) => {
  await page.goto('/dev/join.html?wishes');
  await expect(page.getByRole('textbox', { name: 'Комментарий для Санты' })).toBeVisible();
  await compareWithFigma(page, testInfo, 'join-wishes-97-7089.png', 0.01);
});
