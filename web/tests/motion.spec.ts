import { expect, test } from '@playwright/test';

test('home decorations are staggered and pause while Telegram is inactive', async ({ page }) => {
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
  await expect(snow).toHaveCount(1);
  await expect(snow.locator('span')).toHaveCount(12);
  await expect(snow.first()).toHaveCSS('pointer-events', 'none');
  const stars = page.locator('[data-motion-star]');
  await expect(stars).toHaveCount(4);
  const timings = await stars.evaluateAll((elements) => elements.map((star) => {
    const { animationDuration, animationDelay } = getComputedStyle(star);
    return { duration: parseFloat(animationDuration), delay: animationDelay };
  }));
  expect(new Set(timings.map(({ delay }) => delay)).size).toBe(4);
  expect(Math.min(...timings.map(({ duration }) => duration))).toBeGreaterThanOrEqual(10);
  await expect(flake).toHaveCSS('animation-play-state', 'running');
  await page.evaluate(() => window.dispatchEvent(new Event('deactivated')));
  await expect(flake).toHaveCSS('animation-play-state', 'paused');
  await page.evaluate(() => window.dispatchEvent(new Event('activated')));
  await expect(flake).toHaveCSS('animation-play-state', 'running');

  await expect(page.getByRole('button', { name: 'Анимация фона' })).toHaveCount(0);
  await page.goto('/?motion=off');
  await expect(snow).toHaveCount(0);
  await expect(stars.first()).toHaveCSS('animation-name', 'none');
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
  await expect(page.locator('[data-motion-star="light"]')).toHaveCSS('animation-name', 'none');
});

test('create room reveals each letter in order and keeps the heading while editing', async ({ page }) => {
  await page.goto('/dev/create-room.html');
  const heading = page.getByRole('heading', { name: 'СОЗДАТЬ КОМНАТУ' });
  const letters = heading.locator('span > span');
  await expect(letters).toHaveCount(14);
  await expect(letters.first()).toHaveCSS('animation-delay', '0.04s');
  await expect(letters.last()).toHaveCSS('animation-delay', '0.326s');
  const snow = page.locator('[data-snow]');
  await expect(snow.locator('span')).toHaveCount(12);
  const star = page.locator('[data-motion-star="light"]');
  await expect(star).not.toHaveCSS('animation-name', 'none');
  const keyframes = await star.evaluate((node) => (node.getAnimations()[0]?.effect as KeyframeEffect).getKeyframes());
  const jumps = keyframes.flatMap((frame, index) => {
    const before = keyframes[index - 1];
    return before && before.transform !== frame.transform ? [[before.opacity, frame.opacity]] : [];
  });
  expect(jumps).toEqual([['0', '0'], ['0', '0']]);
  const original = await letters.first().elementHandle();
  await page.getByRole('textbox', { name: 'Название комнаты' }).fill('Семья');
  expect(await letters.first().evaluate((element, before) => element === before, original)).toBe(true);
  await page.getByRole('button', { name: /Далее/ }).click();
  await expect(snow.locator('span')).toHaveCount(12);
  await expect(page.getByRole('heading', { name: 'ПРАВИЛА ИГРЫ' }).locator('span > span').first())
    .toHaveCSS('animation-delay', '0.04s');
});

test('one background snow layer covers different screen sizes and stays behind content', async ({ page }) => {
  for (const [url, width] of [['/dev/join.html', 320], ['/dev/room.html?settings', 390], ['/dev/rooms.html', 430]] as const) {
    await page.setViewportSize({ width, height: 680 });
    await page.goto(url);
    const main = page.getByRole('main');
    const snow = main.locator('[data-snow]');
    await expect(snow).toHaveCount(1);
    await expect(snow).toHaveCSS('z-index', '-1');
    await expect(snow).toHaveAttribute('aria-hidden', 'true');
    expect(await snow.boundingBox()).toEqual(await main.boundingBox());
    await expect(snow.locator('span').first()).toHaveCSS('animation-duration', '39s');
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(width);
  }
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
