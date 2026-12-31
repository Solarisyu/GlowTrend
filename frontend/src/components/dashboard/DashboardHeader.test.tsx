// @vitest-environment jsdom

import {
  afterEach,
  describe,
  expect,
  it,
  vi,
} from 'vitest'
import {
  cleanup,
  fireEvent,
  render,
  screen,
} from '@testing-library/react'
import { makeDashboardResponse } from '../../test/dashboardFixture'
import { DashboardHeader } from './DashboardHeader'

afterEach(cleanup)

describe('DashboardHeader', () => {
  it('展示数据时间范围、历史数据提示并触发刷新', () => {
    const fixture = makeDashboardResponse()
    const onRefresh = vi.fn()

    render(
      <DashboardHeader
        overview={fixture.data.overview}
        generatedAt={fixture.generated_at}
        isRefreshing={false}
        onRefresh={onRefresh}
      />,
    )

    expect(
      screen.getByText(/2008-08-28 至 2023-03-21/),
    ).toBeTruthy()
    expect(
      screen.getByText(
        /历史数据集 · 不代表当前实时市场/,
      ),
    ).toBeTruthy()

    fireEvent.click(
      screen.getByRole('button', { name: /刷新数据/ }),
    )

    expect(onRefresh).toHaveBeenCalledTimes(1)
  })
})
