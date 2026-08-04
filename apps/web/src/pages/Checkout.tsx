/**
 * Checkout mô phỏng. Input nhạy cảm dùng `data-track-mask="true"`
 * để SDK không ghi tọa độ con trỏ chi tiết.
 */

import { useState } from 'react'
import { Link } from 'react-router-dom'
import { pushDataLayerEvent } from '../lib/dataLayer'

export function Checkout() {
  const [submitted, setSubmitted] = useState(false)
  const [shipping, setShipping] = useState('standard')

  if (submitted) {
    return (
      <div className="space-y-4">
        <h1 className="text-2xl font-semibold">Đã đặt hàng (mô phỏng)</h1>
        <p className="text-slate-600">
          Checkout hoàn tất cho mục đích demo. Không xử lý thanh toán thật.
        </p>
        <Link to="/" className="text-slate-800 underline">
          Về trang chủ
        </Link>
      </div>
    )
  }

  return (
    <div className="mx-auto max-w-xl space-y-6">
      <h1 className="text-2xl font-semibold">Thanh toán</h1>
      <form
        className="space-y-4 rounded-lg border border-slate-200 bg-white p-6"
        onSubmit={(e) => {
          e.preventDefault()
          pushDataLayerEvent({
            event_type: 'checkout_submit',
            track_id: 'checkout-submit',
            track_type: 'primary-cta',
            track_zone: 'checkout-page',
            metadata: { shipping_method: shipping },
          })
          setSubmitted(true)
        }}
      >
        <div>
          <label className="mb-1 block text-sm font-medium">Họ và tên</label>
          <input
            name="name"
            data-track-mask="true"
            className="w-full rounded-md border border-slate-300 px-3 py-2 text-sm"
            autoComplete="name"
          />
        </div>
        <div>
          <label className="mb-1 block text-sm font-medium">Địa chỉ</label>
          <input
            name="address"
            data-track-mask="true"
            className="w-full rounded-md border border-slate-300 px-3 py-2 text-sm"
            autoComplete="street-address"
          />
        </div>
        <div>
          <label className="mb-1 block text-sm font-medium">
            Phương thức giao hàng
          </label>
          <select
            value={shipping}
            onChange={(e) => setShipping(e.target.value)}
            data-track-id="shipping-method-select"
            data-track-type="input"
            data-track-zone="checkout-page"
            className="w-full rounded-md border border-slate-300 px-3 py-2 text-sm"
          >
            <option value="standard">Tiêu chuẩn</option>
            <option value="express">Hỏa tốc</option>
          </select>
        </div>
        <button
          type="submit"
          data-track-id="checkout-submit"
          data-track-type="primary-cta"
          data-track-zone="checkout-page"
          className="w-full rounded-md bg-slate-900 px-4 py-3 text-sm font-medium text-white"
        >
          Xác nhận đặt hàng
        </button>
      </form>
    </div>
  )
}
