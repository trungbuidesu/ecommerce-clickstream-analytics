import type { ReactNode } from 'react'
import { Link, NavLink } from 'react-router-dom'
import { useCart } from '../cart/useCart'

const linkClass = ({ isActive }: { isActive: boolean }) =>
  `text-sm font-medium ${isActive ? 'text-slate-900' : 'text-slate-500 hover:text-slate-800'}`

export function Layout({ children }: { children: ReactNode }) {
  const { itemCount } = useCart()

  return (
    <div className="min-h-screen">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-4 py-4">
          <Link
            to="/"
            data-track-id="nav-brand"
            data-track-type="nav"
            data-track-zone="header"
            className="text-lg font-semibold tracking-tight text-slate-900"
          >
            ClickStream Shop
          </Link>
          <nav className="flex items-center gap-5">
            <NavLink
              to="/"
              end
              className={linkClass}
              data-track-id="nav-home"
              data-track-type="nav"
              data-track-zone="header"
            >
              Trang chủ
            </NavLink>
            <NavLink
              to="/products"
              className={linkClass}
              data-track-id="nav-products"
              data-track-type="nav"
              data-track-zone="header"
            >
              Sản phẩm
            </NavLink>
            <NavLink
              to="/cart"
              className={linkClass}
              data-track-id="cart-button"
              data-track-type="nav"
              data-track-zone="header"
            >
              Giỏ hàng ({itemCount})
            </NavLink>
          </nav>
        </div>
      </header>
      <main className="mx-auto max-w-6xl px-4 py-8">{children}</main>
    </div>
  )
}
