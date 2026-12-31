import { useCallback, useEffect, useState } from 'react'
import {
  API_BASE_URL,
  checkHealth,
} from '../services/api'

export type BackendHealthStatus =
  | 'checking'
  | 'online'
  | 'offline'

export function useBackendHealth() {
  const [status, setStatus] =
    useState<BackendHealthStatus>('checking')
  const [service, setService] = useState('')
  const [checkedAt, setCheckedAt] = useState<Date | null>(
    null,
  )

  const refresh = useCallback(async () => {
    setStatus('checking')

    try {
      const health = await checkHealth()
      setStatus(health.status === 'ok' ? 'online' : 'offline')
      setService(health.service)
    } catch {
      setStatus('offline')
      setService('')
    } finally {
      setCheckedAt(new Date())
    }
  }, [])

  useEffect(() => {
    void refresh()

    const intervalId = window.setInterval(() => {
      void refresh()
    }, 60_000)

    return () => window.clearInterval(intervalId)
  }, [refresh])

  return {
    status,
    service,
    checkedAt,
    refresh,
    baseUrl: API_BASE_URL,
  }
}
