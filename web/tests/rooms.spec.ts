import { expect, test } from '@playwright/test';

import { compareWithFigma } from './figma';

const frames = [
  { tab: 'Активные', query: '', reference: 'rooms-active-97-6933.png' },
  { tab: 'История', query: '?history', reference: 'rooms-history-97-6960.png' },
  { tab: 'Активные', query: '?add', reference: 'rooms-add-97-6986.png' },
];

for (const { tab, query, reference } of frames) {
  test(`matches the Figma rooms frame ${reference}`, async ({ page }, testInfo) => {
    await page.goto('/dev/rooms.html' + query);
    if (query === '?add') {
      await expect(page.getByRole('dialog', { name: 'Новая комната' })).toBeVisible();
    } else {
      await expect(page.getByRole('tab', { name: tab })).toHaveAttribute('aria-selected', 'true');
    }
    await compareWithFigma(page, testInfo, reference, 0.012);
  });
}

test('opens the room list, switches tabs with the keyboard, and selects a room', async ({
  page,
}) => {
  await page.setViewportSize({ width: 320, height: 680 });
  await page.goto('/');
  await page.getByRole('link', { name: 'МОИ КОМНАТЫ' }).click();
  await expect(page).toHaveURL(/\/dev\/rooms\.html$/);
  await expect(page.getByRole('button', { name: /Коллеги.*Код E5B2A624/ })).toBeVisible();

  const active = page.getByRole('tab', { name: 'Активные' });
  await active.focus();
  await active.press('ArrowRight');
  const history = page.getByRole('tab', { name: 'История' });
  await expect(history).toBeFocused();
  await expect(history).toHaveAttribute('aria-selected', 'true');
  await expect(page.getByRole('button', { name: /Коллеги/ })).toHaveCount(0);
  await page.getByRole('button', { name: /Семейный Новый год.*Код C7D4F635/ }).click();
  await expect(page.getByRole('heading', { name: 'Игра завершена' })).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(320);
});

test('opens the add panel, restores focus, and links to the invitation flow', async ({ page }) => {
  await page.goto('/dev/rooms.html');
  const add = page.getByRole('button', { name: 'Добавить' });
  await add.click();
  const dialog = page.getByRole('dialog', { name: 'Новая комната' });
  await expect(dialog).toBeVisible();
  await page.keyboard.press('Escape');
  await expect(dialog).toBeHidden();
  await expect(add).toBeFocused();

  await add.click();
  await dialog.getByRole('button', { name: 'Свернуть панель' }).click();
  await expect(add).toBeFocused();

  await add.click();
  await expect(dialog.getByRole('link', { name: 'Создать комнату' })).toHaveAttribute(
    'href',
    '/rooms/new',
  );
  await dialog.getByRole('link', { name: 'ПРИСОЕДИНИТЬСЯ' }).click();
  await expect(page).toHaveURL(/\/dev\/join\.html$/);
});

test('shows an empty state for each tab', async ({ page }) => {
  await page.goto('/dev/rooms.html?empty');
  await expect(page.getByText('Активных комнат пока нет.')).toBeVisible();
  await page.getByRole('tab', { name: 'История' }).click();
  await expect(page.getByText('История пока пуста.')).toBeVisible();
});
