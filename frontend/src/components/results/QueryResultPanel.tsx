import {
  lazy,
  Suspense,
} from 'react'
import {
  AlertTriangle,
  CheckCircle2,
  Database,
  Shield,
  ShieldAlert,
  ShieldCheck,
  Table2,
} from 'lucide-react'
import type { QueryRecord } from '../../types/api'
import {
  formatNumber,
  getValidationFlag,
  isNumericValue,
} from '../../utils/format'
import { ResultTable } from './ResultTable'
import { SqlBlock } from './SqlBlock'

const ResultChart = lazy(() =>
  import('./ResultChart').then((module) => ({
    default: module.ResultChart,
  })),
)

interface QueryResultPanelProps {
  record: QueryRecord
  index?: number
  defaultSqlOpen?: boolean
}

function ValidationPill({
  label,
  state,
}: {
  label: string
  state: boolean | null
}) {
  const styles =
    state === true
      ? 'border-emerald-200 bg-emerald-50 text-emerald-700'
      : state === false
        ? 'border-rose-200 bg-rose-50 text-rose-700'
        : 'border-line bg-gray-50 text-ink-500'

  const Icon =
    state === true
      ? ShieldCheck
      : state === false
        ? ShieldAlert
        : Shield

  const text =
    state === true
      ? '通过'
      : state === false
        ? '未通过'
        : '未提供'

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[11px] font-semibold ${styles}`}
    >
      <Icon size={13} />
      {label}：{text}
    </span>
  )
}

export function QueryResultPanel({
  record,
  index,
  defaultSqlOpen = true,
}: QueryResultPanelProps) {
  const columns =
    record.columns.length > 0
      ? record.columns
      : Object.keys(record.rows[0] ?? {})

  const securityState = getValidationFlag(
    record.validation,
    'security_validated',
  )
  const businessState = getValidationFlag(
    record.validation,
    'business_validated',
  )
  const revalidated = getValidationFlag(
    record.validation,
    'revalidated_before_execution',
  )

  const canRenderChart =
    record.rows.length >= 2 &&
    columns.some((column) => {
      const values = record.rows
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
    })

  return (
    <section className="rounded-3xl border border-line bg-white p-4 shadow-soft sm:p-5">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
        <div className="flex items-center gap-3">
          <span className="grid h-9 w-9 place-items-center rounded-xl bg-brand-50 text-brand-600">
            <Table2 size={17} />
          </span>
          <div>
            <p className="text-sm font-semibold text-ink-950">
              查询结果
              {index !== undefined ? ` #${index + 1}` : ''}
            </p>
            <p className="mt-0.5 text-xs text-ink-400">
              {formatNumber(record.row_count)} 行 ·{' '}
              {columns.length} 个字段
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <ValidationPill
            label="SQL 安全校验"
            state={securityState}
          />
          <ValidationPill
            label="业务校验"
            state={businessState}
          />
          {revalidated === true ? (
            <span className="inline-flex items-center gap-1.5 rounded-full border border-brand-200 bg-brand-50 px-2.5 py-1 text-[11px] font-semibold text-brand-700">
              <ShieldCheck size={13} />
              执行前已复核
            </span>
          ) : null}
          {record.truncated ? (
            <span className="inline-flex items-center gap-1.5 rounded-full border border-amber-200 bg-amber-50 px-2.5 py-1 text-[11px] font-semibold text-amber-700">
              <AlertTriangle size={13} />
              已截断
              {record.row_limit !== null
                ? ` · 上限 ${record.row_limit} 行`
                : ''}
            </span>
          ) : (
            <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-200 bg-emerald-50 px-2.5 py-1 text-[11px] font-semibold text-emerald-700">
              <CheckCircle2 size={13} />
              未截断
            </span>
          )}
        </div>
      </div>

      <div className="mt-4 space-y-3">
        <SqlBlock
          sql={record.sql}
          defaultOpen={defaultSqlOpen}
        />

        {columns.length > 0 ? (
          <div className="flex flex-wrap items-center gap-2 text-xs">
            <span className="text-ink-400">查询字段</span>
            {columns.map((column) => (
              <code
                key={column}
                className="rounded-lg bg-[#faf9fe] px-2 py-1 font-mono text-[11px] text-ink-600"
              >
                {column}
              </code>
            ))}
          </div>
        ) : null}

        {canRenderChart ? (
          <Suspense
            fallback={
              <div className="h-64 animate-pulse rounded-2xl border border-line bg-[#fbfaff]" />
            }
          >
            <ResultChart
              columns={columns}
              rows={record.rows}
            />
          </Suspense>
        ) : null}

        {record.rows.length > 0 ? (
          <ResultTable
            columns={columns}
            rows={record.rows}
          />
        ) : (
          <div className="flex flex-col items-center justify-center rounded-2xl border border-dashed border-line bg-[#fbfaff] px-4 py-10 text-center">
            <Database
              size={22}
              className="text-ink-300"
            />
            <p className="mt-3 text-sm font-semibold text-ink-700">
              查询已执行，但没有返回数据行
            </p>
            <p className="mt-1 text-xs text-ink-400">
              当前筛选条件或聚合结果为空。
            </p>
          </div>
        )}
      </div>
    </section>
  )
}
