import { expect, test } from '@playwright/test';

import { compareWithFigma } from './figma';

const frames = [
  { step: 'list', reference: 'room-members-97-7284.png' },
  { step: 'actions', reference: 'room-member-actions-97-7603.png' },
  { step: 'removal', reference: 'room-member-remove-97-7475.png' },
] as const;

for (const { step, reference } of frames) {
  test(`matches the Figma members view: ${step}`, async ({ page }, testInfo) => {
    await page.goto('/dev/room.html?members');
    await expect(page.getByRole('heading', { name: '8 участников' })).toBeVisible();
    if (step !== 'list') {
      await page.getByRole('button', { name: 'Действия: Мария' }).click();
    }
    if (step === 'removal') {
      await page.getByRole('button', { name: 'Удалить участника' }).click();
    }
    await page.mouse.move(0, 0);
    await compareWithFigma(page, testInfo, reference, 0.012);
  });
}

test('updates the demo membership and restores focus on a narrow screen', async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 680 });
  await page.goto('/dev/room.html');
  await page.getByRole('button', { name: 'Состав комнаты' }).click();
  const list = page.getByRole('list', { name: 'Список участников' });
  await expect(list.getByRole('listitem')).toHaveCount(8);
  await expect(list.getByRole('button', { name: 'Действия: Александр' })).toHaveCount(0);
  await expect(page.getByText('6 из 8 заполнили пожелания')).toBeVisible();
  expect(await list.evaluate((element) => element.scrollHeight > element.clientHeight)).toBe(true);
  await list.focus();
  await page.keyboard.press('End');
  await expect.poll(() => list.evaluate((element) => element.scrollTop)).toBeGreaterThan(0);
  await page.keyboard.press('Home');
  await expect.poll(() => list.evaluate((element) => element.scrollTop)).toBe(0);

  const actions = page.getByRole('button', { name: 'Действия: Мария' });
  const row = list.getByRole('listitem').filter({ hasText: 'Мария' });
  const dialog = page.getByRole('dialog');
  await actions.click();
  await expect(dialog.getByRole('heading', { name: 'Мария' })).toBeFocused();
  await dialog.getByRole('button', { name: 'Назначить администратором' }).click();
  await expect(row).toContainText('Администратор · пожелания заполнены');
  await expect(actions).toBeFocused();
  await actions.click();
  await expect(dialog.getByRole('button', { name: 'Удалить участника' })).toHaveCount(0);
  await dialog.getByRole('button', { name: 'Снять права администратора' }).click();
  await expect(row).toContainText('Пожелания заполнены');
  await actions.click();
  await dialog.getByRole('button', { name: 'Удалить участника' }).click();
  await expect(dialog.getByRole('heading', { name: 'Удалить участника?' })).toBeFocused();
  await dialog.getByRole('button', { name: 'Отмена' }).click();
  await expect(actions).toBeFocused();
  await expect(list.getByRole('listitem')).toHaveCount(8);

  await actions.click();
  await dialog.getByRole('button', { name: 'Удалить участника' }).click();
  await dialog.getByRole('button', { name: 'Удалить участника' }).click();
  await expect(list).toBeFocused();
  await expect(list.getByRole('listitem')).toHaveCount(7);
  await expect(page.getByText('5 из 7 заполнили пожелания')).toBeVisible();
  await page.getByRole('button', { name: 'Друзья 2027' }).click();
  await expect(page.getByRole('button', { name: 'Состав комнаты' })).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(320);
});

test('hides membership actions when room capabilities are disabled', async ({ page }) => {
  await page.goto('/dev/room.html?members&locked');
  await expect(page.getByRole('heading', { name: 'УЧАСТНИКИ' })).toBeVisible();
  await expect(page.getByText('Состав комнаты', { exact: true })).toBeVisible();
  await expect(page.getByRole('button', { name: /Действия:/ })).toHaveCount(0);
});
