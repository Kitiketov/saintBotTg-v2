import { openTelegramLink } from '../../shared/platform';

export function TelegramProfileLink({ username, className }: { username: string; className?: string }) {
  const url = `https://t.me/${encodeURIComponent(username)}?profile`;
  return (
    <a className={className} href={url} target="_blank" rel="noreferrer"
      onClick={(event) => { if (openTelegramLink(url)) event.preventDefault(); }}>
      @{username}
    </a>
  );
}
