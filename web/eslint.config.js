import js from '@eslint/js';
import reactHooks from 'eslint-plugin-react-hooks';
import tseslint from 'typescript-eslint';
import { fsdBoundaries } from './scripts/fsd-boundaries.js';

export default tseslint.config(
  {
    ignores: [
      'dist/',
      'playwright-report/',
      'test-results/',
      'test-results*/',
      'src/shared/api/generated/',
    ],
  },
  js.configs.recommended,
  tseslint.configs.recommended,
  { rules: { curly: ['error', 'all'], 'no-lonely-if': 'error' } },
  {
    files: ['src/**/*.{ts,tsx}'],
    plugins: { 'react-hooks': reactHooks, fsd: { rules: { boundaries: fsdBoundaries } } },
    rules: { ...reactHooks.configs.recommended.rules, 'fsd/boundaries': 'error' },
  },
);
