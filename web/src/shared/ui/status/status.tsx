import { Link } from 'react-router';

import type { StatusProps } from './model/types';

export function Status({ message, retry, busy }: StatusProps) {
  return (
    <div className="app-status">
      <p role={busy ? 'status' : 'alert'}>{message}</p>
      {retry && (
        <button type="button" onClick={retry}>
          Повторить
        </button>
      )}
      {!busy && <Link to="/">На главную</Link>}
    </div>
  );
}
