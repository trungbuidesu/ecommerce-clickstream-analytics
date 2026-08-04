/**
 * Shell gốc của app: router, cart provider, và vòng đời Tracking SDK.
 * Phát `page_view` mỗi khi đổi pathname.
 */

import type { ReactNode } from 'react'
import { useEffect } from 'react'
import { BrowserRouter, Route, Routes, useLocation } from 'react-router-dom'
import { CartProvider } from './cart/CartContext'
import { Layout } from './components/Layout'
import { getTracker } from './lib/tracker'
import { Cart } from './pages/Cart'
import { Checkout } from './pages/Checkout'
import { Home } from './pages/Home'
import { ProductDetail } from './pages/ProductDetail'
import { ProductList } from './pages/ProductList'

/** Start/stop tracker một lần và ghi page view khi điều hướng. */
function TrackerBootstrap({ children }: { children: ReactNode }) {
  const location = useLocation()

  useEffect(() => {
    const tracker = getTracker()
    tracker.start()
    return () => tracker.stop()
  }, [])

  useEffect(() => {
    getTracker().trackPageView()
  }, [location.pathname])

  return children
}

function AppRoutes() {
  return (
    <Layout>
      <TrackerBootstrap>
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/products" element={<ProductList />} />
          <Route path="/products/:id" element={<ProductDetail />} />
          <Route path="/cart" element={<Cart />} />
          <Route path="/checkout" element={<Checkout />} />
        </Routes>
      </TrackerBootstrap>
    </Layout>
  )
}

export default function App() {
  return (
    <BrowserRouter>
      <CartProvider>
        <AppRoutes />
      </CartProvider>
    </BrowserRouter>
  )
}
