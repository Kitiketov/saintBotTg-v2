import { expect, test } from '@playwright/test';

import { compareWithFigma, waitForArtwork } from './figma';

test('matches the Figma home at 426 × 923', async ({ page }, testInfo) => {
  await page.clock.setFixedTime(new Date('2026-09-23T12:00:00+05:00'));
  await page.goto('/');
  await expect(page.getByRole('img', { name: 'До Нового года 100 дней' })).toBeVisible();
  await compareWithFigma(page, testInfo, 'home-97-6757.png', 0.005);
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

    await expect(nav).toBeInViewport({ ratio: 1 });
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(width);
  });
}

for (const height of [620, 680]) {
  test(`all room actions fit above the bottom inset in a ${height}px Telegram viewport`, async ({ page }) => {
    await page.setViewportSize({ width: 390, height });
    await page.goto('/');
    await page.addStyleTag({ content: `
      :root {
        --tg-viewport-stable-height: 790px;
        --tg-content-safe-area-inset-top: 40px;
        --tg-content-safe-area-inset-bottom: 20px;
      }
    ` });
    await waitForArtwork(page);
    const nav = page.getByRole('navigation', { name: 'Комнаты' });
    await expect(nav).toBeInViewport({ ratio: 1 });
    const box = await nav.boundingBox();
    expect(box && box.y + box.height).toBeLessThanOrEqual(height - 20);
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
