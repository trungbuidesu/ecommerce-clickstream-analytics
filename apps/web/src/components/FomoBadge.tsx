import { useEffect, useState } from 'react'

const POLL_MS = 3000
const DEFAULT_PAGE_TYPE = 'product_detail'

function fomoUrl(pageType: string): string {
  const base = import.meta.env.VITE_FOMO_API_URL?.replace(/\/$/, '') ?? '/api/fomo'
  return `${base}/v1/fomo/active-users?page_type=${encodeURIComponent(pageType)}`
}

export function FomoBadge({
  pageType = DEFAULT_PAGE_TYPE,
}: {
  pageType?: string
}) {
  const [count, setCount] = useState(0)

  useEffect(() => {
    let cancelled = false

    const poll = async () => {
      try {
        const response = await fetch(fomoUrl(pageType))
        if (!response.ok) return
        const body = (await response.json()) as { active_users?: number }
        if (!cancelled && typeof body.active_users === 'number') {
          setCount(body.active_users)
        }
      } catch {
        // Graceful degrade: keep last count / zero; do not crash Product Detail
      }
    }

    void poll()
    const timer = window.setInterval(() => {
      void poll()
    }, POLL_MS)

    return () => {
      cancelled = true
      window.clearInterval(timer)
    }
  }, [pageType])

  return (
    <p
      data-track-id="fomo-badge"
      data-track-type="badge"
      data-track-zone="product-detail-right-panel"
      className="rounded-md bg-amber-50 px-3 py-2 text-sm text-amber-900"
    >
      {count > 0
        ? pageType === 'product_detail'
          ? `${count} người đang xem các trang product detail`
          : `${count} người đang xem trang loại này`
        : 'Số người xem realtime sẽ đến từ Hot Path (Layer 6)'}
    </p>
  )
}
