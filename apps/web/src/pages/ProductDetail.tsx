import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { getProductById, products } from '../data/catalog'
import { AddToCartButton } from '../components/AddToCartButton'
import { FomoBadge } from '../components/FomoBadge'
import { ProductImage } from '../components/ProductImage'
import { ProductCard } from '../components/ProductCard'
import { pushDataLayerEvent } from '../lib/dataLayer'

export function ProductDetail() {
  const { id } = useParams()
  const product = id ? getProductById(id) : undefined
  const [variant, setVariant] = useState(product?.variants[0] ?? '')
  const [quantity, setQuantity] = useState(1)

  useEffect(() => {
    if (!product) return
    setVariant(product.variants[0] ?? '')
    setQuantity(1)
    pushDataLayerEvent({
      event_type: 'product_view',
      track_id: `product-detail-${product.id}`,
      track_type: 'product-detail',
      track_zone: 'product-detail',
      metadata: {
        product_id: product.id,
        price: product.price,
      },
    })
  }, [product])

  if (!product) {
    return (
      <div>
        <p>Không tìm thấy sản phẩm.</p>
        <Link to="/products" className="text-slate-700 underline">
          Quay lại danh sách sản phẩm
        </Link>
      </div>
    )
  }

  const related = products.filter((item) => item.id !== product.id).slice(0, 3)

  return (
    <div className="space-y-10">
      <div className="grid gap-8 lg:grid-cols-2">
        <ProductImage src={product.image} alt={product.name} />
        <div
          data-track-id="product-detail-right-panel"
          data-track-type="content"
          data-track-zone="product-detail-right-panel"
          className="space-y-4"
        >
          <h1
            data-track-id="product-title"
            data-track-type="text"
            data-track-zone="product-detail-right-panel"
            className="text-3xl font-semibold"
          >
            {product.name}
          </h1>
          <p
            data-track-id="product-price"
            data-track-type="price"
            data-track-zone="product-detail-right-panel"
            className="text-2xl font-medium"
          >
            ${product.price}
          </p>
          <FomoBadge />
          <div>
            <p className="mb-2 text-sm font-medium text-slate-600">Phiên bản</p>
            <div className="flex flex-wrap gap-2">
              {product.variants.map((item) => (
                <button
                  key={item}
                  type="button"
                  data-track-id={`variant-${item.toLowerCase().replace(/\s+/g, '-')}`}
                  data-track-type="variant"
                  data-track-zone="product-detail-right-panel"
                  onClick={() => setVariant(item)}
                  className={`rounded-md border px-3 py-2 text-sm ${
                    variant === item
                      ? 'border-slate-900 bg-slate-900 text-white'
                      : 'border-slate-300 bg-white'
                  }`}
                >
                  {item}
                </button>
              ))}
            </div>
          </div>
          <div>
            <label className="mb-2 block text-sm font-medium text-slate-600">
              Số lượng
            </label>
            <input
              type="number"
              min={1}
              value={quantity}
              onChange={(e) => setQuantity(Number(e.target.value) || 1)}
              data-track-id="quantity-selector"
              data-track-type="input"
              data-track-zone="product-detail-right-panel"
              className="w-24 rounded-md border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <AddToCartButton
            product={product}
            variant={variant}
            quantity={quantity}
          />
        </div>
      </div>

      <section
        data-track-id="product-description"
        data-track-type="content"
        data-track-zone="product-detail-bottom"
      >
        <h2 className="mb-2 text-xl font-semibold">Mô tả</h2>
        <p className="text-slate-600">{product.description}</p>
      </section>

      <section
        data-track-id="product-reviews"
        data-track-type="content"
        data-track-zone="product-detail-bottom"
      >
        <h2 className="mb-2 text-xl font-semibold">Đánh giá</h2>
        <p className="text-slate-600">
          Khu vực đánh giá demo để thu thập tương tác heatmap.
        </p>
      </section>

      <section>
        <h2 className="mb-4 text-xl font-semibold">Sản phẩm liên quan</h2>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {related.map((item) => (
            <ProductCard key={item.id} product={item} />
          ))}
        </div>
      </section>
    </div>
  )
}
