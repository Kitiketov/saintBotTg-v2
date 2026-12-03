import { expect, test } from '@playwright/test';

test('starts a draw, reveals the recipient on request, and keeps completed rooms in history', async ({
  page,
}) => {
  await page.setViewportSize({ width: 320, height: 680 });
  await page.goto('/dev/room.html?organizer');
  const start = page.getByRole('button', { name: 'Начать жеребьёвку' });
  await start.click();
  const confirm = page.getByRole('dialog', { name: 'Начать жеребьёвку?' });
  await confirm.getByRole('button', { name: 'Отмена' }).click();
  await expect(start).toBeFocused();
  await start.click();
  await confirm.getByRole('button', { name: 'Начать жеребьёвку' }).click();
  await expect(page.getByRole('heading', { name: 'Ты теперь Санта' })).toBeVisible();
  await expect(page.getByText('Мария', { exact: true })).toHaveCount(0);
  await page.getByRole('button', { name: 'Посмотреть позже' }).click();
  await expect(page.getByRole('heading', { name: 'Твой конверт' })).toBeVisible();
  const progress = page.getByRole('progressbar', { name: 'Подарки готовы' });
  await expect(progress).toBeVisible();
  await expect(progress).toHaveAttribute('value', '0');
  await expect(page.getByText(/^0 из \d+ подготовили подарки$/)).toBeVisible();
  await expect(page.getByRole('button', { name: 'Подарок готов' })).toBeDisabled();
  await page.getByRole('button', { name: 'Открыть конверт' }).click();
  await expect(page.getByRole('heading', { name: 'ТЫ ДАРИШЬ Мария' })).toBeVisible();
  await expect(page.getByRole('button', { name: /Редактировать/ })).toHaveCount(0);
  await page.getByRole('button', { name: 'Друзья 2027' }).click();
  const ready = page.getByRole('button', { name: 'Подарок готов' });
  await ready.click();
  await expect(ready).toHaveAttribute('aria-pressed', 'true');
  await expect(progress).toHaveAttribute('value', '1');
  await ready.click();
  await expect(ready).toHaveAttribute('aria-pressed', 'false');
  await expect(progress).toHaveAttribute('value', '0');
  await page.getByRole('button', { name: 'Завершить игру' }).click();
  await page
    .getByRole('dialog', { name: 'Завершить игру?' })
    .getByRole('button', { name: 'Завершить игру' })
    .click();
  await expect(page.getByRole('button', { name: 'Подарок готов' })).toHaveCount(0);
  await page.getByRole('button', { name: 'Мои комнаты' }).click();
  await page.getByRole('tab', { name: 'История' }).click();
  await page.getByRole('button', { name: /Друзья 2027/ }).click();
  await page.getByRole('button', { name: 'Посмотреть пожелания' }).click();
  await expect(page.getByRole('heading', { name: 'ТЫ ДАРИШЬ Мария' })).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(320);
});

test('allows an organizer to start without entering the exchange', async ({ page }) => {
  await page.goto('/dev/room.html?organizer&nonparticipant');
  await page.getByRole('button', { name: 'Начать жеребьёвку' }).click();
  await page.getByRole('button', { name: 'Продолжить без участия' }).click();
  await page
    .getByRole('dialog', { name: 'Начать жеребьёвку?' })
    .getByRole('button', { name: 'Начать жеребьёвку' })
    .click();
  await expect(page.getByText('Ты организатор и не участвуешь в обмене.')).toBeVisible();
  await expect(page.getByRole('progressbar', { name: 'Подарки готовы' })).toBeVisible();
  await expect(page.getByRole('button', { name: 'Открыть конверт' })).toHaveCount(0);
  await page.getByRole('button', { name: 'Напомнить участникам' }).click();
  await expect(page.getByRole('status')).toHaveText('Напоминание принято в демо.');
});
