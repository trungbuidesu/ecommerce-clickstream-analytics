/**
 * CTA chính: cập nhật giỏ hàng và đẩy `add_to_cart` vào DataLayer.
 */

import type { Product } from '../data/catalog'
import { useCart } from '../cart/useCart'
import { pushDataLayerEvent } from '../lib/dataLayer'

type Props = {
  product: Product
  variant: string
  quantity: number
}

export function AddToCartButton({ product, variant, quantity }: Props) {
  const { addItem } = useCart()

  return (
    <button
      type="button"
      data-track-id="add-to-cart-button"
      data-track-type="primary-cta"
      data-track-zone="product-detail-right-panel"
      className="w-full rounded-md bg-slate-900 px-4 py-3 text-sm font-medium text-white hover:bg-slate-800"
      onClick={() => {
        addItem(product, variant, quantity)
        pushDataLayerEvent({
          event_type: 'add_to_cart',
          track_id: 'add-to-cart-button',
          track_type: 'primary-cta',
          track_zone: 'product-detail-right-panel',
          metadata: {
            product_id: product.id,
            price: product.price,
            quantity,
            variant,
          },
        })
      }}
    >
      Thêm vào giỏ
    </button>
  )
}
