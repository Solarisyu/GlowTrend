import type { SecondaryCategoryItem } from '../../types/api'
import { formatNumber } from '../../utils/format'
import { formatRating } from '../../utils/dashboard'

export function CategoryTable({
  items,
}: {
  items: SecondaryCategoryItem[]
}) {
  if (items.length === 0) {
    return (
      <div className="rounded-2xl border border-dashed border-line bg-[#fbfaff] px-4 py-10 text-center text-sm text-ink-400">
        暂无二级品类评论分布数据
      </div>
    )
  }

  return (
    <div className="scrollbar-thin overflow-x-auto rounded-2xl border border-line">
      <table
        className="min-w-full border-collapse text-left"
        aria-label="二级品类评论分布明细"
      >
        <thead className="bg-[#faf9fe]">
          <tr>
            {[
              '二级品类',
              '产品数',
              '有评论产品',
              '评论数',
              '平均评分',
            ].map((header, index) => (
              <th
                key={header}
                scope="col"
                className={`whitespace-nowrap border-b border-line px-3 py-2.5 text-[11px] font-semibold uppercase tracking-wide text-ink-500 ${
                  index > 0 ? 'text-right' : ''
                }`}
              >
                {header}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {items.map((item) => (
            <tr
              key={item.secondary_category}
              className="border-b border-line/70 transition last:border-b-0 hover:bg-brand-50/35"
            >
              <td className="px-3 py-2.5 text-[13px] font-medium text-ink-800">
                {item.secondary_category}
              </td>
              <td className="px-3 py-2.5 text-right text-[13px] tabular-nums text-ink-700">
                {formatNumber(item.product_count)}
              </td>
              <td className="px-3 py-2.5 text-right text-[13px] tabular-nums text-ink-700">
                {formatNumber(
                  item.reviewed_product_count,
                )}
              </td>
              <td className="px-3 py-2.5 text-right text-[13px] tabular-nums text-ink-700">
                {formatNumber(item.review_count)}
              </td>
              <td className="px-3 py-2.5 text-right text-[13px] font-semibold tabular-nums text-ink-800">
                {formatRating(item.avg_rating)}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
