type BackButton = {
  show(): void;
  hide(): void;
  onClick(handler: () => void): void;
  offClick(handler: () => void): void;
};

type WebApp = {
  initData?: string;
  isActive?: boolean;
  onEvent?(event: 'activated' | 'deactivated', handler: () => void): void;
  offEvent?(event: 'activated' | 'deactivated', handler: () => void): void;
  ready?(): void;
  expand?(): void;
  openTelegramLink?(url: string): void;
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

export function showTelegramApp() {
  webApp()?.ready?.();
  webApp()?.expand?.();
}

export function openTelegramLink(url: string) {
  const app = webApp();
  if (!app?.openTelegramLink) return false;
  try {
    app.openTelegramLink(url);
    return true;
  } catch {
    return false;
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

export function bindAppActivity(handler: (active: boolean) => void) {
  const app = webApp();
  let telegramActive = app?.isActive !== false;
  const refresh = () => handler(!document.hidden && telegramActive);
  const activate = () => {
    telegramActive = true;
    refresh();
  };
  const deactivate = () => {
    telegramActive = false;
    refresh();
  };
  refresh();
  document.addEventListener('visibilitychange', refresh);
  app?.onEvent?.('activated', activate);
  app?.onEvent?.('deactivated', deactivate);
  return () => {
    document.removeEventListener('visibilitychange', refresh);
    app?.offEvent?.('activated', activate);
    app?.offEvent?.('deactivated', deactivate);
  };
}

export const shareUrl = navigator.share
  ? (url: string) => navigator.share({ url })
  : undefined;
export const copyUrl = (url: string) => navigator.clipboard.writeText(url);
