/**
 * Tracking SDK phía client: DOM listener + DataLayer → buffer → HTTP theo batch.
 * Dùng `fetch` khi tab còn sống và `sendBeacon` lúc unload (fail-soft).
 */

import { pushDataLayerEvent, subscribeDataLayer } from './dataLayer'
import {
  SCHEMA_VERSION,
  createBatchId,
  createEventId,
  type DataLayerEvent,
  type EventBatch,
  type EventType,
  type PageInfo,
  type TrackingEvent,
} from './eventSchema'
import {
  getAnonymousUserId,
  getDeviceType,
  getSessionId,
} from './session'

/** Tham số runtime: sampling, batching và endpoint ingestion. */
export type TrackerConfig = {
  ingestionUrl: string
  mousemoveSampleIntervalMs: number
  batchIntervalMs: number
  maxBatchSize: number
  maxBufferSize: number
}

const DEFAULT_CONFIG: TrackerConfig = {
  ingestionUrl:
    import.meta.env.VITE_INGESTION_URL ?? 'http://localhost:8000',
  mousemoveSampleIntervalMs: 150,
  batchIntervalMs: 500,
  maxBatchSize: 100,
  maxBufferSize: 1000,
}

type TrackAttrs = {
  track_id?: string
  track_type?: string
  track_zone?: string
  masked: boolean
}

function resolvePageType(pathname: string): string {
  if (pathname === '/') return 'home'
  if (pathname === '/products') return 'product_list'
  if (pathname.startsWith('/products/')) return 'product_detail'
  if (pathname === '/cart') return 'cart'
  if (pathname === '/checkout') return 'checkout'
  return 'other'
}

/**
 * Lấy `data-track-*` từ ancestor gần nhất có gắn attribute.
 * Vùng mask (`data-track-mask="true"`) bỏ qua tọa độ chi tiết.
 */
function findTrackAttrs(target: EventTarget | null): TrackAttrs {
  if (!(target instanceof Element)) {
    return { masked: false }
  }

  const maskedEl = target.closest('[data-track-mask="true"]')
  if (maskedEl) {
    return { masked: true }
  }

  const tracked = target.closest('[data-track-id]')
  if (!(tracked instanceof HTMLElement)) {
    return { masked: false }
  }

  return {
    track_id: tracked.dataset.trackId,
    track_type: tracked.dataset.trackType,
    track_zone: tracked.dataset.trackZone,
    masked: false,
  }
}

function toPercent(clientX: number, clientY: number): {
  x_percent: number
  y_percent: number
} {
  const width = window.innerWidth || 1
  const height = window.innerHeight || 1
  return {
    x_percent: Number(((clientX / width) * 100).toFixed(2)),
    y_percent: Number(((clientY / height) * 100).toFixed(2)),
  }
}

function currentPageInfo(): PageInfo {
  return {
    page_url: window.location.pathname,
    page_type: resolvePageType(window.location.pathname),
    referrer: document.referrer
      ? new URL(document.referrer, window.location.origin).pathname
      : '',
  }
}

/**
 * Tạo một instance tracker. Trong app nên dùng {@link getTracker}.
 */
