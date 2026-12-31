import { useEffect, useRef } from 'react'
import type { EChartsOption } from '../../utils/echarts'
import { echarts } from '../../utils/echarts'

interface EChartProps {
  option: EChartsOption
  className?: string
  ariaLabel: string
}

export function EChart({
  option,
  className = 'h-80 w-full',
  ariaLabel,
}: EChartProps) {
  const containerRef =
    useRef<HTMLDivElement | null>(null)

  useEffect(() => {
    const container = containerRef.current

    if (!container) {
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

  return (
    <div
      ref={containerRef}
      className={className}
      role="img"
      aria-label={ariaLabel}
    />
  )
}
