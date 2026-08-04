import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createTracker, __resetTrackerForTests } from './tracker'
import { pushDataLayerEvent } from './dataLayer'
import { getSessionId, getAnonymousUserId } from './session'
import { SCHEMA_VERSION } from './eventSchema'

describe('session', () => {
  beforeEach(() => {
    sessionStorage.clear()
    localStorage.clear()
  })

  it('creates and reuses session_id and anonymous_user_id', () => {
    const sessionA = getSessionId()
    const sessionB = getSessionId()
    const anonA = getAnonymousUserId()
    const anonB = getAnonymousUserId()

    expect(sessionA).toMatch(/^sess_/)
    expect(sessionA).toBe(sessionB)
    expect(anonA).toMatch(/^anon_/)
    expect(anonA).toBe(anonB)
  })
})

describe('tracker', () => {
  beforeEach(() => {
    sessionStorage.clear()
    localStorage.clear()
    window.dataLayer = []
    __resetTrackerForTests()
    vi.useFakeTimers()
  })

  afterEach(() => {
    __resetTrackerForTests()
    vi.useRealTimers()
    vi.unstubAllGlobals()
  })

  it('batches events instead of sending each mouse move immediately', async () => {
    const fetchMock = vi.fn().mockResolvedValue({ ok: true })
    vi.stubGlobal('fetch', fetchMock)

    const tracker = createTracker({
      batchIntervalMs: 500,
      mousemoveSampleIntervalMs: 150,
      maxBatchSize: 100,
    })
    tracker.start()

    tracker.track('mouse_move', { x_percent: 10, y_percent: 20 })
    tracker.track('mouse_move', { x_percent: 11, y_percent: 21 })
    expect(fetchMock).not.toHaveBeenCalled()
    expect(tracker.getBufferSize()).toBe(2)

    await vi.advanceTimersByTimeAsync(500)

    expect(fetchMock).toHaveBeenCalledTimes(1)
    const [, options] = fetchMock.mock.calls[0] as [string, RequestInit]
    const body = JSON.parse(String(options.body)) as {
      schema_version: string
      events: unknown[]
    }
    expect(body.schema_version).toBe(SCHEMA_VERSION)
    expect(body.events).toHaveLength(2)

    tracker.stop()
  })

  it('samples mouse moves by interval', () => {
    const tracker = createTracker({ mousemoveSampleIntervalMs: 150 })
    tracker.start()

    const target = document.createElement('div')
    target.setAttribute('data-track-id', 'product-image-main')
    document.body.appendChild(target)

    window.dispatchEvent(
      new PointerEvent('pointermove', {
        clientX: 100,
        clientY: 100,
        bubbles: true,
      }),
    )
    window.dispatchEvent(
      new PointerEvent('pointermove', {
        clientX: 110,
        clientY: 110,
        bubbles: true,
      }),
    )

    expect(tracker.getBufferSize()).toBe(1)

    vi.advanceTimersByTime(150)

    window.dispatchEvent(
      new PointerEvent('pointermove', {
        clientX: 120,
        clientY: 120,
        bubbles: true,
      }),
    )

    expect(tracker.getBufferSize()).toBe(2)
    tracker.stop()
  })

  it('accepts add_to_cart from dataLayer', () => {
    const tracker = createTracker()
    tracker.start()

    pushDataLayerEvent({
      event_type: 'add_to_cart',
      track_id: 'add-to-cart-button',
      metadata: { product_id: 'iphone-15-pro', price: 999, quantity: 1 },
    })

    expect(tracker.getBufferSize()).toBe(1)
    tracker.stop()
  })

  it('uses sendBeacon on unload flush', async () => {
    const beacon = vi.fn().mockReturnValue(true)
    vi.stubGlobal('navigator', {
      ...navigator,
      sendBeacon: beacon,
      userAgent: 'vitest',
    })

    const tracker = createTracker()
    tracker.start()
    tracker.track('page_view')
    await tracker.flush('beforeunload', { useBeacon: true })

    expect(beacon).toHaveBeenCalledTimes(1)
    tracker.stop()
  })
})
