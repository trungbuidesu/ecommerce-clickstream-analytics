import { Link } from 'react-router-dom'
import { products } from '../data/catalog'
import { ProductGrid } from '../components/ProductGrid'

export function Home() {
  const featured = products.slice(0, 3)

  return (
    <div className="space-y-10">
      <section
        data-track-id="home-banner"
        data-track-type="banner"
        data-track-zone="home-hero"
        className="rounded-xl bg-slate-900 px-6 py-12 text-white"
      >
        <h1 className="text-3xl font-semibold tracking-tight">
          ClickStream Shop
        </h1>
        <p className="mt-3 max-w-xl text-slate-300">
          Cửa hàng demo phát sinh sự kiện clickstream phục vụ heatmap và phân
          tích phễu chuyển đổi.
        </p>
        <Link
          to="/products"
          data-track-id="home-cta-products"
          data-track-type="primary-cta"
          data-track-zone="home-hero"
          className="mt-6 inline-block rounded-md bg-white px-4 py-2 text-sm font-medium text-slate-900"
        >
          Xem sản phẩm
        </Link>
      </section>

      <section>
        <h2 className="mb-4 text-xl font-semibold">Nổi bật</h2>
        <ProductGrid products={featured} />
      </section>
    </div>
  )
}
