import { expect, test } from '@playwright/test';

test('home decorations pause while Telegram is inactive and can be turned off', async ({ page }) => {
  await page.addInitScript(() => {
    Object.defineProperty(window, 'Telegram', {
      value: {
        WebApp: {
          onEvent: (event: string, handler: () => void) => window.addEventListener(event, handler),
          offEvent: (event: string, handler: () => void) => window.removeEventListener(event, handler),
        },
      },
    });
  });
  await page.goto('/');
  const snow = page.locator('[data-snow]');
  const flake = snow.locator('span').first();
  await expect(snow).toHaveCount(2);
  await expect(snow.locator('span')).toHaveCount(21);
  await expect(snow.first()).toHaveCSS('pointer-events', 'none');
  await expect(flake).toHaveCSS('animation-play-state', 'running');
  await page.evaluate(() => window.dispatchEvent(new Event('deactivated')));
  await expect(flake).toHaveCSS('animation-play-state', 'paused');
  await page.evaluate(() => window.dispatchEvent(new Event('activated')));
  await expect(flake).toHaveCSS('animation-play-state', 'running');

  const toggle = page.getByRole('button', { name: 'Анимация фона' });
  await expect(toggle).toHaveAttribute('aria-pressed', 'true');
  await toggle.press('Enter');
  await expect(toggle).toHaveAttribute('aria-pressed', 'false');
  await expect(snow).toHaveCount(0);
  await page.reload();
  await expect(toggle).toHaveAttribute('aria-pressed', 'false');
  await toggle.click();
  await expect(flake).toHaveCSS('animation-play-state', 'running');
});

test('reduced motion shows the static home and its controls immediately', async ({ page }) => {
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await page.setViewportSize({ width: 320, height: 680 });
  await page.goto('/');
  await expect(page.getByRole('heading', { name: /Тайный Санта/ })).toBeVisible();
  expect(await page.locator('main').evaluate((main) => main.getAnimations({ subtree: true }).length)).toBe(0);
  await expect(page.locator('main svg path').first()).toHaveCSS('stroke-dasharray', 'none');
  await page.getByRole('link', { name: 'СОЗДАТЬ КОМНАТУ' }).click();
  await expect(page).toHaveURL('/dev/create-room.html');
  const title = page.getByRole('heading', { name: 'СОЗДАТЬ КОМНАТУ' });
  expect(await title.evaluate((node) => node.getAnimations({ subtree: true }).length)).toBe(0);
});

test('create room reveals each letter in order and keeps the heading while editing', async ({ page }) => {
  await page.goto('/dev/create-room.html');
  const heading = page.getByRole('heading', { name: 'СОЗДАТЬ КОМНАТУ' });
  const letters = heading.locator('span > span');
  await expect(letters).toHaveCount(14);
  await expect(letters.first()).toHaveCSS('animation-delay', '0.04s');
  await expect(letters.last()).toHaveCSS('animation-delay', '0.326s');
  const original = await letters.first().elementHandle();
  await page.getByRole('textbox', { name: 'Название комнаты' }).fill('Семья');
  expect(await letters.first().evaluate((element, before) => element === before, original)).toBe(true);
  await page.getByRole('button', { name: /Далее/ }).click();
  await expect(page.getByRole('heading', { name: 'ПРАВИЛА ИГРЫ' }).locator('span > span').first())
    .toHaveCSS('animation-delay', '0.04s');
});

test('catalog previews every effect and replays one-shot motion', async ({ page }) => {
  await page.goto('/dev/ui.html#motion');
  const section = page.getByRole('region', { name: 'Анимации' });
  const effect = section.getByRole('combobox', { name: 'Эффект' });
  const active = section.getByRole('checkbox', { name: 'Анимация' });
  const replay = section.getByRole('button', { name: 'Повторить эффект' });
  for (const id of ['M01', 'M02', 'M03', 'M04', 'M05']) {
    await effect.selectOption(id);
    await expect.poll(() => section.evaluate((node) => node.getAnimations({ subtree: true }).length)).toBeGreaterThan(0);
  }
  await active.uncheck();
  await expect(replay).toBeDisabled();
  expect(await section.evaluate((node) => node.getAnimations({ subtree: true }).length)).toBe(0);
  await active.check();
  await expect.poll(() => section.evaluate((node) => node.getAnimations({ subtree: true }).length)).toBe(0);
  await replay.click();
  await expect.poll(() => section.evaluate((node) => node.getAnimations({ subtree: true }).length)).toBeGreaterThan(0);
});
