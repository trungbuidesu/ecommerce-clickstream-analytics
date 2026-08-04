/**
 * Helper catalog sản phẩm demo.
 * Dữ liệu lấy từ `products.json` (id dùng làm slug `/products/:id`).
 */

import productsData from '../data/products.json'

export type Product = {
  id: string
  name: string
  price: number
  category: string
  description: string
  image: string
  variants: string[]
}

export const products: Product[] = productsData

export function getProductById(id: string): Product | undefined {
  return products.find((product) => product.id === id)
}

export function getProductsByCategory(category: string): Product[] {
  return products.filter((product) => product.category === category)
}
