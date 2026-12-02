type BackButton = {
  show(): void;
  hide(): void;
  onClick(handler: () => void): void;
  offClick(handler: () => void): void;
};

type WebApp = {
  initData?: string;
  platform?: string;
  ready?(): void;
  expand?(): void;
  isVersionAtLeast?(version: string): boolean;
  setHeaderColor?(color: string): void;
  requestFullscreen?(): void;
  BackButton?: BackButton;
};

// Keep Telegram's launch data across SPA navigation, including when its script cannot load.
const launchFragment = location.hash.slice(1);
const launchParams = new URLSearchParams(launchFragment.slice(launchFragment.indexOf('?') + 1));
const launchInitData = launchParams.get('tgWebAppData') ?? '';

function webApp() {
  return (window as Window & { Telegram?: { WebApp?: WebApp } }).Telegram?.WebApp;
}

export async function initializeTelegram() {
  if (!webApp() && (!import.meta.env.DEV || launchInitData)) {
    await new Promise<void>((resolve) => {
      const script = document.createElement('script');
      script.src = 'https://telegram.org/js/telegram-web-app.js';
      const timeout = window.setTimeout(() => {
        script.remove();
        resolve();
      }, 5000);
      script.onload = script.onerror = () => {
        window.clearTimeout(timeout);
        resolve();
      };
      document.head.append(script);
    });
  }
}

export function telegramInitData() {
  return webApp()?.initData || launchInitData;
}

export function telegramStartCode() {
  const start = new URLSearchParams(telegramInitData()).get('start_param')?.toUpperCase();
  return start && /^[A-Z2-7]{8}$/.test(start) ? start : undefined;
}

export function showTelegramApp(headerColor: string) {
  const app = webApp();
  app?.ready?.();
  app?.expand?.();
  if (!app || !['android', 'android_x', 'ios'].includes(app.platform ?? '')) return;
  if (app.isVersionAtLeast?.('8.0') === false) return;

  try {
    if (headerColor) app.setHeaderColor?.(headerColor);
    app.requestFullscreen?.();
  } catch {
    // The expanded viewport remains available on clients that reject fullscreen.
  }
}

export function bindTelegramBack(handler?: () => void) {
  const button = webApp()?.BackButton;
  if (!button) return;
  if (!handler) {
    button.hide();
    return;
  }
  button.onClick(handler);
  button.show();
  return () => {
    button.offClick(handler);
    button.hide();
  };
}

export const shareCode = navigator.share
  ? (text: string) => navigator.share({ text })
  : undefined;
export const copyCode = (code: string) => navigator.clipboard.writeText(code);
