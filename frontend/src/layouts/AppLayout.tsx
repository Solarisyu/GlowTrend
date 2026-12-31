import { useEffect, useState } from 'react'
import type { LucideIcon } from 'lucide-react'
import {
  Database,
  History,
  LayoutDashboard,
  Menu,
  RefreshCw,
  Sparkles,
  Table2,
  X,
} from 'lucide-react'
import {
  Link,
  NavLink,
  Outlet,
  useLocation,
} from 'react-router-dom'
import { useBackendHealth } from '../hooks/useBackendHealth'

interface NavItem {
  to: string
  label: string
  icon: LucideIcon
}

const NAV_ITEMS: NavItem[] = [
  { to: '/', label: 'Overview', icon: LayoutDashboard },
  { to: '/analyst', label: 'AI Analyst', icon: Sparkles },
  { to: '/results', label: 'Query Results', icon: Table2 },
  { to: '/history', label: 'Query History', icon: History },
  { to: '/database', label: 'Database', icon: Database },
]

const STATUS_STYLES = {
  checking: {
    dot: 'bg-amber-400',
    label: '正在检查后端',
    text: 'text-ink-500',
  },
  online: {
    dot: 'bg-emerald-500',
    label: '后端服务在线',
    text: 'text-emerald-700',
  },
  offline: {
    dot: 'bg-rose-500',
    label: '后端服务离线',
    text: 'text-rose-700',
  },
} as const

export function AppLayout() {
  const [mobileOpen, setMobileOpen] = useState(false)
  const location = useLocation()
  const {
    status,
    service,
    refresh,
    baseUrl,
  } = useBackendHealth()

  useEffect(() => {
    setMobileOpen(false)
  }, [location.pathname])

  const statusStyle = STATUS_STYLES[status]

  return (
    <div className="min-h-screen bg-canvas">
      {mobileOpen ? (
        <button
          type="button"
          aria-label="关闭导航"
          className="fixed inset-0 z-40 bg-ink-950/25 backdrop-blur-[2px] lg:hidden"
          onClick={() => setMobileOpen(false)}
        />
      ) : null}

      <aside
        className={`fixed inset-y-0 left-0 z-50 flex w-64 flex-col border-r border-line bg-white transition-transform duration-200 lg:translate-x-0 ${
          mobileOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        <div className="flex h-20 items-center justify-between px-5">
          <Link
            to="/"
            className="flex items-center gap-3 rounded-xl outline-none focus-visible:ring-2 focus-visible:ring-brand-300"
            onClick={() => setMobileOpen(false)}
          >
            <span className="grid h-10 w-10 place-items-center rounded-2xl bg-brand-600 text-white shadow-soft">
              <Sparkles size={19} strokeWidth={2.2} />
            </span>
            <span>
              <span className="block text-lg font-bold tracking-tight text-ink-950">
                GlowTrend
              </span>
              <span className="block text-[10px] font-semibold uppercase tracking-[0.16em] text-ink-400">
                Beauty Intelligence
              </span>
            </span>
          </Link>
          <button
            type="button"
            aria-label="关闭导航"
            className="grid h-9 w-9 place-items-center rounded-xl text-ink-500 transition hover:bg-gray-50 hover:text-ink-900 lg:hidden"
            onClick={() => setMobileOpen(false)}
          >
            <X size={18} />
          </button>
        </div>

        <nav className="flex-1 space-y-1 overflow-y-auto px-3 pb-4 pt-2">
          <p className="px-3 pb-2 text-[10px] font-semibold uppercase tracking-[0.2em] text-ink-400">
            Workspace
          </p>
          {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              end={to === '/'}
              className={({ isActive }) =>
                `group flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition ${
                  isActive
                    ? 'bg-brand-50 text-brand-700'
                    : 'text-ink-600 hover:bg-gray-50 hover:text-ink-900'
                }`
              }
            >
              {({ isActive }) => (
                <>
                  <span
                    className={`grid h-8 w-8 place-items-center rounded-lg transition ${
                      isActive
                        ? 'bg-white text-brand-600 shadow-soft'
                        : 'text-ink-400 group-hover:text-ink-700'
                    }`}
                  >
                    <Icon size={17} />
                  </span>
                  <span>{label}</span>
                  {isActive ? (
                    <span className="ml-auto h-1.5 w-1.5 rounded-full bg-brand-500" />
                  ) : null}
                </>
              )}
            </NavLink>
          ))}
        </nav>

        <div className="p-3">
          <div className="rounded-2xl border border-line bg-[#fbfaff] p-4">
            <div className="flex items-center justify-between gap-2">
              <span
                className={`flex items-center gap-2 text-xs font-semibold ${statusStyle.text}`}
              >
                <span
                  className={`h-2 w-2 rounded-full ${statusStyle.dot} ${
                    status === 'checking'
                      ? 'animate-pulse'
                      : ''
                  }`}
                />
                {statusStyle.label}
              </span>
              <button
                type="button"
                aria-label="刷新后端状态"
                className="grid h-7 w-7 place-items-center rounded-lg text-ink-400 transition hover:bg-white hover:text-brand-600"
                onClick={() => void refresh()}
              >
                <RefreshCw
                  size={13}
                  className={
                    status === 'checking'
                      ? 'animate-spin'
                      : ''
                  }
                />
              </button>
            </div>
            <p
              className="mt-2 truncate text-[11px] text-ink-400"
              title={baseUrl}
            >
              {service || baseUrl}
            </p>
          </div>
          <p className="mt-3 px-2 text-[11px] leading-5 text-ink-400">
            Local development MVP
            <br />
            历史保存在当前浏览器
          </p>
        </div>
      </aside>

      <div className="flex min-w-0 flex-1 flex-col lg:pl-64">
        <header className="sticky top-0 z-30 flex h-16 items-center justify-between border-b border-line bg-white/85 px-4 backdrop-blur lg:hidden">
          <button
            type="button"
            aria-label="打开导航"
            className="grid h-9 w-9 place-items-center rounded-xl text-ink-600 transition hover:bg-gray-50"
            onClick={() => setMobileOpen(true)}
          >
            <Menu size={20} />
          </button>
          <Link
            to="/"
            className="flex items-center gap-2 text-base font-bold tracking-tight text-ink-950"
          >
            <span className="grid h-8 w-8 place-items-center rounded-xl bg-brand-600 text-white">
              <Sparkles size={15} />
            </span>
            GlowTrend
          </Link>
          <span className="w-9" />
        </header>

        <main className="mx-auto w-full max-w-[1440px] flex-1 px-4 py-6 sm:px-6 lg:px-8 lg:py-8">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
