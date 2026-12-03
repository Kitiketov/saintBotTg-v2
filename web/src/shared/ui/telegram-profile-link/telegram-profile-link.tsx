import { openTelegramLink } from '../../platform';
import type { TelegramProfileLinkProps } from './model/types';

export function TelegramProfileLink({ username, className }: TelegramProfileLinkProps) {
  const url = `https://t.me/${encodeURIComponent(username)}?profile`;
  return (
    <a
      className={className}
      href={url}
      target="_blank"
      rel="noreferrer"
      onClick={(event) => {
        if (openTelegramLink(url)) {
          event.preventDefault();
        }
      }}
    >
      @{username}
    </a>
  );
}
