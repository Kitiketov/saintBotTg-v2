export function TelegramProfileLink({ username, className }: { username: string; className?: string }) {
  return (
    <a className={className} href={`https://t.me/${encodeURIComponent(username)}?profile`}
      target="_blank" rel="noreferrer">
      @{username}
    </a>
  );
}
