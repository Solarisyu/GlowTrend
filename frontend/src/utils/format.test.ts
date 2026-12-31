import {
  describe,
  expect,
  it,
} from 'vitest'
import {
  buildConversationTitle,
  formatCellValue,
  getValidationFlag,
  isNumericValue,
  toFiniteNumber,
  truncateText,
} from './format'

describe('format utilities', () => {
  it('识别数值字段', () => {
    expect(isNumericValue(4.25)).toBe(true)
    expect(isNumericValue('4.25')).toBe(true)
    expect(isNumericValue('  ')).toBe(false)
    expect(isNumericValue('CLINIQUE')).toBe(false)
    expect(isNumericValue(null)).toBe(false)
    expect(toFiniteNumber('12.5')).toBe(12.5)
    expect(toFiniteNumber('N/A')).toBeNull()
  })

  it('格式化表格单元格', () => {
    expect(formatCellValue(null)).toBe('—')
    expect(formatCellValue(undefined)).toBe('—')
    expect(formatCellValue(true)).toBe('true')
    expect(formatCellValue('CLINIQUE')).toBe('CLINIQUE')
    expect(formatCellValue({ a: 1 })).toBe('{"a":1}')
  })

  it('截断过长文本', () => {
    expect(truncateText('  hello   world  ', 8)).toBe(
      'hello wo…',
    )
    expect(truncateText('short', 10)).toBe('short')
    expect(
      buildConversationTitle(
        '问'.repeat(40),
      ),
    ).toBe(`${'问'.repeat(28)}…`)
  })

  it('读取校验标记', () => {
    expect(
      getValidationFlag(
        { security_validated: true },
        'security_validated',
      ),
    ).toBe(true)
    expect(getValidationFlag({}, 'business_validated')).toBeNull()
    expect(
      getValidationFlag({ business_validated: 'yes' }, 'business_validated'),
    ).toBeNull()
  })
})
