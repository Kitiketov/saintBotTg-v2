type BackButton = {
  show(): void;
  hide(): void;
  onClick(handler: () => void): void;
  offClick(handler: () => void): void;
};

export type WebApp = {
  initData?: string;
  ready?(): void;
  expand?(): void;
  openTelegramLink?(url: string): void;
  BackButton?: BackButton;
};
