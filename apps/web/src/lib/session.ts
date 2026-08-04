/**
 * Helper định danh phiên cho sự kiện clickstream.
 * `session_id` lưu ở sessionStorage; `anonymous_user_id` lưu ở localStorage.
 */

const SESSION_KEY = 'session_id'
const ANON_KEY = 'anonymous_user_id'

function createId(prefix: string): string {
  return `${prefix}_${crypto.randomUUID()}`
}

/** Trả về session id của tab hiện tại; tạo mới nếu chưa có. */
export function getSessionId(): string {
  const existing = sessionStorage.getItem(SESSION_KEY)
  if (existing) return existing

  const created = createId('sess')
  sessionStorage.setItem(SESSION_KEY, created)
  return created
}

/** Trả về anonymous user id ổn định giữa các lần truy cập. */
export function getAnonymousUserId(): string {
  const existing = localStorage.getItem(ANON_KEY)
  if (existing) return existing

  const created = createId('anon')
  localStorage.setItem(ANON_KEY, created)
  return created
}

/** Phân loại thiết bị thô theo chiều rộng viewport. */
export function getDeviceType(): 'desktop' | 'mobile' | 'tablet' {
  const width = window.innerWidth
  if (width < 768) return 'mobile'
  if (width < 1024) return 'tablet'
  return 'desktop'
}
