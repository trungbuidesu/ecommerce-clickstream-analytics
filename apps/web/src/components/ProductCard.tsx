/**
 * Thẻ sản phẩm: theo dõi impression/hover qua DataLayer + `data-track-*`.
 */

import { Link } from 'react-router-dom'
import { useEffect, useRef } from 'react'
import type { Product } from '../data/catalog'
import { pushDataLayerEvent } from '../lib/dataLayer'

type Props = {
  product: Product
}

export function ProductCard({ product }: Props) {
  const ref = useRef<HTMLAnchorElement>(null)

  useEffect(() => {
    const el = ref.current
    if (!el) return

    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (!entry.isIntersecting) return
          pushDataLayerEvent({
            event_type: 'product_impression',
            track_id: `product-card-${product.id}`,
            track_type: 'product-card',
            track_zone: 'product-grid',
            metadata: {
              product_id: product.id,
              price: product.price,
            },
          })
          observer.disconnect()
        })
      },
      { threshold: 0.5 },
    )

    observer.observe(el)
    return () => observer.disconnect()
  }, [product.id, product.price])

  return (
    <Link
      ref={ref}
      to={`/products/${product.id}`}
      data-track-id={`product-card-${product.id}`}
      data-track-type="product-card"
      data-track-zone="product-grid"
      className="block overflow-hidden rounded-lg border border-slate-200 bg-white shadow-sm transition hover:border-slate-300"
      onMouseEnter={() =>
        pushDataLayerEvent({
          event_type: 'product_card_hover',
          track_id: `product-card-${product.id}`,
          track_type: 'product-card',
          track_zone: 'product-grid',
          metadata: { product_id: product.id },
        })
      }
    >
      <img
        src={product.image}
        alt={product.name}
        className="aspect-square w-full object-cover"
      />
      <div className="space-y-1 p-4">
        <h3 className="font-medium text-slate-900">{product.name}</h3>
        <p className="text-sm text-slate-500">${product.price}</p>
      </div>
    </Link>
  )
}
