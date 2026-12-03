import { expect, test } from '@playwright/test';
import { PNG } from 'pngjs';

import { compareWithFigma } from './figma';

test('matches the Figma waiting room', async ({ page }, testInfo) => {
  await page.goto('/dev/room.html');
  await expect(page.getByRole('heading', { name: 'Ждём жеребьёвку' })).toBeVisible();
  // The current room heading intentionally uses the full name as a hashtag.
  await expect(page.getByRole('heading', { name: 'Комната Друзья 2027', exact: true })).toHaveText(
    'КОМНАТА#ДРУЗЬЯ_2027',
  );
  await compareWithFigma(page, testInfo, 'room-97-7118.png', 0.012, {
    region: { x: 0, y: 124, width: 426, height: 799 },
    icons: [
      { label: 'Стоимость подарка', x: 36, y: 398, size: 32 },
      { label: 'Способ вручения', x: 36, y: 510, size: 32 },
      { label: 'Мои пожелания', x: 36, y: 574, size: 24 },
    ],
  });
});

test('matches the Figma game rules sheet', async ({ page }, testInfo) => {
  await page.goto('/dev/room.html?rules');
  await expect(page.getByRole('dialog', { name: 'Как играть' })).toBeVisible();
  await compareWithFigma(page, testInfo, 'room-rules-97-7564.png', 0.012, {
    region: { x: 0, y: 471, width: 426, height: 452 },
  });
});

test('requires an administrator handover before confirming departure', async ({ page }) => {
  await page.goto('/dev/room.html');
  const leave = page.getByRole('button', { name: 'Покинуть комнату' });
  await leave.click();
  await page
    .getByRole('dialog', { name: 'Передай управление' })
    .getByRole('button', { name: 'К участникам' })
    .click();
  await page.getByRole('button', { name: 'Действия: Мария' }).click();
  await page.getByRole('button', { name: 'Назначить администратором' }).click();
  await page.getByRole('button', { name: 'Друзья 2027' }).click();
  await leave.click();
  const confirm = page.getByRole('dialog', { name: 'Покинуть комнату?' });
  await confirm.getByRole('button', { name: 'Отмена' }).click();
  await expect(leave).toBeFocused();
  await leave.click();
  await confirm.getByRole('button', { name: 'Покинуть комнату' }).click();
  await expect(page.getByRole('heading', { name: 'МОИ КОМНАТЫ' })).toBeVisible();
  await expect(page.getByRole('button', { name: /Друзья 2027/ })).toHaveCount(0);
});

test('opens the rules from help and closes them on short and regular screens', async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 420 });
  await page.goto('/dev/room.html?locked');
  const help = page.getByRole('button', { name: 'Правила игры' });
  const dialog = page.getByRole('dialog', { name: 'Как играть' });
  await help.click();
  await expect(dialog.getByRole('heading', { name: 'Как играть' })).toBeFocused();
  await expect(dialog.getByRole('listitem')).toHaveCount(4);
  expect(await dialog.evaluate((element) => element.scrollHeight > element.clientHeight)).toBe(
    true,
  );
  await dialog.getByRole('button', { name: 'Закрыть' }).click();
  await expect(dialog).toBeHidden();
  await expect(help).toBeFocused();

  await page.setViewportSize({ width: 390, height: 780 });
  await help.click();
  await page.mouse.click(8, 24);
  await expect(dialog).toBeHidden();
  await expect(help).toBeFocused();
  await help.click();
  await page.keyboard.press('Escape');
  await expect(dialog).toBeHidden();
  await expect(help).toBeFocused();
});

test('matches the Figma wishlist editor', async ({ page }, testInfo) => {
  await page.goto('/dev/room.html?wishes');
  await expect(page.getByRole('heading', { name: 'МОИ ПОЖЕЛАНИЯ' })).toBeVisible();
  await expect(page.getByText('До 200 символов.')).toBeVisible();
  await compareWithFigma(page, testInfo, 'room-wishes-97-7137.png', 0.014, {
    region: { x: 0, y: 250, width: 426, height: 170 },
  });
});

test('matches the Figma gift sheet', async ({ page }, testInfo) => {
  await page.goto('/dev/room.html?gift');
  await expect(page.getByRole('dialog', { name: 'Добавить подарок' })).toBeVisible();
  await compareWithFigma(page, testInfo, 'room-gift-97-7161.png', 0.012);
});

