import { createContext } from 'react'
import type { Product } from '../data/catalog'
import type { CartItem } from './types'

export type CartContextValue = {
  items: CartItem[]
  itemCount: number
  total: number
  addItem: (product: Product, variant: string, quantity?: number) => void
  removeItem: (productId: string, variant: string) => void
}

export const CartContext = createContext<CartContextValue | null>(null)
