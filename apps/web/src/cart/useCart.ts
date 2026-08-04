/**
 * Hook đọc/cập nhật giỏ hàng demo. Phải dùng trong `CartProvider`.
 */

import { useContext } from 'react'
import { CartContext, type CartContextValue } from './cart-context'

export function useCart(): CartContextValue {
  const ctx = useContext(CartContext)
  if (!ctx) {
    throw new Error('useCart must be used within CartProvider')
  }
  return ctx
}
