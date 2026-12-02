import { expect, test } from '@playwright/test';
import { PNG } from 'pngjs';

import { compareWithFigma } from './figma';

test('matches the Figma waiting room', async ({ page }, testInfo) => {
  await page.goto('/dev/room.html');
  await expect(page.getByRole('heading', { name: 'Ждём жеребьёвку' })).toBeVisible();
  await compareWithFigma(page, testInfo, 'room-97-7118.png', 0.012, [
    { label: 'Стоимость подарка', x: 36, y: 522, size: 32 },
    { label: 'Способ вручения', x: 36, y: 634, size: 32 },
    { label: 'Мои пожелания', x: 36, y: 698, size: 24 },
  ]);
});

test('matches the Figma wishlist editor', async ({ page }, testInfo) => {
  await page.goto('/dev/room.html?wishes');
  await expect(page.getByRole('heading', { name: 'МОИ ПОЖЕЛАНИЯ' })).toBeVisible();
  await compareWithFigma(page, testInfo, 'room-wishes-97-7137.png', 0.012);
});

test('matches the Figma gift sheet', async ({ page }, testInfo) => {
  await page.goto('/dev/room.html?gift');
  await expect(page.getByRole('dialog', { name: 'Добавить подарок' })).toBeVisible();
  await compareWithFigma(page, testInfo, 'room-gift-97-7161.png', 0.012);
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
  await dialog.getByLabel('Комментарий').fill('С плотной бумагой');
  await link.fill('ftp://example.com');
  await save.click();
  await expect(link).toBeFocused();
  await link.fill('https://example.com/sketchbook');

  const photo = new PNG({ width: 1, height: 1 });
  photo.data.set([0, 75, 59, 255]);
  const buffer = PNG.sync.write(photo);
  const fileChooser = page.waitForEvent('filechooser');
  await dialog.getByRole('button', { name: 'Выбрать из галереи' }).click();
  await (await fileChooser).setFiles(['one.png', 'two.png'].map((name) => ({ name, mimeType: 'image/png', buffer })));
  await expect(dialog.getByRole('img')).toHaveCount(2);
  await save.click();
  await expect(dialog).toBeHidden();
  await expect(add).toBeFocused();

  const gift = page.getByRole('article').filter({ hasText: 'Скетчбук' });
  await expect(gift.getByRole('img')).toHaveCount(2);
  expect(await gift.getByRole('img').evaluateAll(async (images) => {
    await Promise.all(images.map((image) => (image as HTMLImageElement).decode()));
    return images.map((image) => (image as HTMLImageElement).naturalWidth);
  })).toEqual([1, 1]);
  await expect(gift.getByRole('link')).toHaveAttribute('href', 'https://example.com/sketchbook');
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
  await dialog.getByRole('button', { name: 'Удалить подарок' }).click();
  await dialog.getByRole('button', { name: 'Подтвердить удаление' }).click();
  await expect(gift).toHaveCount(0);
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(320);

  await page.goto('/dev/room.html?gift&locked');
  await expect(page.getByRole('heading', { name: 'Ждём жеребьёвку' })).toBeVisible();
  await expect(dialog).toHaveCount(0);
});

test('opens the waiting room from the list and saves a wishlist comment', async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 680 });
  await page.goto('/dev/rooms.html');
  await page.getByRole('button', { name: /Друзья 2027/ }).click();
  await expect(page).toHaveURL(/\/dev\/room\.html\?id=/);
  await expect(page.getByRole('heading', { name: 'Друзья 2027' })).toBeVisible();
  await expect(page.getByRole('button', { name: 'Участники · 8' })).toBeVisible();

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
