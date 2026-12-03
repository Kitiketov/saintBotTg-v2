import { useEffect, useEffectEvent } from 'react';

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

export function useTelegramBack(back: () => void) {
  const onBack = useEffectEvent(() => {
    const dialogs = document.querySelectorAll<HTMLDialogElement>('dialog[open]');
    const dialog = dialogs[dialogs.length - 1];
    if (!dialog) {
      back();
      return;
    }
    if (typeof dialog.requestClose === 'function') dialog.requestClose();
    else if (dialog.dispatchEvent(new Event('cancel', { cancelable: true }))) dialog.close();
  });
  useEffect(() => bindTelegramBack(() => onBack()), []);
}

export async function shareUrl(url: string) {
  const telegramShare = 'https://t.me/share/url?' + new URLSearchParams({ url });
  if (openTelegramLink(telegramShare)) return;
  if (typeof navigator.share === 'function') {
    try {
      await navigator.share({ url });
      return;
    } catch (error) {
      if (!(error instanceof DOMException) || error.name !== 'NotAllowedError') throw error;
    }
  }
  window.open(telegramShare, '_blank', 'noopener,noreferrer');
}
export const copyUrl = (url: string) => navigator.clipboard.writeText(url);
