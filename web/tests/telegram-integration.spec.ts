import { devices, expect, test } from '@playwright/test';
import type { Page } from '@playwright/test';

const roomId = 'c5690444-43c5-45a9-a550-533d8503fd10';
const uuid = /^[\da-f]{8}-(?:[\da-f]{4}-){3}[\da-f]{12}$/i;
const user = { id: 'b6f852be-e054-4e8d-a304-e3d56697c674', display_name: 'Мария' };
const settings = { budget_min: null, budget_max: null, currency: 'RUB', exchange_date: null, exchange_type: 'together' };
const room = {
  id: roomId, name: 'Праздник', status: 'registration', settings,
  my_membership: { id: user.id, user_id: user.id, display_name: user.display_name, role: 'member', participates: true, status: 'active', wishlist_filled: false },
  stats: { participants: 2, wishlists_filled: 0, gifts_ready: 0 },
  assignment: null,
  capabilities: { edit_wishlist: true, leave_room: true },
};

async function telegram(page: Page, startCode?: string) {
  const initData = startCode ? 'start_param=' + startCode + '&hash=test-fixture' : 'hash=test-fixture';
  await page.addInitScript((data) => {
    Object.defineProperty(window, 'Telegram', { value: { WebApp: { initData: data } } });
  }, initData);
  await page.route('**/api/v1/auth/telegram', async (route) => {
    expect(route.request().method()).toBe('POST');
    expect(route.request().postDataJSON()).toEqual({ init_data: initData });
    await route.fulfill({ json: user });
  });
}

test('distinguishes an organizer from players while waiting for the draw', async ({ page }) => {
  await telegram(page);
  const organizer = { ...room.my_membership, role: 'admin', participates: false, telegram_username: 'maria_example' };
  await page.route('**/api/v1/rooms/' + roomId, (route) => route.fulfill({ json: {
    ...room, my_membership: organizer, stats: { ...room.stats, participants: 0 },
    capabilities: { start_draw: false },
  } }));
  await page.route('**/api/v1/rooms/' + roomId + '/members', (route) => route.fulfill({ json: [organizer] }));

  await page.goto('/rooms/' + roomId);
  await expect(page.getByText('0 игроков', { exact: true })).toBeVisible();
  await expect(page.getByText('Для жеребьёвки нужно хотя бы 2 игрока.')).toBeVisible();
  await expect(page.getByRole('button', { name: 'Начать жеребьёвку' })).toHaveCount(0);
  await page.getByRole('button', { name: 'Состав комнаты' }).click();
  const members = page.getByRole('list', { name: 'Список участников' });
  await expect(members.getByRole('listitem')).toHaveCount(1);
  await expect(members.getByRole('listitem')).toContainText('Организатор · не участвует в обмене');
  await expect(members.getByRole('link', { name: '@maria_example' }))
    .toHaveAttribute('href', 'https://t.me/maria_example?profile');
});

test('opens the revealed recipient Telegram profile from the Mini App', async ({ page }) => {
  await telegram(page);
  await page.addInitScript(() => {
    window.addEventListener('DOMContentLoaded', () => {
      Object.assign((window as unknown as { Telegram: { WebApp: object } }).Telegram.WebApp, {
        openTelegramLink: (url: string) => { document.documentElement.dataset.openedProfile = url; },
      });
    });
  });
  await page.route('**/api/v1/rooms/' + roomId, (route) => route.fulfill({ json: {
    ...room, status: 'active', assignment: { revealed: true, gift_ready: false },
  } }));
  await page.route('**/api/v1/rooms/' + roomId + '/assignment/recipient', (route) => route.fulfill({ json: {
    recipient: { id: '36ed7083-f0e6-4b6a-9b48-4c314448e8ac', display_name: 'Илья' },
    recipient_telegram_username: 'ilya_example', wishlist: { items: [], comment: null },
    gift_ready: false, revealed_at: '2026-12-03T08:00:00Z',
  } }));
  await page.goto('/rooms/' + roomId + '?screen=recipient');
  await page.getByRole('link', { name: '@ilya_example' }).click();
  await expect(page.locator('html')).toHaveAttribute('data-opened-profile', 'https://t.me/ilya_example?profile');
});

