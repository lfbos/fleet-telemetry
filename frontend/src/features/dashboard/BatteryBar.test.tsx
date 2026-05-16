import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import { BatteryBar } from './BatteryBar'

describe('BatteryBar', () => {
  it('renders no-telemetry placeholder when pct is null', () => {
    render(<BatteryBar pct={null} />)
    expect(screen.getByText('no telemetry')).toBeInTheDocument()
  })

  it('renders the percentage label', () => {
    render(<BatteryBar pct={78} />)
    expect(screen.getByText('78%')).toBeInTheDocument()
  })

  it('clamps values above 100', () => {
    render(<BatteryBar pct={150} />)
    expect(screen.getByText('100%')).toBeInTheDocument()
  })

  it('clamps values below 0', () => {
    render(<BatteryBar pct={-5} />)
    expect(screen.getByText('0%')).toBeInTheDocument()
  })

  it.each([
    { pct: 80, expected: 'bg-emerald-500' },
    { pct: 35, expected: 'bg-amber-500' },
    { pct: 10, expected: 'bg-rose-500' },
  ])('uses $expected fill for $pct%', ({ pct, expected }) => {
    render(<BatteryBar pct={pct} />)
    const fill = screen.getByLabelText(/battery/i)
    expect(fill.className).toContain(expected)
  })
})
