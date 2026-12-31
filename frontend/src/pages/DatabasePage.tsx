import {
  CheckCircle2,
  Columns3,
  Database,
  KeyRound,
  LockKeyhole,
  RefreshCw,
  Server,
  Table2,
} from 'lucide-react'
import { PageHeader } from '../components/common/PageHeader'
import { useBackendHealth } from '../hooks/useBackendHealth'

const FUTURE_CAPABILITIES = [
  {
    title: '数据表与视图',
    description: '浏览 Schema 中的表、视图及关系类型。',
    icon: Table2,
  },
  {
    title: '字段与数据类型',
    description: '查看字段名称、数据类型、可空性与顺序。',
    icon: Columns3,
  },
  {
    title: '约束与关系',
    description: '展示主键、外键、唯一约束及其定义。',
    icon: KeyRound,
  },
]

export function DatabasePage() {
  const {
    status,
    service,
    checkedAt,
    refresh,
    baseUrl,
  } = useBackendHealth()

  const online = status === 'online'

  return (
    <div>
      <PageHeader
        eyebrow="Database"
        title="数据库结构"
        description="查看 GlowTrend 连接的 PostgreSQL 元数据。当前后端尚未提供独立的 Schema API，本页先展示清晰的待接入状态。"
      />

      <div className="mb-6 flex items-start gap-3 rounded-2xl border border-brand-200 bg-brand-50/70 p-4 text-sm text-brand-900">
        <Database size={18} className="mt-0.5 shrink-0" />
        <div>
          <p className="font-semibold">
            Schema API 待接入
          </p>
          <p className="mt-1 leading-6 text-brand-800">
            现有 FastAPI 只提供健康检查和聊天接口。本页面不会伪造数据库结构，也不会直接连接 PostgreSQL；后续接入只读元数据接口后，将在这里展示真实的表、视图、字段和约束信息。
          </p>
        </div>
      </div>

      <div className="mb-6 grid gap-4 sm:grid-cols-3">
        {[
          { label: '数据表', icon: Table2 },
          { label: '视图', icon: Columns3 },
          { label: '字段', icon: KeyRound },
        ].map(({ label, icon: Icon }) => (
          <div
            key={label}
            className="rounded-2xl border border-line bg-white p-5 shadow-soft"
          >
            <div className="flex items-center justify-between gap-2">
              <span className="flex items-center gap-2 text-xs font-semibold text-ink-500">
                <Icon
                  size={15}
                  className="text-brand-500"
                />
                {label}
              </span>
              <span className="rounded-full border border-line bg-gray-50 px-2 py-0.5 text-[10px] font-medium text-ink-400">
                待接入
              </span>
            </div>
            <p className="mt-3 text-2xl font-semibold tracking-tight text-ink-300">
              --
            </p>
          </div>
        ))}
      </div>

      <section className="rounded-3xl border border-line bg-white p-6 shadow-card sm:p-8">
        <div className="grid gap-8 lg:grid-cols-[0.95fr_1.05fr] lg:items-start">
          <div>
            <div className="grid h-14 w-14 place-items-center rounded-2xl bg-brand-50 text-brand-600">
              <Database size={25} />
            </div>
            <h2 className="mt-5 text-xl font-semibold tracking-tight text-ink-950">
              Schema Explorer 尚未连接
            </h2>
            <p className="mt-2 text-sm leading-7 text-ink-500">
              后端已有
              get_database_schema
              Agent 工具，但当前 HTTP API
              尚未暴露独立的数据库结构接口。本阶段不新增后端接口，前端先预留展示位置。
            </p>

            <div className="mt-5 rounded-2xl border border-line bg-[#fbfaff] p-4">
              <div className="flex items-center justify-between gap-3">
                <span className="flex items-center gap-2 text-xs font-semibold text-ink-600">
                  <Server
                    size={15}
                    className="text-brand-500"
                  />
                  FastAPI 后端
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
              <div className="mt-3 flex flex-wrap items-center gap-2">
                <span
                  className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[11px] font-semibold ${
                    online
                      ? 'border-emerald-200 bg-emerald-50 text-emerald-700'
                      : status === 'offline'
                        ? 'border-rose-200 bg-rose-50 text-rose-700'
                        : 'border-amber-200 bg-amber-50 text-amber-700'
                  }`}
                >
                  <span
                    className={`h-1.5 w-1.5 rounded-full ${
                      online
                        ? 'bg-emerald-500'
                        : status === 'offline'
                          ? 'bg-rose-500'
                          : 'bg-amber-400'
                    }`}
                  />
                  {online
                    ? '在线'
                    : status === 'offline'
                      ? '离线'
                      : '检查中'}
                </span>
                <span
                  className="truncate text-xs text-ink-400"
                  title={baseUrl}
                >
                  {service || baseUrl}
                </span>
              </div>
              <p className="mt-2 text-[11px] text-ink-400">
                {checkedAt
                  ? `最近检查：${checkedAt.toLocaleTimeString('zh-CN')}`
                  : '正在检查服务状态…'}
              </p>
            </div>

            <div className="mt-4 flex items-start gap-2 rounded-2xl border border-line bg-white p-4 text-xs leading-6 text-ink-500">
              <LockKeyhole
                size={15}
                className="mt-1 shrink-0 text-brand-500"
              />
              <p>
                浏览器不直接连接 PostgreSQL，也不执行
                SQL。所有数据查询通过 FastAPI Agent
                完成，动态 SQL 继续经过只读安全校验和业务语义校验。
              </p>
            </div>
          </div>

          <div>
            <p className="text-[10px] font-semibold uppercase tracking-[0.2em] text-brand-600">
              Planned data
            </p>
            <h3 className="mt-1 text-lg font-semibold tracking-tight text-ink-950">
              接入后将展示
            </h3>
            <ul className="mt-5 space-y-3">
              {FUTURE_CAPABILITIES.map(
                ({ title, description, icon: Icon }) => (
                  <li
                    key={title}
                    className="flex gap-3 rounded-2xl border border-line bg-[#fcfbff] p-4"
                  >
                    <span className="grid h-9 w-9 shrink-0 place-items-center rounded-xl bg-white text-brand-600 shadow-soft">
                      <Icon size={17} />
                    </span>
                    <div>
                      <p className="text-sm font-semibold text-ink-800">
                        {title}
                      </p>
                      <p className="mt-1 text-xs leading-6 text-ink-500">
                        {description}
                      </p>
                    </div>
                  </li>
                ),
              )}
            </ul>

            <div className="mt-5 flex items-start gap-2 rounded-2xl border border-dashed border-line bg-[#fbfaff] p-4 text-xs leading-6 text-ink-500">
              <CheckCircle2
                size={15}
                className="mt-1 shrink-0 text-emerald-500"
              />
              <p>
                页面不包含任何编造的表名、字段名或统计数字。待后端提供真实
                Schema 接口后，再替换为实际元数据。
              </p>
            </div>
          </div>
        </div>
      </section>
    </div>
  )
}