test('lets the organizer leave and rejoin the exchange before the draw', async ({ page }) => {
  await telegram(page);
  let participates = true;
  const changes: boolean[] = [];
  const organizer = { ...room.my_membership, role: 'admin' };
  await page.route('**/api/v1/rooms/' + roomId, (route) => route.fulfill({ json: {
    ...room,
    my_membership: { ...organizer, participates },
    stats: { ...room.stats, participants: participates ? 2 : 1 },
    capabilities: { set_participation: true, start_draw: participates },
  } }));
  await page.route('**/api/v1/rooms/' + roomId + '/participation', (route) => {
    expect(route.request().method()).toBe('PATCH');
    participates = route.request().postDataJSON().participates;
    changes.push(participates);
    return route.fulfill({ json: { ...organizer, participates } });
  });

  await page.goto('/rooms/' + roomId);
  const toggle = page.getByRole('switch', { name: 'Участвую в обмене' });
  const start = page.getByRole('button', { name: 'Начать жеребьёвку' });
  await expect(toggle).toBeChecked();
  await toggle.click();
  await expect(toggle).not.toBeChecked();
  await expect(page.getByText('1 игрок', { exact: true })).toBeVisible();
  await expect(start).toHaveCount(0);
  await toggle.click();
  await expect(toggle).toBeChecked();
  await expect(start).toBeVisible();
  expect(changes).toEqual([false, true]);
});

test('corrects rejected room settings and copies the Telegram invitation link', async ({ page, context }) => {
  await telegram(page);
  await context.grantPermissions(['clipboard-read', 'clipboard-write']);
  let submissions = 0;
  const keys: string[] = [];
  await page.route('**/api/v1/rooms', async (route) => {
    expect(route.request().method()).toBe('POST');
    const key = route.request().headers()['idempotency-key'] ?? '';
    expect(key).toMatch(uuid);
    keys.push(key);
    submissions++;
    const body = route.request().postDataJSON();
    expect(body.name).toBe('Праздник');
    expect(body.settings.budget_min).toBe(4);
    if (submissions === 1) {
      await route.fulfill({ status: 422, json: { detail: [{ loc: ['body', 'settings'], msg: 'Invalid budget' }] } });
      return;
    }
    expect(body.settings.budget_max).toBe(10);
    await route.fulfill({ status: 201, json: room });
  });
  const invitation = { code: 'A5EA7C2D', share_url: 'https://t.me/EnvironmentFixtureBot?startapp=A5EA7C2D', expires_at: null };
  await page.route('**/api/v1/rooms/' + roomId + '/invitation', (route) => route.fulfill({ json: invitation }));
  await page.goto('/rooms/new');
  await page.getByRole('textbox', { name: 'Название комнаты' }).fill('Праздник');
  const next = page.getByRole('button', { name: /Далее/ });
  await next.click();
  const min = page.getByRole('textbox', { name: 'Минимальный бюджет' });
  const max = page.getByRole('textbox', { name: 'Максимальный бюджет' });
  await min.fill('4');
  await max.fill('0');
  await expect(next).toBeDisabled();
  expect(submissions).toBe(0);
  await max.fill('5');
  await next.click();
  await expect(page.getByRole('alert')).toContainText('Проверь');
  await page.getByRole('button', { name: 'Исправить данные' }).click();
  await expect(min).toBeFocused();
  await expect(max).toHaveValue('5');
  await max.fill('10');
  await next.click();
  await expect(page.locator('code')).toHaveText(invitation.code);
  expect(new Set(keys).size).toBe(2);
  await page.getByRole('button', { name: 'Скопировать ссылку' }).click();
  await expect(page.getByRole('status')).toHaveText('Ссылка скопирована.');
  expect(await page.evaluate(() => navigator.clipboard.readText())).toBe(invitation.share_url);
});

test('replays a room creation after a lost response and retries the invitation separately', async ({ page }) => {
  await telegram(page);
  const keys: string[] = [];
  await page.route('**/api/v1/rooms', (route) => {
    const key = route.request().headers()['idempotency-key'] ?? '';
    expect(key).toMatch(uuid);
    keys.push(key);
    return keys.length === 1 ? route.abort('connectionreset') : route.fulfill({ status: 201, json: room });
  });
  let invitationRequests = 0;
  const invitation = { code: 'A5EA7C2D', share_url: 'https://t.me/EnvironmentFixtureBot?startapp=A5EA7C2D', expires_at: null };
  await page.route('**/api/v1/rooms/' + roomId + '/invitation', (route) => {
    invitationRequests++;
    return invitationRequests === 1 ? route.abort('connectionreset') : route.fulfill({ json: invitation });
  });

  await page.goto('/rooms/new');
  await page.getByRole('textbox', { name: 'Название комнаты' }).fill('Праздник');
  const next = page.getByRole('button', { name: /Далее/ });
  await next.click();
  for (let attempt = 0; attempt < 2; attempt++) {
    await next.click();
    await expect(page.getByRole('alert')).toContainText('Не удалось завершить создание комнаты.');
  }
  await next.click();
  await expect(page.locator('code')).toHaveText(invitation.code);
  expect(keys).toEqual([keys[0], keys[0]]);
  expect(invitationRequests).toBe(2);
});

