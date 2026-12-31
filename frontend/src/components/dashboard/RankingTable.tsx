import type { ReactNode } from 'react'

export interface RankingColumn<T> {
  key: string
  header: string
  align?: 'left' | 'right'
  render: (item: T) => ReactNode
}

interface RankingTableProps<T> {
  items: T[]
  columns: RankingColumn<T>[]
  rowKey: (item: T) => string
  ariaLabel: string
  emptyLabel?: string
}

export function RankingTable<T>({
  items,
  columns,
  rowKey,
  ariaLabel,
  emptyLabel = '当前条件下暂无数据',
}: RankingTableProps<T>) {
  if (items.length === 0) {
    return (
      <div className="rounded-2xl border border-dashed border-line bg-[#fbfaff] px-4 py-10 text-center text-sm text-ink-400">
        {emptyLabel}
      </div>
    )
  }

  return (
    <div className="scrollbar-thin overflow-x-auto rounded-2xl border border-line">
      <table
        className="min-w-full border-collapse text-left"
        aria-label={ariaLabel}
      >
        <thead className="bg-[#faf9fe]">
          <tr>
            <th
              scope="col"
              className="w-12 border-b border-line px-3 py-2.5 text-[11px] font-semibold uppercase tracking-wide text-ink-400"
            >
              #
            </th>
            {columns.map((column) => (
              <th
                key={column.key}
                scope="col"
                className={`whitespace-nowrap border-b border-line px-3 py-2.5 text-[11px] font-semibold uppercase tracking-wide text-ink-500 ${
                  column.align === 'right'
                    ? 'text-right'
                    : ''
                }`}
              >
                {column.header}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {items.map((item, index) => (
            <tr
              key={rowKey(item)}
              className="border-b border-line/70 transition last:border-b-0 hover:bg-brand-50/35"
            >
              <td className="px-3 py-3 text-xs font-semibold tabular-nums text-ink-400">
                {index + 1}
              </td>
              {columns.map((column) => (
                <td
                  key={column.key}
                  className={`px-3 py-3 align-top text-[13px] text-ink-700 ${
                    column.align === 'right'
                      ? 'text-right tabular-nums'
                      : ''
                  }`}
                >
                  {column.render(item)}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
