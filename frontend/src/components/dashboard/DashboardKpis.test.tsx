// @vitest-environment jsdom

import {
  afterEach,
  describe,
  expect,
  it,
} from 'vitest'
import {
  cleanup,
  render,
  screen,
} from '@testing-library/react'
import { makeDashboardResponse } from '../../test/dashboardFixture'
import { DashboardKpis } from './DashboardKpis'

afterEach(cleanup)

describe('DashboardKpis', () => {
  it('展示真实总览指标、有评论产品和无评论产品', () => {
    const overview =
      makeDashboardResponse().data.overview

    render(<DashboardKpis overview={overview} />)

    expect(
      screen.getByLabelText('数据总览指标'),
    ).toBeTruthy()
    expect(screen.getByText('304')).toBeTruthy()
    expect(screen.getByText('8,494')).toBeTruthy()
    expect(screen.getByText('1,094,411')).toBeTruthy()
    expect(screen.getByText('4.2992')).toBeTruthy()
    expect(screen.getByText('有评论产品')).toBeTruthy()
    expect(screen.getByText('2,351')).toBeTruthy()
    expect(screen.getByText('无评论产品')).toBeTruthy()
    expect(screen.getByText('6,143')).toBeTruthy()
  })
})
