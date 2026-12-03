let generation = 0;
let controller = new AbortController();
let recovery: 'idle' | 'recovering' | 'paused' = 'idle';
const listeners = new Set<() => void>();

export const sessionVersion = () => generation;
export const sessionSignal = () => controller.signal;
export const sessionRecoveryPaused = () => recovery === 'paused';

export function subscribeToSession(listener: () => void) {
  listeners.add(listener);
  return () => {
    listeners.delete(listener);
  };
}

export function expireSession(version: number) {
  if (version !== generation) {
    return;
  }
  recovery = recovery === 'recovering' ? 'paused' : 'recovering';
  resetSession();
}

export function confirmSession(version: number) {
  if (version === generation && recovery === 'recovering') {
    recovery = 'idle';
  }
}

export function retrySession() {
  recovery = 'recovering';
  resetSession();
}

function resetSession() {
  const previous = controller;
  generation++;
  controller = new AbortController();
  previous.abort();
  listeners.forEach((listener) => listener());
}
