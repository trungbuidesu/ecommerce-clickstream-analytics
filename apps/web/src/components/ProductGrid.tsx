import type { Product } from '../data/catalog'
import { ProductCard } from './ProductCard'

type Props = {
  products: Product[]
}

export function ProductGrid({ products }: Props) {
  return (
    <div
      className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3"
      data-track-id="product-grid"
      data-track-type="grid"
      data-track-zone="listing"
    >
      {products.map((product) => (
        <ProductCard key={product.id} product={product} />
      ))}
    </div>
  )
}
