import { Link } from 'react-router-dom'
import { useCart } from '../cart/useCart'
import { CartSummary } from '../components/CartSummary'
import { pushDataLayerEvent } from '../lib/dataLayer'

export function Cart() {
  const { items, removeItem } = useCart()

  return (
    <div className="grid gap-6 lg:grid-cols-[1fr_280px]">
      <section className="space-y-4">
        <h1 className="text-2xl font-semibold">Giỏ hàng</h1>
        {items.length === 0 ? (
          <p className="text-slate-600">Giỏ hàng đang trống.</p>
        ) : (
          items.map((item) => (
            <div
              key={`${item.productId}-${item.variant}`}
              className="flex items-center justify-between rounded-lg border border-slate-200 bg-white p-4"
            >
              <div>
                <p className="font-medium">{item.name}</p>
                <p className="text-sm text-slate-500">
                  {item.variant} × {item.quantity}
                </p>
              </div>
              <div className="flex items-center gap-4">
                <p>${(item.price * item.quantity).toFixed(2)}</p>
                <button
                  type="button"
                  data-track-id="remove-from-cart"
                  data-track-type="secondary-cta"
                  data-track-zone="cart-page"
                  className="text-sm text-slate-600 underline"
                  onClick={() => {
                    removeItem(item.productId, item.variant)
                    pushDataLayerEvent({
                      event_type: 'remove_from_cart',
                      track_id: 'remove-from-cart',
                      track_type: 'secondary-cta',
                      track_zone: 'cart-page',
                      metadata: {
                        product_id: item.productId,
                        variant: item.variant,
                        quantity: item.quantity,
                      },
                    })
                  }}
                >
                  Xóa
                </button>
              </div>
            </div>
          ))
        )}
      </section>
      <div className="space-y-4">
        <CartSummary />
        <Link
          to="/checkout"
          data-track-id="checkout-button"
          data-track-type="primary-cta"
          data-track-zone="cart-page"
          className="block rounded-md bg-slate-900 px-4 py-3 text-center text-sm font-medium text-white"
          onClick={() =>
            pushDataLayerEvent({
              event_type: 'checkout_start',
              track_id: 'checkout-button',
              track_type: 'primary-cta',
              track_zone: 'cart-page',
            })
          }
        >
          Thanh toán
        </Link>
      </div>
    </div>
  )
}
