import { useEffect, useMemo, useRef, useState } from 'react'
import { BarChart3 } from 'lucide-react'
import {
  echarts,
  type EChartsOption,
} from '../../utils/echarts'
import {
  formatCellValue,
  isNumericValue,
  toFiniteNumber,
} from '../../utils/format'

interface ResultChartProps {
  columns: string[]
  rows: Record<string, unknown>[]
}

const MAX_CHART_ROWS = 20

export function ResultChart({
  columns,
  rows,
}: ResultChartProps) {
  const containerRef =
    useRef<HTMLDivElement | null>(null)

  const numericColumns = useMemo(
    () =>
      columns.filter((column) => {
        const values = rows
          .map((row) => row[column])
          .filter(
            (value) =>
              value !== null &&
              value !== undefined &&
              value !== '',
          )

        return (
          values.length > 0 &&
          values.every((value) => isNumericValue(value))
        )
      }),
    [columns, rows],
  )

  const categoryColumn = useMemo(
    () =>
      columns.find(
        (column) => !numericColumns.includes(column),
      ) ?? null,
    [columns, numericColumns],
  )

  const [metric, setMetric] = useState(
    numericColumns[0] ?? '',
  )

  useEffect(() => {
    if (!numericColumns.includes(metric)) {
      setMetric(numericColumns[0] ?? '')
    }
  }, [metric, numericColumns])

  const chartRows = useMemo(
    () => rows.slice(0, MAX_CHART_ROWS),
    [rows],
  )
  const isChartTruncated = rows.length > MAX_CHART_ROWS

  const option = useMemo<EChartsOption | null>(() => {
    if (!metric || chartRows.length === 0) {
      return null
    }

    const categories = chartRows.map((row, index) =>
      categoryColumn
        ? formatCellValue(row[categoryColumn])
        : `#${index + 1}`,
    )

    const values = chartRows.map(
      (row) => toFiniteNumber(row[metric]) ?? 0,
    )

    const needsRotation = categories.some(
      (category) => category.length > 8,
    )

    return {
      animationDuration: 300,
      grid: {
        top: 24,
        left: 16,
        right: 16,
        bottom: needsRotation ? 58 : 36,
        containLabel: true,
      },
      tooltip: {
        trigger: 'axis',
        axisPointer: {
          type: 'shadow',
        },
      },
      xAxis: {
        type: 'category',
        data: categories,
        axisLine: {
          lineStyle: { color: '#e9e5f1' },
        },
        axisTick: { show: false },
        axisLabel: {
          color: '#776b86',
          fontSize: 11,
          interval: 0,
          rotate: needsRotation ? 28 : 0,
          hideOverlap: true,
        },
      },
      yAxis: {
        type: 'value',
        axisLabel: {
          color: '#776b86',
          fontSize: 11,
        },
        splitLine: {
          lineStyle: { color: '#f0edf6' },
        },
      },
      series: [
        {
          name: metric,
          type: 'bar',
          data: values,
          barMaxWidth: 34,
          itemStyle: {
            color: '#8b5cf6',
            borderRadius: [6, 6, 0, 0],
          },
          emphasis: {
            itemStyle: { color: '#6d28d9' },
          },
        },
      ],
    }
  }, [categoryColumn, chartRows, metric])

  useEffect(() => {
    const container = containerRef.current

    if (!container || !option) {
      return
    }

    const chart = echarts.init(container)
    chart.setOption(option)

    const handleResize = () => chart.resize()
    window.addEventListener('resize', handleResize)

    return () => {
      window.removeEventListener('resize', handleResize)
      chart.dispose()
    }
  }, [option])

  if (numericColumns.length === 0 || rows.length < 2) {
    return null
  }

  return (
    <div className="rounded-2xl border border-line bg-white p-4">
      <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <span className="grid h-8 w-8 place-items-center rounded-lg bg-brand-50 text-brand-600">
            <BarChart3 size={15} />
          </span>
          <div>
            <p className="text-xs font-semibold text-ink-800">
              结果图表
            </p>
            <p className="text-[11px] text-ink-400">
              基于本次查询返回的真实数据
            </p>
          </div>
        </div>
        {numericColumns.length > 1 ? (
          <label className="flex items-center gap-2 text-[11px] text-ink-500">
            指标
            <select
              value={metric}
              onChange={(event) =>
                setMetric(event.target.value)
              }
              className="rounded-lg border border-line bg-white px-2 py-1 text-xs text-ink-700 outline-none focus:border-brand-300"
            >
              {numericColumns.map((column) => (
                <option key={column} value={column}>
                  {column}
                </option>
              ))}
            </select>
          </label>
        ) : null}
      </div>

      <div
        ref={containerRef}
        className="h-64 w-full"
        role="img"
        aria-label="查询结果柱状图"
      />

      {isChartTruncated ? (
        <p className="mt-1 text-[11px] text-ink-400">
          图表仅展示前 {MAX_CHART_ROWS} 行，完整结果请查看下方表格。
        </p>
      ) : null}
    </div>
  )
}
