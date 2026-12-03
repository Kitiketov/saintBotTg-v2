import type { MouseEventHandler } from 'react';

export function dialogTrigger(open: () => void): MouseEventHandler<HTMLButtonElement> {
  return (event) => {
    // Safari can leave a pointer-activated button unfocused before showModal().
    event.currentTarget.focus({ preventScroll: true });
    open();
  };
}