export function createTracker(partialConfig: Partial<TrackerConfig> = {}) {
  const config: TrackerConfig = { ...DEFAULT_CONFIG, ...partialConfig }
  const buffer: TrackingEvent[] = []
  let batchTimer: ReturnType<typeof setInterval> | null = null
  let lastMouseSampleAt = 0
  let lastScrollDepth = 0
  let started = false
  let unsubscribeDataLayer: (() => void) | null = null

  const enqueue = (event: TrackingEvent) => {
    buffer.push(event)
    if (buffer.length > config.maxBufferSize) {
      buffer.splice(0, buffer.length - config.maxBufferSize)
    }
    if (buffer.length >= config.maxBatchSize) {
      void flush('max_batch_size')
    }
  }

  const normalizeDataLayerEvent = (event: DataLayerEvent): TrackingEvent => {
    const {
      event_type,
      timestamp,
      track_id,
      track_type,
      track_zone,
      x_percent,
      y_percent,
      metadata,
      ...rest
    } = event

    return {
      event_id: createEventId(),
      event_type,
      timestamp: timestamp ?? Date.now(),
      track_id,
      track_type,
      track_zone,
      x_percent,
      y_percent,
      metadata: {
        ...(metadata ?? {}),
        ...Object.fromEntries(
          Object.entries(rest).filter(
            ([key]) =>
              ![
                'event_type',
                'timestamp',
                'track_id',
                'track_type',
                'track_zone',
                'x_percent',
                'y_percent',
                'metadata',
              ].includes(key),
          ),
        ),
      },
    }
  }

  const buildBatch = (events: TrackingEvent[]): EventBatch => ({
    schema_version: SCHEMA_VERSION,
    batch_id: createBatchId(),
    client_timestamp: Date.now(),
    session: {
      session_id: getSessionId(),
      anonymous_user_id: getAnonymousUserId(),
      user_agent: navigator.userAgent,
      device_type: getDeviceType(),
      viewport_width: window.innerWidth,
      viewport_height: window.innerHeight,
    },
    page: currentPageInfo(),
    events,
  })

  const sendWithFetch = async (batch: EventBatch) => {
    const url = `${config.ingestionUrl.replace(/\/$/, '')}/v1/events/batch`
    try {
      await fetch(url, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(batch),
        keepalive: true,
      })
    } catch {
      // Fail-soft: không làm hỏng UX mua hàng nếu ingestion đang tắt.
    }
  }

  const sendWithBeacon = (batch: EventBatch) => {
    const url = `${config.ingestionUrl.replace(/\/$/, '')}/v1/events/batch`
    try {
      const blob = new Blob([JSON.stringify(batch)], {
        type: 'application/json',
      })
      navigator.sendBeacon(url, blob)
    } catch {
      // Fail-soft cả lúc unload.
    }
  }

  const flush = async (
    _reason: string,
    options: { useBeacon?: boolean } = {},
  ) => {
    if (buffer.length === 0) return

    const events = buffer.splice(0, buffer.length)
    const batch = buildBatch(events)

    if (options.useBeacon) {
      sendWithBeacon(batch)
      return
    }

    await sendWithFetch(batch)
  }

  const track = (
    eventType: EventType,
    partial: Omit<Partial<TrackingEvent>, 'event_id' | 'event_type'> = {},
  ) => {
    enqueue({
      event_id: createEventId(),
      event_type: eventType,
      timestamp: Date.now(),
      ...partial,
    })
  }

  const onClick = (event: MouseEvent) => {
    const attrs = findTrackAttrs(event.target)
    if (attrs.masked) {
      track('click', {
        track_id: 'masked',
        track_type: 'sensitive',
        metadata: { masked: true },
      })
      return
    }

    const coords = toPercent(event.clientX, event.clientY)
    track('click', {
      ...coords,
      track_id: attrs.track_id,
      track_type: attrs.track_type,
      track_zone: attrs.track_zone,
    })
  }

  const onPointerMove = (event: PointerEvent) => {
    const now = Date.now()
    if (now - lastMouseSampleAt < config.mousemoveSampleIntervalMs) {
      return
    }
    lastMouseSampleAt = now

    const attrs = findTrackAttrs(event.target)
    if (attrs.masked) {
      return
    }

    const coords = toPercent(event.clientX, event.clientY)
    track('mouse_move', {
      ...coords,
      track_id: attrs.track_id,
      track_type: attrs.track_type,
      track_zone: attrs.track_zone,
    })
  }

  const onScroll = () => {
    const doc = document.documentElement
    const maxScroll = doc.scrollHeight - window.innerHeight
    if (maxScroll <= 0) return

    const depth = Math.min(
      100,
      Math.round((window.scrollY / maxScroll) * 100),
    )
    if (depth < lastScrollDepth + 25) return
    lastScrollDepth = depth

    track('scroll_depth', {
      metadata: { depth_percent: depth },
    })
  }

  const onBeforeUnload = () => {
    void flush('beforeunload', { useBeacon: true })
  }

  const start = () => {
    if (started || typeof window === 'undefined') return
    started = true

    getSessionId()
    getAnonymousUserId()

    unsubscribeDataLayer = subscribeDataLayer((event) => {
      enqueue(normalizeDataLayerEvent(event))
    })

    window.addEventListener('click', onClick, true)
    window.addEventListener('pointermove', onPointerMove, {
      passive: true,
    })
    window.addEventListener('scroll', onScroll, { passive: true })
    window.addEventListener('beforeunload', onBeforeUnload)

    batchTimer = setInterval(() => {
      void flush('interval')
    }, config.batchIntervalMs)
  }

  const stop = () => {
    if (!started) return
    started = false
    unsubscribeDataLayer?.()
    unsubscribeDataLayer = null
    window.removeEventListener('click', onClick, true)
    window.removeEventListener('pointermove', onPointerMove)
    window.removeEventListener('scroll', onScroll)
    window.removeEventListener('beforeunload', onBeforeUnload)
    if (batchTimer) {
      clearInterval(batchTimer)
      batchTimer = null
    }
  }

  const trackPageView = () => {
    lastScrollDepth = 0
    track('page_view', {
      metadata: {
        page_url: window.location.pathname,
        page_type: resolvePageType(window.location.pathname),
      },
    })
  }

  return {
    start,
    stop,
    track,
    trackPageView,
    flush,
    pushDataLayerEvent,
    getBufferSize: () => buffer.length,
    getConfig: () => ({ ...config }),
  }
}

export type Tracker = ReturnType<typeof createTracker>

let singleton: Tracker | null = null

/** Singleton tracker toàn app (khởi động từ `App` / đổi route). */
export function getTracker(): Tracker {
  if (!singleton) {
    singleton = createTracker()
  }
  return singleton
}

/** Helper test: reset singleton giữa các unit test. */
export function __resetTrackerForTests(): void {
  singleton?.stop()
  singleton = null
}