test.describe('mobile Telegram launch without the bridge script', () => {
  const { viewport, deviceScaleFactor, isMobile, hasTouch, userAgent } = devices['Pixel 7'];
  test.use({ viewport, deviceScaleFactor, isMobile, hasTouch, userAgent });

  test('authenticates with the signed payload in the launch fragment', async ({ page }) => {
    const code = 'A5EA7C2D';
    const initData = 'user=%7B%22first_name%22%3A%22A%2BB%22%7D&start_param=' + code + '&hash=test-fixture';
    const fragment = new URLSearchParams({ tgWebAppData: initData, tgWebAppPlatform: 'android' });
    await page.route('https://telegram.org/js/telegram-web-app.js', (route) => route.abort());
    await page.route('**/api/v1/auth/telegram', (route) => {
      expect(route.request().postDataJSON()).toEqual({ init_data: initData });
      return route.fulfill({ json: user });
    });
    await page.route('**/api/v1/invitations/' + code + '/preview', (route) => route.fulfill({
      json: { name: room.name, settings, can_join: false },
    }));

    await page.goto('/#' + fragment);
    await expect(page.getByRole('heading', { name: room.name })).toBeVisible();
    await expect(page.getByRole('status')).toHaveText('Вступление недоступно');
    await expect(page.getByRole('button', { name: /Далее/ })).toBeDisabled();
  });
});

test('joins with a Telegram launch code and saves wishes through the API', async ({ page }) => {
  const code = 'A5EA7C2D';
  await telegram(page, code);
  await page.route('**/api/v1/invitations/' + code + '/preview', (route) => route.fulfill({
    json: { name: room.name, settings, can_join: true },
  }));
  await page.route('**/api/v1/rooms/join', async (route) => {
    expect(route.request().postDataJSON()).toEqual({ code });
    await route.fulfill({ json: room });
  });
  await page.route('**/api/v1/rooms/' + roomId, (route) => route.fulfill({ json: room }));
  await page.route('**/api/v1/rooms/' + roomId + '/wishlist/me', async (route) => {
    expect(route.request().method()).toBe('PATCH');
    expect(route.request().postDataJSON()).toEqual({ comment: 'Люблю книги' });
    await route.fulfill({ json: { comment: 'Люблю книги', items: [] } });
  });

  await page.goto('/');
  await expect(page.getByRole('textbox', { name: 'Твоё имя' })).toHaveValue(user.display_name);
  await page.getByRole('button', { name: /Далее/ }).click();
  await page.getByRole('textbox', { name: 'Комментарий для Санты' }).fill('Люблю книги');
  await page.getByRole('button', { name: 'Сохранить и войти' }).click();
  await expect(page.getByRole('heading', { name: 'Комната Праздник' })).toBeVisible();
  await expect(page).toHaveURL(new RegExp('/rooms/' + roomId + '$'));
});

test('opens a bot wishlist link, keeps the draft on API failure and retries', async ({ page }) => {
  await telegram(page);
  await page.route('**/api/v1/rooms/' + roomId, (route) => route.fulfill({ json: room }));
  let failed = false;
  await page.route('**/api/v1/rooms/' + roomId + '/wishlist/me', async (route) => {
    if (route.request().method() === 'GET') {
      await route.fulfill({ json: { comment: 'До правки', items: [] } });
      return;
    }
    expect(route.request().postDataJSON()).toEqual({ comment: 'После правки' });
    if (!failed) {
      failed = true;
      await route.fulfill({ status: 503, json: { code: 'unavailable', message: 'Temporary failure' } });
    } else await route.fulfill({ json: { comment: 'После правки', items: [] } });
  });

  await page.goto('/?room_id=' + roomId + '&screen=wishlist');
  const comment = page.getByRole('textbox', { name: 'Комментарий для Санты' });
  await expect(comment).toHaveValue('До правки');
  await comment.fill('После правки');
  await page.getByRole('button', { name: 'Сохранить', exact: true }).click();
  await expect(page.getByRole('alert')).toHaveText('Не удалось выполнить действие. Попробуй ещё раз.');
  await expect(comment).toHaveValue('После правки');
  await page.getByRole('button', { name: 'Сохранить', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'Комната Праздник' })).toBeVisible();
});

