import { readFile, writeFile } from 'node:fs/promises';

import { expect, test } from '@playwright/test';
import type { Page } from '@playwright/test';
import pixelmatch from 'pixelmatch';
import { PNG } from 'pngjs';

const figma = new URL('./reference/home-97-6757.png', import.meta.url);

async function waitForArtwork(page: Page) {
  await page.evaluate(async () => {
    await document.fonts.ready;
    await Promise.all(Array.from(document.images, (image) => image.decode()));
  });
}

test('matches the Figma home at 426 × 923', async ({ page }, testInfo) => {
  await page.clock.setFixedTime(new Date('2026-09-23T12:00:00+05:00'));
  await page.goto('/');
  await expect(page.getByRole('img', { name: 'До Нового года 100 дней' })).toBeVisible();
  await waitForArtwork(page);

  const actualImage = await page.screenshot({ scale: 'css' });
  const expected = PNG.sync.read(await readFile(figma));
  const actual = PNG.sync.read(actualImage);
  expect([actual.width, actual.height]).toEqual([expected.width, expected.height]);

  const { width, height } = expected;
  const diff = new PNG({ width, height });
  const overlay = new PNG({ width, height });
  for (let i = 0; i < overlay.data.length; i++) {
    overlay.data[i] = Math.round(((actual.data[i] ?? 0) + (expected.data[i] ?? 0)) / 2);
  }

  const count = pixelmatch(expected.data, actual.data, diff.data, width, height, { threshold: 0.1 });
  await Promise.all([
    writeFile(testInfo.outputPath('browser.png'), actualImage),
    writeFile(testInfo.outputPath('overlay.png'), PNG.sync.write(overlay)),
    writeFile(testInfo.outputPath('diff.png'), PNG.sync.write(diff)),
  ]);

  // Figma and Chromium rasterize the same text and vector edges differently.
  expect(count / (width * height), `${count} pixels differ from the original Figma render`).toBeLessThanOrEqual(0.005);
});

for (const width of [320, 360, 390, 426, 430]) {
  test(`home fits ${width}px and links to the room flows`, async ({ page }) => {
    await page.setViewportSize({ width, height: 680 });
    await page.goto('/');
    await waitForArtwork(page);

    const nav = page.getByRole('navigation', { name: 'Комнаты' });
    await expect(nav.getByRole('link', { name: 'СОЗДАТЬ КОМНАТУ' })).toHaveAttribute('href', '/rooms/new');
    await expect(nav.getByRole('link', { name: 'ПРИСОЕДИНИТЬСЯ' })).toHaveAttribute('href', '/rooms/join');
    const rooms = nav.getByRole('link', { name: 'МОИ КОМНАТЫ' });
    await expect(rooms).toHaveAttribute('href', '/rooms');

    await rooms.scrollIntoViewIfNeeded();
    await expect(rooms).toBeInViewport();
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(width);
  });
}

test('respects safe area insets and displays the dynamic countdown', async ({ page }) => {
  await page.clock.setFixedTime(new Date('2026-12-30T12:00:00+05:00'));
  await page.goto('/');
  await page.addStyleTag({ content: ':root { --app-safe-top: 40px; --app-safe-bottom: 32px; }' });

  const heading = page.getByRole('heading', { name: /Тайный Санта/ });
  const box = await heading.boundingBox();
  expect(box?.y).toBe(64);
  await expect(page.getByRole('img', { name: 'До Нового года 2 дня' })).toBeVisible();
  await waitForArtwork(page);
});
