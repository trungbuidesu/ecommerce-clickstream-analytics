import { useMemo, useState } from 'react'
import { products } from '../data/catalog'
import { ProductGrid } from '../components/ProductGrid'

const CATEGORY_LABELS: Record<string, string> = {
  all: 'Tất cả',
  phones: 'Điện thoại',
  audio: 'Âm thanh',
  tablets: 'Máy tính bảng',
}

export function ProductList() {
  const [query, setQuery] = useState('')
  const [category, setCategory] = useState('all')
  const [sort, setSort] = useState<'name' | 'price-asc' | 'price-desc'>('name')

  const filtered = useMemo(() => {
    let list = products.filter((product) => {
      const matchesQuery = product.name
        .toLowerCase()
        .includes(query.toLowerCase())
      const matchesCategory =
        category === 'all' || product.category === category
      return matchesQuery && matchesCategory
    })

    list = [...list].sort((a, b) => {
      if (sort === 'price-asc') return a.price - b.price
      if (sort === 'price-desc') return b.price - a.price
      return a.name.localeCompare(b.name)
    })

    return list
  }, [query, category, sort])

  const categories = ['all', ...new Set(products.map((p) => p.category))]

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-semibold">Sản phẩm</h1>
      <div className="flex flex-wrap gap-3">
        <input
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Tìm kiếm"
          data-track-id="product-search"
          data-track-type="filter"
          data-track-zone="product-list-filters"
          className="rounded-md border border-slate-300 px-3 py-2 text-sm"
        />
        <select
          value={category}
          onChange={(e) => setCategory(e.target.value)}
          data-track-id="product-category-filter"
          data-track-type="filter"
          data-track-zone="product-list-filters"
          className="rounded-md border border-slate-300 px-3 py-2 text-sm"
        >
          {categories.map((item) => (
            <option key={item} value={item}>
              {CATEGORY_LABELS[item] ?? item}
            </option>
          ))}
        </select>
        <select
          value={sort}
          onChange={(e) =>
            setSort(e.target.value as 'name' | 'price-asc' | 'price-desc')
          }
          data-track-id="product-sort"
          data-track-type="filter"
          data-track-zone="product-list-filters"
          className="rounded-md border border-slate-300 px-3 py-2 text-sm"
        >
          <option value="name">Tên</option>
          <option value="price-asc">Giá: thấp đến cao</option>
          <option value="price-desc">Giá: cao đến thấp</option>
        </select>
      </div>
      <ProductGrid products={filtered} />
    </div>
  )
}