test('uploads gift photos before saving the item and releases an unattached upload on failure', async ({ page }) => {
  await telegram(page);
  await page.route('**/api/v1/rooms/' + roomId, (route) => route.fulfill({ json: room }));
  await page.route('**/api/v1/rooms/' + roomId + '/wishlist/me', (route) => route.fulfill({
    json: { comment: null, items: [] },
  }));
  const photoId = '0265d19c-99a0-4bfe-a0eb-046ad4df2dea';
  const photo = { id: photoId, url: '/photo.png', mime_type: 'image/png', size_bytes: 68 };
  let saved = false;
  await page.route('**/api/v1/media', async (route) => {
    expect(route.request().headers()['content-type']).toContain('multipart/form-data; boundary=');
    expect(route.request().postData()).toContain('filename="photo.png"');
    await route.fulfill({ status: 201, json: photo });
  });
  const removed = page.waitForRequest((request) => request.method() === 'DELETE' && request.url().endsWith('/media/' + photoId));
  await page.route('**/api/v1/media/' + photoId, (route) => route.fulfill({ status: 204 }));
  await page.route('**/api/v1/rooms/' + roomId + '/wishlist/items', async (route) => {
    const body = route.request().postDataJSON();
    expect(body).toMatchObject({ title: 'Книга', media_ids: [photoId] });
    if (!saved) {
      saved = true;
      await route.fulfill({ status: 413, json: { code: 'request_too_large', message: 'Too large' } });
    } else await route.fulfill({ status: 201, json: { ...body, id: photoId, position: 0, media: [photo] } });
  });

  await page.goto('/?room_id=' + roomId + '&screen=wishlist');
  await page.getByRole('button', { name: 'Добавить подарок' }).click();
  const editor = page.getByRole('dialog');
  await editor.getByRole('textbox', { name: /Название подарка/ }).fill('Книга');
  await editor.locator('input[type=file]').setInputFiles({
    name: 'photo.png', mimeType: 'image/png',
    buffer: Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+a+FoAAAAASUVORK5CYII=', 'base64'),
  });
  await editor.getByRole('button', { name: 'Сохранить' }).click();
  await removed;
  await expect(editor.getByRole('alert')).toHaveText('Данные слишком объёмные.');
  await expect(editor.getByRole('textbox', { name: /Название подарка/ })).toHaveValue('Книга');
  await editor.getByRole('button', { name: 'Сохранить' }).click();
  await expect(editor).toBeHidden();
  await expect(page.getByText('Книга', { exact: true })).toBeVisible();
});

test('replays a gift creation with the same key and uploaded photo after a lost response', async ({ page }) => {
  await telegram(page);
  await page.route('**/api/v1/rooms/' + roomId, (route) => route.fulfill({ json: room }));
  await page.route('**/api/v1/rooms/' + roomId + '/wishlist/me', (route) => route.fulfill({
    json: { comment: null, items: [] },
  }));
  const photoId = '0265d19c-99a0-4bfe-a0eb-046ad4df2dea';
  const photo = { id: photoId, url: '/photo.png', mime_type: 'image/png', size_bytes: 68 };
  let uploads = 0;
  let deletions = 0;
  await page.route('**/api/v1/media', (route) => {
    uploads++;
    return route.fulfill({ status: 201, json: photo });
  });
  await page.route('**/api/v1/media/' + photoId, (route) => {
    deletions++;
    return route.fulfill({ status: 204 });
  });
  const keys: string[] = [];
  await page.route('**/api/v1/rooms/' + roomId + '/wishlist/items', (route) => {
    const key = route.request().headers()['idempotency-key'] ?? '';
    expect(key).toMatch(uuid);
    keys.push(key);
    const body = route.request().postDataJSON();
    expect(body).toMatchObject({ title: 'Книга', media_ids: [photoId] });
    return keys.length === 1 ? route.abort('connectionreset')
      : route.fulfill({ status: 201, json: { ...body, id: photoId, position: 0, media: [photo] } });
  });

  await page.goto('/?room_id=' + roomId + '&screen=wishlist');
  await page.getByRole('button', { name: 'Добавить подарок' }).click();
  const editor = page.getByRole('dialog');
  await editor.getByRole('textbox', { name: /Название подарка/ }).fill('Книга');
  await editor.locator('input[type=file]').setInputFiles({
    name: 'photo.png', mimeType: 'image/png', buffer: Buffer.from('synthetic image content'),
  });
  const save = editor.getByRole('button', { name: 'Сохранить' });
  await save.click();
  await expect(editor.getByRole('alert')).toBeVisible();
  await save.click();
  await expect(editor).toBeHidden();
  await expect(page.getByText('Книга', { exact: true })).toBeVisible();
  expect(keys).toEqual([keys[0], keys[0]]);
  expect(uploads).toBe(1);
  expect(deletions).toBe(0);
});