test('collapses the gift sheet by dragging the handle down', async ({
  page,
  context,
  browserName,
}) => {
  await page.setViewportSize({ width: 320, height: 680 });
  await page.goto('/dev/room.html?wishes');
  const add = page.getByRole('button', { name: 'Добавить подарок' });
  await add.click();
  const dialog = page.getByRole('dialog', { name: 'Добавить подарок' });
  const handle = dialog.getByRole('button', { name: 'Свернуть панель' });
  await expect(dialog.getByRole('button', { name: 'Отмена' })).toBeVisible();
  await expect(dialog.getByRole('button', { name: 'Удалить подарок' })).toHaveCount(0);
  const box = (await handle.boundingBox())!;
  const x = Math.round(box.x + box.width / 2);
  const y = Math.round(box.y + box.height / 2);
  const input = browserName === 'chromium' ? await context.newCDPSession(page) : undefined;
  async function drag(distance: number) {
    if (input) {
      await input.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ x, y }] });
      await input.send('Input.dispatchTouchEvent', {
        type: 'touchMove',
        touchPoints: [{ x, y: y + distance }],
      });
    } else {
      await page.mouse.move(x, y);
      await page.mouse.down();
      await page.mouse.move(x, y + distance);
    }
  }
  async function release() {
    if (input) {
      await input.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] });
    } else {
      await page.mouse.up();
    }
  }

  await drag(24);
  await expect(dialog).toHaveCSS('translate', '0px 24px');
  await release();
  await expect(dialog).toHaveCSS('translate', 'none');

  await drag(84);
  await release();
  await expect(dialog).toBeHidden();
  await expect(add).toBeFocused();

  await add.click();
  await handle.focus();
  await page.keyboard.press('Enter');
  await expect(dialog).toBeHidden();
  await expect(add).toBeFocused();
});

test('adds, edits and removes a gift with photos at 320px', async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 600 });
  await page.goto('/dev/room.html?wishes');
  const add = page.getByRole('button', { name: 'Добавить подарок' });
  const dialog = page.getByRole('dialog');
  await add.click();
  await expect(dialog.getByRole('heading', { name: 'Добавить подарок' })).toBeFocused();
  const name = dialog.getByLabel('Название подарка');
  const link = dialog.getByLabel('Ссылка');
  const save = dialog.getByRole('button', { name: 'Сохранить' });
  await name.fill('   ');
  await save.click();
  await expect(name).toBeFocused();

  await name.fill('  Скетчбук  ');
  const description =
    'С плотной бумагой. Подойдёт скетчбук с твёрдой обложкой, формата А5 или чуть больше, для карандашей и акварели.';
  await dialog.getByLabel('Комментарий').fill(description);
  await link.fill('ftp://example.com');
  await save.click();
  await expect(link).toBeFocused();
  await link.fill('https://example.com/sketchbook');

  const photo = new PNG({ width: 1, height: 1 });
  photo.data.set([0, 75, 59, 255]);
  const buffer = PNG.sync.write(photo);
  const fileChooser = page.waitForEvent('filechooser');
  await dialog.getByRole('button', { name: 'Выбрать из галереи' }).click();
  await (
    await fileChooser
  ).setFiles(['one.png', 'two.png'].map((name) => ({ name, mimeType: 'image/png', buffer })));
  await expect(dialog.getByRole('img')).toHaveCount(2);
  await save.click();
  await expect(dialog).toBeHidden();
  await expect(add).toBeFocused();

  const gift = page.getByRole('article').filter({ hasText: 'Скетчбук' });
  const preview = gift.getByRole('img', { name: 'Фото подарка', exact: true });
  await expect(gift.getByRole('img')).toHaveCount(1);
  await expect(preview).toHaveCSS('object-fit', 'cover');
  await expect(preview).toHaveCSS('width', '64px');
  await expect(preview).toHaveCSS('height', '64px');
  expect((await preview.boundingBox())!.x).toBeGreaterThan(
    (await gift.getByRole('heading').boundingBox())!.x,
  );
  const text = gift.getByText(description, { exact: true });
  await expect(text).toHaveCSS('-webkit-line-clamp', '2');
  await gift.getByRole('button', { name: 'Подробнее' }).click();
  await expect(gift.getByRole('button', { name: 'Свернуть' })).toHaveAttribute(
    'aria-expanded',
    'true',
  );
  await expect(text).toHaveCSS('-webkit-line-clamp', 'none');
  await expect(gift.getByRole('img')).toHaveCount(2);
  expect(
    await gift.getByRole('img').evaluateAll(async (images) => {
      await Promise.all(images.map((image) => (image as HTMLImageElement).decode()));
      return images.map((image) => (image as HTMLImageElement).naturalWidth);
    }),
  ).toEqual([1, 1]);
  await expect(gift.getByRole('link')).toHaveAttribute('href', 'https://example.com/sketchbook');
  await gift.getByRole('button', { name: 'Свернуть' }).click();
  await expect(preview).toBeVisible();
  const edit = gift.getByRole('button', { name: 'Редактировать «Скетчбук»' });
  await edit.click();
  await name.fill('Черновик');
  await page.keyboard.press('Escape');
  await expect(edit).toBeFocused();
  await edit.click();
  await expect(name).toHaveValue('Скетчбук');
  await dialog.getByRole('button', { name: 'Удалить фото 1' }).click();
  await save.click();
  await expect(gift.getByRole('img')).toHaveCount(1);

  await edit.click();
  const remove = dialog.getByRole('button', { name: 'Удалить подарок' });
  const cancel = dialog.getByRole('button', { name: 'Отмена' });
  expect((await cancel.boundingBox())!.y).toBeGreaterThan((await remove.boundingBox())!.y);
  await name.fill('Удалить или оставить');
  await remove.click();
  await expect(dialog.getByRole('button', { name: 'Подтвердить удаление' })).toBeVisible();
  await cancel.click();
  await expect(gift).toBeVisible();
  await edit.click();
  await expect(name).toHaveValue('Скетчбук');
  await remove.click();
  await dialog.getByRole('button', { name: 'Подтвердить удаление' }).click();
  await expect(gift).toHaveCount(0);
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(320);

  await page.goto('/dev/room.html?gift&locked');
  await expect(page.getByRole('heading', { name: 'Ждём жеребьёвку' })).toBeVisible();
  await expect(dialog).toHaveCount(0);
});

