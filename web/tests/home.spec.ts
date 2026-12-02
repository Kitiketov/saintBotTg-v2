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

test('keeps the garland on both edges as its height decreases', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 900 });
  await page.goto('/');
  await waitForArtwork(page);
  const heading = page.getByRole('heading', { name: /Тайный Санта/ });
  const garland = heading.locator('img[alt=""]');
  const logo = heading.getByRole('img', { name: /Тайный Санта/ });
  const full = await garland.boundingBox();
  await page.addStyleTag({ content: `
    :root {
      --tg-viewport-stable-height: 640px;
      --tg-content-safe-area-inset-top: 40px;
      --tg-content-safe-area-inset-bottom: 20px;
    }
  ` });
  const compact = await garland.boundingBox();
  const compactLogo = await logo.boundingBox();
  const nav = await page.getByRole('navigation', { name: 'Комнаты' }).boundingBox();
  if (!full || !compact || !compactLogo || !nav) throw new Error('Expected the home artwork and navigation to be visible');
  expect(compact.height).toBeLessThan(full.height);
  expect(compact.width / compact.height).toBeCloseTo(558 / 316, 2);
  expect(compact.x).toBeCloseTo(0, 1);
  expect(compact.x + compact.width).toBeCloseTo(390, 1);
  expect(compactLogo.x).toBeLessThan(32);
  expect(compactLogo.width).toBeGreaterThanOrEqual(195);
  expect(nav.y + nav.height).toBeLessThanOrEqual(620);
  await expect(heading).toHaveCSS('overflow', 'visible');
});
