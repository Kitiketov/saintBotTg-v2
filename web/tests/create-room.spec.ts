import { expect, test } from '@playwright/test';

import { prepareClipboard } from './clipboard';

import { compareWithFigma } from './figma';

const frames = [
  { query: '', heading: 'СОЗДАТЬ КОМНАТУ', reference: 'create-name-97-6771.png' },
  {
    query: '?rules',
    heading: 'ПРАВИЛА ИГРЫ',
    reference: 'create-rules-97-6816.png',
    tolerance: 0.014,
    icons: [
      { label: 'Стоимость подарка', x: 36, y: 366, size: 28 },
      { label: 'Способ вручения', x: 36, y: 586, size: 28 },
    ],
  },
  {
    query: '?invite',
    heading: 'ПРИГЛАСИ УЧАСТНИКОВ',
    reference: 'create-invite-97-6879.png',
    region: { x: 0, y: 200, width: 426, height: 350 },
  },
];

for (const { query, heading, reference, icons, region, tolerance = 0.012 } of frames) {
  test(`matches the Figma room creation frame: ${heading}`, async ({ page }, testInfo) => {
    await page.goto('/dev/create-room.html' + query);
    await expect(page.getByRole('heading', { name: heading })).toBeVisible();
    await compareWithFigma(page, testInfo, reference, tolerance, { icons, region });
  });
}

test('creates an invitation after correcting the budget and preserving the draft', async ({
  page,
  context,
  browserName,
}) => {
  await page.setViewportSize({ width: 320, height: 680 });
  await prepareClipboard(context, browserName);
  await page.addInitScript(() =>
    Object.defineProperty(navigator, 'share', {
      value: async (data: ShareData) =>
        sessionStorage.setItem('test-shared-invitation', JSON.stringify(data)),
    }),
  );
  await page.goto('/');
  await page.getByRole('link', { name: 'СОЗДАТЬ КОМНАТУ' }).click();
  await expect(page).toHaveURL(/\/dev\/create-room\.html$/);

  const next = page.getByRole('button', { name: /Далее/ });
  const name = page.getByRole('textbox', { name: 'Название комнаты' });
  await name.clear();
  await expect(next).toBeDisabled();
  await name.fill('🎁'.repeat(16));
  await expect(next).toBeDisabled();
  await name.fill('🎁'.repeat(15));
  await expect(next).toBeEnabled();
  await name.fill('Друзья 2027');

  const participation = page.getByRole('switch', { name: 'Я тоже участвую' });
  await participation.check();
  await next.click();
  await page.getByRole('button', { name: 'Назад' }).click();
  await expect(name).toHaveValue('Друзья 2027');
  await expect(participation).toBeChecked();
  await next.click();

  const min = page.getByRole('textbox', { name: 'Минимальный бюджет' });
  const max = page.getByRole('textbox', { name: 'Максимальный бюджет' });
  await min.fill('4');
  await max.fill('0');
  await expect(page.getByRole('alert')).toContainText('Минимальный бюджет');
  await expect(next).toBeDisabled();

  await min.fill('0');
  await expect(next).toBeEnabled();
  await min.fill('-1');
  await expect(page.getByRole('alert')).toHaveText('Укажи бюджет числом от нуля.');
  await expect(next).toBeDisabled();
  await max.fill('1000');
  await min.fill('500,50');
  await page.getByRole('textbox', { name: 'Дата обмена', exact: true }).fill('2027-12-30');
  await expect(page.getByRole('radio', { name: 'Вручить на встрече' })).toBeVisible();
  const secret = page.getByRole('radio', { name: 'Подложить подарок' });
  await secret.hover();
  await expect(secret.locator('..')).toHaveCSS('background-image', /0\.12/);
  await expect(secret).not.toBeChecked();
  await secret.check();
  await expect(secret).toBeChecked();
  await next.click();

  const code = page.locator('code');
  await expect(code).toHaveText(/^[A-Z2-7]{8}$/);
  const invitationCode = await code.innerText();
  await page.getByRole('button', { name: 'Поделиться приглашением' }).click();
  const shared = await page.evaluate(() => sessionStorage.getItem('test-shared-invitation'));
  const inviteUrl = new URL(JSON.parse(shared ?? '{}').url);
  expect(inviteUrl.pathname).toBe('/dev/join.html');
  expect(inviteUrl.searchParams.get('code')).toBe(invitationCode);
  const copy = page.getByRole('button', { name: 'Скопировать код' });
  await copy.scrollIntoViewIfNeeded();
  await expect(copy).toBeInViewport();
  await copy.click();
  await expect(page.getByRole('status')).toHaveText('Код скопирован.');
  expect(await page.evaluate(() => navigator.clipboard.readText())).toBe(invitationCode);
  await expect(page.getByText('или', { exact: true })).toHaveCount(0);
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(320);
  await page.getByRole('button', { name: 'Готово' }).click();
  await expect(page.getByRole('heading', { name: 'Комната Друзья 2027' })).toHaveText(
    'КОМНАТА#ДРУЗЬЯ_2027',
  );
  await expect(page.getByText('1 игрок', { exact: true })).toBeVisible();
  await expect(page.getByRole('button', { name: 'Начать жеребьёвку' })).toHaveCount(0);

  await page.goto('/dev/rooms.html');
  await expect(page.getByRole('button', { name: /^Друзья 2027/ })).toHaveCount(2);
  await expect(page.getByRole('button', { name: /^Друзья 2027.*Код 7F2C6B42/ })).toBeVisible();
  await page
    .getByRole('button', { name: new RegExp('^Друзья 2027.*Код ' + invitationCode) })
    .click();
  await expect(page.getByText('1 игрок', { exact: true })).toBeVisible();
});
