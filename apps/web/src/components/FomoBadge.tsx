export function FomoBadge({ count = 0 }: { count?: number }) {
  return (
    <p
      data-track-id="fomo-badge"
      data-track-type="badge"
      data-track-zone="product-detail-right-panel"
      className="rounded-md bg-amber-50 px-3 py-2 text-sm text-amber-900"
    >
      {count > 0
        ? `${count} người đang xem sản phẩm này`
        : 'Số người xem realtime sẽ đến từ Hot Path (Layer 6)'}
    </p>
  )
}
