type BackButton = {
  show(): void;
  hide(): void;
  onClick(handler: () => void): void;
  offClick(handler: () => void): void;
};

type WebApp = {
  initData?: string;
  ready?(): void;
  expand?(): void;
  BackButton?: BackButton;
};

function webApp() {
  return (window as Window & { Telegram?: { WebApp?: WebApp } }).Telegram?.WebApp;
}

export async function initializeTelegram() {
  if (!webApp() && (!import.meta.env.DEV || location.href.includes('tgWebAppData='))) {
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
  return webApp()?.initData ?? '';
}

export function telegramStartCode() {
  const start = new URLSearchParams(telegramInitData()).get('start_param')?.toUpperCase();
  return start && /^[A-Z2-7]{8}$/.test(start) ? start : undefined;
}

export function showTelegramApp() {
  webApp()?.ready?.();
  webApp()?.expand?.();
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
