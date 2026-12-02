import { useState } from 'react';
import type { ComponentPropsWithoutRef, CSSProperties } from 'react';

import styles from './code-input.module.css';

type CodeInputProps = Omit<ComponentPropsWithoutRef<'input'>, 'onChange' | 'type' | 'value'> & {
  length: number;
  value: string;
  onValueChange: (value: string) => void;
};

function codeCharacters(text: string) {
  return text.replace(/[^a-z0-9]/gi, '').toUpperCase();
}

export function CodeInput({ length, value, onValueChange, ...inputProps }: CodeInputProps) {
  const [caret, setCaret] = useState(value.length);
  const gridStyle = { '--code-length': length } as CSSProperties;

  return (
    <div className={styles.field} style={gridStyle}>
      <div className={styles.cells} aria-hidden="true">
        {Array.from({ length }, (_, index) => (
          <span key={index} data-code-cell="" data-active={index === Math.min(caret, length - 1)}>
            {value[index]}
          </span>
        ))}
      </div>
      <input
        {...inputProps}
        className={styles.input}
        type="text"
        value={value}
        autoCapitalize="characters"
        autoComplete="off"
        autoCorrect="off"
        spellCheck={false}
        onChange={(event) => {
          const input = event.currentTarget;
          const nextValue = codeCharacters(input.value).slice(0, length);
          const nextCaret = Math.min(nextValue.length, codeCharacters(input.value.slice(0, input.selectionStart ?? undefined)).length);
          if (input.value !== nextValue) {
            input.value = nextValue;
            input.setSelectionRange(nextCaret, nextCaret);
          }
          onValueChange(nextValue);
          setCaret(nextCaret);
        }}
        onSelect={(event) => setCaret(event.currentTarget.selectionStart ?? value.length)}
        onClick={(event) => {
          if (event.detail !== 1) return;
          const input = event.currentTarget;
          const cells = Array.from(input.parentElement?.querySelectorAll('[data-code-cell]') ?? []);
          const index = cells.findIndex((cell) => event.clientX < cell.getBoundingClientRect().right);
          const position = index < 0 ? value.length : Math.min(index, value.length);
          input.setSelectionRange(position, position);
          setCaret(position);
        }}
        onPaste={(event) => {
          const pasted = codeCharacters(event.clipboardData.getData('text'));
          if (pasted.length !== length) return;
          event.preventDefault();
          event.currentTarget.value = pasted;
          event.currentTarget.setSelectionRange(length, length);
          onValueChange(pasted);
          setCaret(length);
        }}
      />
    </div>
  );
}
