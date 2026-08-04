import { render, screen } from '@testing-library/react'
import { describe, expect, it, beforeEach, afterEach, vi } from 'vitest'
import App from './App'
import { __resetTrackerForTests } from './lib/tracker'

describe('App', () => {
  beforeEach(() => {
    sessionStorage.clear()
    localStorage.clear()
    window.history.pushState({}, '', '/')
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: true }))
    __resetTrackerForTests()
  })

  afterEach(() => {
    __resetTrackerForTests()
    vi.unstubAllGlobals()
  })

  it('renders shop brand on home route', () => {
    render(<App />)
    expect(screen.getAllByText(/clickstream shop/i).length).toBeGreaterThan(0)
  })
})
