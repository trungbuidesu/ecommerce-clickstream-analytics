import { useCart } from '../cart/useCart'

export function CartSummary() {
  const { items, total } = useCart()

  return (
    <div
      data-track-id="cart-summary"
      data-track-type="summary"
      data-track-zone="cart-page"
      className="rounded-lg border border-slate-200 bg-white p-4"
    >
      <h2 className="mb-3 text-lg font-semibold">Tóm tắt đơn hàng</h2>
      <p className="text-sm text-slate-600">{items.length} mặt hàng</p>
      <p className="mt-2 text-xl font-semibold">${total.toFixed(2)}</p>
    </div>
  )
}
