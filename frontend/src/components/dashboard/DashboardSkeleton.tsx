export function DashboardSkeleton() {
  return (
    <div
      className="space-y-6"
      aria-busy="true"
      aria-label="正在加载 Dashboard 数据"
    >
      <div className="rounded-3xl border border-line bg-white p-6 shadow-card">
        <div className="h-3 w-28 animate-pulse rounded bg-brand-50" />
        <div className="mt-4 h-7 w-64 animate-pulse rounded-lg bg-gray-100" />
        <div className="mt-3 h-4 w-full max-w-2xl animate-pulse rounded bg-gray-100" />
        <div className="mt-5 flex gap-2">
          <div className="h-7 w-48 animate-pulse rounded-full bg-gray-100" />
          <div className="h-7 w-56 animate-pulse rounded-full bg-gray-100" />
        </div>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {[0, 1, 2, 3].map((item) => (
          <div
            key={item}
            className="rounded-3xl border border-line bg-white p-6 shadow-soft"
          >
            <div className="h-10 w-10 animate-pulse rounded-xl bg-brand-50" />
            <div className="mt-5 h-3 w-20 animate-pulse rounded bg-gray-100" />
            <div className="mt-3 h-9 w-32 animate-pulse rounded-lg bg-gray-100" />
            <div className="mt-3 h-3 w-40 animate-pulse rounded bg-gray-100" />
          </div>
        ))}
      </div>

      {[0, 1].map((item) => (
        <div
          key={item}
          className="rounded-3xl border border-line bg-white p-6 shadow-card"
        >
          <div className="h-5 w-40 animate-pulse rounded bg-gray-100" />
          <div className="mt-5 h-72 animate-pulse rounded-2xl bg-[#fbfaff]" />
        </div>
      ))}
    </div>
  )
}