test('reveals truncated text in a gift without photos', async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 680 });
  await page.goto('/dev/room.html?wishes');
  const gift = page
    .getByRole('article')
    .filter({ has: page.getByRole('heading', { name: 'Книга', exact: true }) });
  await expect(gift.getByRole('button', { name: 'Подробнее' })).toHaveCount(0);
  await gift.getByRole('button', { name: 'Редактировать «Книга»' }).click();
  const dialog = page.getByRole('dialog');
  const description =
    'Подойдёт подарочное издание фантастического романа с иллюстрациями. Лучше всего в твёрдой обложке и на плотной бумаге.';
  await dialog.getByLabel('Комментарий').fill(description);
  await dialog.getByRole('button', { name: 'Сохранить' }).click();
  const text = gift.getByText(description, { exact: true });
  const hiddenHeight = () =>
    text.evaluate((element) => element.scrollHeight - element.clientHeight);
  await expect.poll(hiddenHeight).toBeGreaterThan(1);
  await gift.getByRole('button', { name: 'Подробнее' }).click();
  await expect(text).toHaveCSS('-webkit-line-clamp', 'none');
  await expect.poll(hiddenHeight).toBeLessThanOrEqual(1);
  await expect(gift.getByRole('img')).toHaveCount(0);
});

test('opens the waiting room from the list and saves a wishlist comment', async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 680 });
  await page.goto('/dev/rooms.html');
  await page.getByRole('button', { name: /Друзья 2027/ }).click();
  await expect(page).toHaveURL(/\/dev\/room\.html\?id=/);
  await expect(page.getByRole('heading', { name: 'Комната Друзья 2027' })).toBeVisible();
  await expect(page.getByRole('button', { name: 'Состав комнаты' })).toBeVisible();

  const wishes = page.getByRole('button', { name: 'Мои пожелания' });
  await wishes.click();
  const comment = page.getByRole('textbox', { name: 'Комментарий для Санты' });
  await comment.fill('Люблю книги');
  await page.getByRole('button', { name: 'Сохранить', exact: true }).click();
  await expect(page.getByRole('status')).toHaveText('Пожелания сохранены в демо.');
  await wishes.click();
  await expect(comment).toHaveValue('Люблю книги');
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(320);
});

test('respects room capabilities in the waiting screen', async ({ page }) => {
  await page.goto('/dev/room.html?locked');
  await expect(page.getByRole('heading', { name: 'Ждём жеребьёвку' })).toBeVisible();
  await expect(page.getByRole('button', { name: 'Мои пожелания' })).toHaveCount(0);
  await expect(page.getByRole('button', { name: 'Покинуть комнату' })).toHaveCount(0);
});
