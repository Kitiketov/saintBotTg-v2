import { useRef, useState } from 'react';

import { apiMessage } from '../../../shared/api';

export function useRoomTask() {
  const [notice, setNotice] = useState('');
  const [error, setError] = useState('');
  const [pending, setPending] = useState(false);
  const busy = useRef(false);

  function clearFeedback() {
    setError('');
    setNotice('');
  }
  function run(task: () => Promise<void>, fallback?: string) {
    if (busy.current) {
      return;
    }
    busy.current = true;
    setPending(true);
    clearFeedback();
    void task()
      .catch((error: unknown) => setError(apiMessage(error, fallback)))
      .finally(() => {
        busy.current = false;
        setPending(false);
      });
  }

  return { busy, pending, notice, error, setNotice, setError, clearFeedback, run };
}
