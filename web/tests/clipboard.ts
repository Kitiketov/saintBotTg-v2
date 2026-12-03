import type { BrowserContext } from '@playwright/test';

export async function prepareClipboard(context: BrowserContext, browser: string) {
  if (browser === 'chromium') {
    await context.grantPermissions(['clipboard-read', 'clipboard-write']);
    return;
  }
  // Playwright WebKit cannot grant these clipboard permissions.
  await context.addInitScript(() => {
    Object.defineProperty(navigator, 'clipboard', {
      value: {
        async writeText(value: string) {
          sessionStorage.setItem('test-clipboard', value);
        },
        async readText() {
          return sessionStorage.getItem('test-clipboard') ?? '';
        },
      },
    });
  });
}
