import { useEffect, useMemo, useState } from 'react'
import {
  ChevronLeft,
  ChevronRight,
} from 'lucide-react'
import {
  formatCellValue,
  isNumericValue,
} from '../../utils/format'

interface ResultTableProps {
  columns: string[]
  rows: Record<string, unknown>[]
}

const PAGE_SIZE = 10

export function ResultTable({
  columns,
  rows,
}: ResultTableProps) {
  const [page, setPage] = useState(1)

  const safeColumns = useMemo(
    () =>
      columns.length > 0
        ? columns
        : Object.keys(rows[0] ?? {}),
    [columns, rows],
  )

  const numericColumns = useMemo(
    () =>
      new Set(
        safeColumns.filter((column) => {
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
      ),
    [rows, safeColumns],
  )

  useEffect(() => {
    setPage(1)
  }, [columns, rows])

  const totalPages = Math.max(
    1,
    Math.ceil(rows.length / PAGE_SIZE),
  )
  const currentPage = Math.min(page, totalPages)
  const startIndex = (currentPage - 1) * PAGE_SIZE
  const visibleRows = rows.slice(
    startIndex,
    startIndex + PAGE_SIZE,
  )

  if (safeColumns.length === 0) {
    return null
  }

  return (
    <div className="overflow-hidden rounded-2xl border border-line bg-white">
      <div className="scrollbar-thin max-h-[440px] overflow-auto">
        <table
          className="min-w-full border-collapse text-left"
          aria-label="查询结果表格"
        >
          <thead className="sticky top-0 z-10 bg-[#faf9fe]">
            <tr>
              {safeColumns.map((column) => (
                <th
                  key={column}
                  scope="col"
                  className="whitespace-nowrap border-b border-line px-3 py-2.5 text-[11px] font-semibold uppercase tracking-wide text-ink-500"
                >
                  {column}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {visibleRows.map((row, rowIndex) => (
              <tr
                key={`${startIndex + rowIndex}-${rowIndex}`}
                className="transition hover:bg-brand-50/40"
              >
                {safeColumns.map((column) => {
                  const text = formatCellValue(row[column])
                  const isNumeric = numericColumns.has(column)

                  return (
                    <td
                      key={column}
                      className={`border-b border-line/70 px-3 py-2.5 align-top text-[13px] text-ink-700 ${
                        isNumeric
                          ? 'text-right tabular-nums'
                          : ''
                      }`}
                    >
                      <span
                        className={`block ${
                          isNumeric
                            ? 'whitespace-nowrap'
                            : 'max-w-[280px] truncate'
                        }`}
                        title={text}
                      >
                        {text}
                      </span>
                    </td>
                  )
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {rows.length > PAGE_SIZE ? (
        <div className="flex flex-wrap items-center justify-between gap-2 border-t border-line px-3 py-2 text-xs text-ink-500">
          <span>
            第 {startIndex + 1}-
            {Math.min(startIndex + PAGE_SIZE, rows.length)} 行，
            共 {rows.length} 行
          </span>
          <div className="flex items-center gap-1">
            <button
              type="button"
              aria-label="上一页"
              className="grid h-7 w-7 place-items-center rounded-lg border border-line text-ink-600 transition hover:bg-brand-50 hover:text-brand-700 disabled:cursor-not-allowed disabled:opacity-40"
              disabled={currentPage === 1}
              onClick={() =>
                setPage((previous) =>
                  Math.max(1, previous - 1),
                )
              }
            >
              <ChevronLeft size={14} />
            </button>
            <span className="min-w-14 text-center font-medium text-ink-700">
              {currentPage} / {totalPages}
            </span>
            <button
              type="button"
              aria-label="下一页"
              className="grid h-7 w-7 place-items-center rounded-lg border border-line text-ink-600 transition hover:bg-brand-50 hover:text-brand-700 disabled:cursor-not-allowed disabled:opacity-40"
              disabled={currentPage === totalPages}
              onClick={() =>
                setPage((previous) =>
                  Math.min(totalPages, previous + 1),
                )
              }
            >
              <ChevronRight size={14} />
            </button>
          </div>
        </div>
      ) : null}
    </div>
  )
}
