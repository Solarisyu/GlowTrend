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
import { DashboardErrorState } from './DashboardErrorState'

afterEach(cleanup)

describe('DashboardErrorState', () => {
  it('展示错误信息并支持重试', () => {
    const onRetry = vi.fn()

    render(
      <DashboardErrorState
        message="服务暂时不可用"
        onRetry={onRetry}
      />,
    )

    expect(screen.getByRole('alert')).toBeTruthy()
    expect(
      screen.getByText('服务暂时不可用'),
    ).toBeTruthy()

    fireEvent.click(
      screen.getByRole('button', { name: /重试/ }),
    )

    expect(onRetry).toHaveBeenCalledTimes(1)
  })
})
