/**
 * Hợp đồng dữ liệu clickstream phía client (schema_version 1.0).
 * Kiểu dùng chung cho Tracking SDK → payload batch gửi Ingestion.
 */

export const SCHEMA_VERSION = '1.0'

/** Các loại sự kiện được phép phát sinh từ cửa hàng demo. */
export type EventType =
  | 'page_view'
  | 'mouse_move'
  | 'click'
  | 'product_impression'
  | 'product_view'
  | 'add_to_cart'
  | 'remove_from_cart'
  | 'checkout_start'
  | 'checkout_submit'
  | 'scroll_depth'
  | 'product_card_hover'
  | 'image_hover'

/** Sự kiện đã chuẩn hóa, nằm trong buffer client trước khi flush. */
export type TrackingEvent = {
  event_id: string
  event_type: EventType
  timestamp: number
  x_percent?: number
  y_percent?: number
  track_id?: string
  track_type?: string
  track_zone?: string
  metadata?: Record<string, unknown>
}

/** Khối session gắn vào mọi batch gửi đi. */
export type SessionInfo = {
  session_id: string
  anonymous_user_id: string
  user_id_hash?: string
  user_agent?: string
  device_type: 'desktop' | 'mobile' | 'tablet'
  viewport_width: number
  viewport_height: number
}

/** Ngữ cảnh trang tại thời điểm flush. */
export type PageInfo = {
  page_url: string
  page_type: string
  referrer: string
}

/** Payload POST tới `/v1/events/batch`. */
export type EventBatch = {
  schema_version: string
  batch_id: string
  client_timestamp: number
  session: SessionInfo
  page: PageInfo
  events: TrackingEvent[]
}

/**
 * Sự kiện nghiệp vụ đẩy qua DataLayer từ UI.
 * Các key thừa được tracker gộp vào `metadata`.
 */
export type DataLayerEvent = {
  event_type: EventType
  timestamp?: number
  track_id?: string
  track_type?: string
  track_zone?: string
  x_percent?: number
  y_percent?: number
  metadata?: Record<string, unknown>
  [key: string]: unknown
}

export function createEventId(): string {
  return `evt_${crypto.randomUUID()}`
}

export function createBatchId(): string {
  return `batch_${crypto.randomUUID()}`
}
