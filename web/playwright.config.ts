import { defineConfig } from '@playwright/test';

const baseURL = 'http://127.0.0.1:4173';
const browserName = process.env.PLAYWRIGHT_BROWSER === 'webkit' ? 'webkit' : 'chromium';

export default defineConfig({
  testDir: './tests',
  forbidOnly: Boolean(process.env.CI),
  retries: process.env.CI ? 1 : 0,
  use: {
    baseURL,
    browserName,
    channel: browserName === 'chromium' ? process.env.PLAYWRIGHT_CHROMIUM_CHANNEL : undefined,
    locale: 'ru-RU',
    launchOptions: browserName === 'chromium' ? { args: ['--disable-lcd-text'] } : {},
    timezoneId: 'Asia/Yekaterinburg',
    viewport: { width: 426, height: 923 },
    trace: 'retain-on-failure',
  },
  webServer: {
    command: 'pnpm exec vite --host 127.0.0.1 --port 4173 --strictPort',
    url: baseURL,
    reuseExistingServer: !process.env.CI,
  },
});
