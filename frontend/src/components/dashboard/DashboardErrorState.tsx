import {
  AlertTriangle,
  RefreshCw,
} from 'lucide-react'

interface DashboardErrorStateProps {
  message: string
  onRetry: () => void
}

export function DashboardErrorState({
  message,
  onRetry,
}: DashboardErrorStateProps) {
  return (
    <div
      role="alert"
      className="flex flex-col items-center justify-center rounded-3xl border border-rose-200 bg-rose-50/60 px-6 py-14 text-center"
    >
      <div className="grid h-12 w-12 place-items-center rounded-2xl bg-white text-rose-600 shadow-soft">
        <AlertTriangle size={22} />
      </div>
      <h2 className="mt-4 text-base font-semibold text-ink-950">
        Dashboard 数据加载失败
      </h2>
      <p className="mt-2 max-w-lg text-sm leading-6 text-ink-500">
        {message}
      </p>
      <button
        type="button"
        className="mt-5 inline-flex items-center gap-2 rounded-xl bg-brand-600 px-4 py-2.5 text-sm font-semibold text-white shadow-soft transition hover:bg-brand-700"
        onClick={onRetry}
      >
        <RefreshCw size={15} />
        重试
      </button>
    </div>
  )
}
