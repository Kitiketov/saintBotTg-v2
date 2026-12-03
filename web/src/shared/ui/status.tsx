import { Link } from 'react-router';

export function Status({ message, retry, busy }: { message: string; retry?: () => void; busy?: boolean }) {
  return (
    <div className="app-status">
      <p role={busy ? 'status' : 'alert'}>{message}</p>
      {retry && <button type="button" onClick={retry}>Повторить</button>}
      {!busy && <Link to="/">На главную</Link>}
    </div>
  );
}
