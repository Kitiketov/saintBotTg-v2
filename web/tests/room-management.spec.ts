import { expect, test } from '@playwright/test';

import { prepareClipboard } from './clipboard';

test('changes organizer settings and retains them on returning to the room', async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 680 });
  await page.goto('/dev/room.html?organizer');
  await page.getByRole('button', { name: 'Настройки комнаты' }).click();
  const name = page.getByRole('textbox', { name: 'Название комнаты' });
  await name.fill('🎁'.repeat(16));
  await page.getByRole('button', { name: 'Сохранить' }).click();
  await expect(page.getByRole('alert')).toHaveText(
    'Название должно содержать от 1 до 15 символов.',
  );
  await name.fill('🎁'.repeat(15));
  await expect(name).toHaveAttribute('aria-invalid', 'false');
  await name.fill('Семейный обмен');
  const min = page.getByRole('textbox', { name: 'Минимальный бюджет' });
  await min.fill('2000');
  await expect(page.getByRole('alert')).toContainText('Минимальный бюджет');
  await expect(page.getByRole('button', { name: 'Сохранить' })).toBeDisabled();
  await min.fill('700');
  await page.getByRole('radio', { name: 'Подложить подарок' }).check();
  await page.getByRole('button', { name: 'Сохранить' }).click();
  await expect(page.getByRole('heading', { name: 'Комната Семейный обмен' })).toBeVisible();
  await expect(page.getByText('Подложить подарок', { exact: true })).toBeVisible();
  await page.reload();
  await expect(page.getByRole('heading', { name: 'Комната Семейный обмен' })).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(320);
});

test('copies, rotates and revokes an organizer invitation after confirmation', async ({
  page,
  context,
  browserName,
}) => {
  await prepareClipboard(context, browserName);
  await page.addInitScript(() => {
    Object.defineProperty(navigator, 'share', { value: undefined });
    Object.defineProperty(window, 'open', {
      value: (url: string) => {
        sessionStorage.setItem('test-shared-invitation', url);
      },
    });
    const key = 'kotanta-demo-invitation-98f1c617-9a5d-49ff-b223-27b0e03e0001';
    if (sessionStorage.getItem(key) === null) {
      sessionStorage.setItem(key, 'A5EA7C2F');
    }
  });
  await page.goto('/dev/room.html?organizer');
  await page.getByRole('button', { name: 'Приглашение', exact: true }).click();
  const code = page.locator('code');
  await expect(page.getByText('Друзья 2027', { exact: true })).toHaveCount(0);
  await page.getByRole('button', { name: 'Назад' }).click();
  await expect(page.getByRole('heading', { name: 'Подготовка к игре' })).toBeVisible();
  await page.getByRole('button', { name: 'Приглашение', exact: true }).click();
  await expect(code).toHaveText('A5EA7C2F');
  const copyCode = page.getByRole('button', { name: 'Скопировать код' });
  await copyCode.click();
  await expect(page.getByRole('status')).toHaveText('Код скопирован.');
  expect(await page.evaluate(() => navigator.clipboard.readText())).toBe('A5EA7C2F');
  await page.evaluate(() => navigator.clipboard.writeText(''));
  await page.getByRole('button', { name: 'Поделиться приглашением' }).click();
  const shared = await page.evaluate(() => sessionStorage.getItem('test-shared-invitation'));
  const telegramShare = new URL(shared!);
  expect(telegramShare.origin + telegramShare.pathname).toBe('https://t.me/share/url');
  const joinPath = telegramShare.searchParams.get('url')!;
  expect(new URL(joinPath).searchParams.get('code')).toBe('A5EA7C2F');
  expect(await page.evaluate(() => navigator.clipboard.readText())).toBe('');
  await page.goto(joinPath);
  await page.getByRole('button', { name: /Далее/ }).click();
  await expect(page.getByRole('heading', { name: 'Друзья 2027', exact: true })).toBeVisible();
  await page.goto('/dev/room.html?invite');
  await page.getByRole('button', { name: 'Обновить код приглашения' }).click();
  await page
    .getByRole('dialog', { name: 'Обновить приглашение?' })
    .getByRole('button', { name: 'Обновить код' })
    .click();
  await expect(code).toHaveText(/^[A-Z2-7]{8}$/);
  const rotatedCode = await code.innerText();
  await copyCode.click();
  await expect(page.getByRole('status')).toHaveText('Код скопирован.');
  expect(await page.evaluate(() => navigator.clipboard.readText())).toBe(rotatedCode);
  await page.getByRole('button', { name: 'Отозвать приглашение' }).click();
  await page
    .getByRole('dialog', { name: 'Отозвать приглашение?' })
    .getByRole('button', { name: 'Отозвать приглашение' })
    .click();
  await expect(page.getByRole('heading', { name: 'Приглашение отозвано' })).toBeVisible();
  await page.getByRole('button', { name: 'Создать приглашение' }).click();
  await page
    .getByRole('dialog', { name: 'Создать приглашение?' })
    .getByRole('button', { name: 'Создать приглашение' })
    .click();
  await expect(code).toHaveText(/^[A-Z2-7]{8}$/);
  await page.goto(joinPath);
  await page.getByRole('button', { name: /Далее/ }).click();
  await expect(page.getByRole('alert')).toHaveText('Приглашение не найдено');
  await page.getByRole('textbox', { name: 'Код комнаты' }).fill(rotatedCode);
  await page.getByRole('button', { name: /Далее/ }).click();
  await expect(page.getByRole('alert')).toHaveText('Приглашение не найдено');
});

test('fits a legacy room hashtag in the smaller body font', async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 680 });
  const name = 'СверхдлинноеНазваниеRoom2027';
  await page.addInitScript((name) => {
    sessionStorage.setItem(
      'kotanta-demo-settings-98f1c617-9a5d-49ff-b223-27b0e03e0001',
      JSON.stringify({ name }),
    );
  }, name);
  await page.goto('/dev/room.html?organizer');
  const heading = page.getByRole('heading', { name: 'Комната ' + name });
  const line = heading.locator(':scope > span');
  await expect(heading.getByText('КОМНАТА', { exact: true })).toHaveCSS(
    'font-family',
    /Kotanta Display/,
  );
  const tag = heading.getByText('#' + name.toLocaleUpperCase('ru-RU'), { exact: true });
  await expect(tag).toHaveCSS('font-family', /Manrope/);
  await expect(tag).toHaveCSS('font-size', '22px');
  await expect
    .poll(async () => {
      const [bounds, text] = await Promise.all([heading.boundingBox(), line.boundingBox()]);
      return !!bounds && !!text && text.width <= bounds.width + 1;
    })
    .toBe(true);
  await expect(heading).toHaveText('КОМНАТА#' + name.toLocaleUpperCase('ru-RU'));
  await expect(page.locator('code')).toHaveCount(0);
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(320);
});

test('cancels a room before the draw and moves it to the history', async ({ page }) => {
  await page.goto('/dev/room.html?settings');
  await page.getByRole('button', { name: 'Отменить игру' }).click();
  await page
    .getByRole('dialog', { name: 'Отменить игру?' })
    .getByRole('button', { name: 'Отменить игру' })
    .click();
  await expect(page.getByRole('heading', { name: 'Игра отменена' })).toBeVisible();
  await page.getByRole('button', { name: 'Мои комнаты' }).click();
  await page.getByRole('tab', { name: 'История' }).click();
  await expect(page.getByRole('button', { name: /Друзья 2027.*Игра отменена/ })).toBeVisible();
});
