import type { RulesDraft } from './types';

function parseBudget(value: string) {
  const normalized = value.replace(/\s/g, '').replace(',', '.');
  if (!normalized) {
    return null;
  }
  return /^\d+(?:\.\d+)?$/.test(normalized) ? Number(normalized) : NaN;
}

export function validateBudget(draft: Pick<RulesDraft, 'min' | 'max'>) {
  const min = parseBudget(draft.min);
  const max = parseBudget(draft.max);
  const invalidMin = min !== null && !Number.isFinite(min);
  const invalidMax = max !== null && !Number.isFinite(max);
  const inverted = min !== null && max !== null && min > max && !invalidMin && !invalidMax;
  let budgetError = '';
  if (invalidMin || invalidMax) {
    budgetError = 'Укажи бюджет числом от нуля.';
  } else if (inverted) {
    budgetError = 'Минимальный бюджет должен быть не больше максимального.';
  }
  return { min, max, invalidMin, invalidMax, inverted, budgetError };
}
