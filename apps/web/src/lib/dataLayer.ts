/**
 * Cầu DataLayer nhẹ giữa UI và Tracking SDK.
 * Component đẩy sự kiện nghiệp vụ; tracker subscribe và đưa vào buffer.
 */

import type { DataLayerEvent } from './eventSchema'

type DataLayerListener = (event: DataLayerEvent) => void

declare global {
  interface Window {
    dataLayer: DataLayerEvent[]
  }
}

const listeners = new Set<DataLayerListener>()

function ensureDataLayer(): DataLayerEvent[] {
  if (!window.dataLayer) {
    window.dataLayer = []
  }
  return window.dataLayer
}

/** Đẩy sự kiện nghiệp vụ vào `window.dataLayer` và thông báo subscriber. */
export function pushDataLayerEvent(event: DataLayerEvent): void {
  const layer = ensureDataLayer()
  const enriched: DataLayerEvent = {
    ...event,
    timestamp: event.timestamp ?? Date.now(),
  }
  layer.push(enriched)
  listeners.forEach((listener) => listener(enriched))
}

/**
 * Đăng ký lắng nghe push DataLayer.
 * @returns Hàm hủy đăng ký.
 */
export function subscribeDataLayer(listener: DataLayerListener): () => void {
  ensureDataLayer()
  listeners.add(listener)
  return () => {
    listeners.delete(listener)
  }
}
