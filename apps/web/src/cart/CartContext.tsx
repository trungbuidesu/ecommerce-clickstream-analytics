/**
 * Cart provider: reducer + lưu localStorage cho shop demo.
 * Tracking add/remove nằm ở UI qua DataLayer, không đặt ở đây.
 */

import { useEffect, useMemo, useReducer, type ReactNode } from 'react'
import type { Product } from '../data/catalog'
import { CartContext, type CartContextValue } from './cart-context'
import type { CartItem } from './types'

type CartState = {
  items: CartItem[]
}

type CartAction =
  | { type: 'add'; product: Product; variant: string; quantity: number }
  | { type: 'remove'; productId: string; variant: string }
  | { type: 'hydrate'; items: CartItem[] }

const CART_KEY = 'demo_cart'

function cartReducer(state: CartState, action: CartAction): CartState {
  switch (action.type) {
    case 'hydrate':
      return { items: action.items }
    case 'add': {
      const existing = state.items.find(
        (item) =>
          item.productId === action.product.id &&
          item.variant === action.variant,
      )
      if (existing) {
        return {
          items: state.items.map((item) =>
            item.productId === action.product.id &&
            item.variant === action.variant
              ? { ...item, quantity: item.quantity + action.quantity }
              : item,
          ),
        }
      }
      return {
        items: [
          ...state.items,
          {
            productId: action.product.id,
            name: action.product.name,
            price: action.product.price,
            variant: action.variant,
            quantity: action.quantity,
          },
        ],
      }
    }
    case 'remove':
      return {
        items: state.items.filter(
          (item) =>
            !(
              item.productId === action.productId &&
              item.variant === action.variant
            ),
        ),
      }
    default:
      return state
  }
}

export function CartProvider({ children }: { children: ReactNode }) {
  const [state, dispatch] = useReducer(cartReducer, { items: [] })

  useEffect(() => {
    try {
      const raw = localStorage.getItem(CART_KEY)
      if (!raw) return
      const parsed = JSON.parse(raw) as CartItem[]
      dispatch({ type: 'hydrate', items: parsed })
    } catch {
      // Bỏ qua payload giỏ hàng hỏng.
    }
  }, [])

  useEffect(() => {
    localStorage.setItem(CART_KEY, JSON.stringify(state.items))
  }, [state.items])

  const value = useMemo<CartContextValue>(() => {
    const itemCount = state.items.reduce((sum, item) => sum + item.quantity, 0)
    const total = state.items.reduce(
      (sum, item) => sum + item.price * item.quantity,
      0,
    )
    return {
      items: state.items,
      itemCount,
      total,
      addItem: (product, variant, quantity = 1) =>
        dispatch({ type: 'add', product, variant, quantity }),
      removeItem: (productId, variant) =>
        dispatch({ type: 'remove', productId, variant }),
    }
  }, [state.items])

  return <CartContext.Provider value={value}>{children}</CartContext.Provider>
}
