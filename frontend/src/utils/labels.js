export const SEARCH_MODES = [
  { value: 'simple', label: 'Standard Search' },
  { value: 'semantic', label: 'Context-Aware Search' },
  { value: 'hybrid', label: 'Combined Search' },
  { value: 'hybrid_rerank', label: 'Precision Ranked Search' },
];

export function formatSearchMode(strategy) {
  const found = SEARCH_MODES.find((m) => m.value === strategy);
  return found ? found.label : strategy;
}
