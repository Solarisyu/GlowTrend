import type { TrendGranularity } from '../types/api'

export function formatRating(
  value: number | null | undefined,
  digits = 4,
): string {
  if (
    value === null ||
    value === undefined ||
    !Number.isFinite(value)
  ) {
    return '—'
  }

  return value.toFixed(digits)
}

export function formatPercent(
  value: number | null | undefined,
  digits = 2,
): string {
  if (
    value === null ||
    value === undefined ||
    !Number.isFinite(value)
  ) {
    return '—'
  }

  return `${value.toFixed(digits)}%`
}

export function formatTrendPeriod(
  periodStart: string,
  granularity: TrendGranularity,
): string {
  if (granularity === 'year') {
    return periodStart.slice(0, 4)
  }

  return periodStart.slice(0, 7)
}

export function formatCompactNumber(value: number): string {
  return new Intl.NumberFormat('zh-CN', {
    notation: 'compact',
    maximumFractionDigits: 1,
  }).format(value)
}
