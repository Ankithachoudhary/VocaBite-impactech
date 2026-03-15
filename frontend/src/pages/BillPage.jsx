// src/pages/BillPage.jsx
import { useState, useEffect } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { getBill, getOrder } from '../api/vaomApi'

export default function BillPage() {
  const { orderId } = useParams()
  const navigate    = useNavigate()
  const [bill,  setBill]  = useState(null)
  const [order, setOrder] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    Promise.all([getBill(orderId), getOrder(orderId)])
      .then(([b, o]) => { setBill(b); setOrder(o) })
      .finally(() => setLoading(false))
  }, [orderId])

  if (loading) return <div className="page"><div className="loading-center">Generating bill...</div></div>
  if (!bill)   return <div className="page"><div className="loading-center">Bill not found.</div></div>

  const payIcon = order?.payment_method === 'upi' ? '📱' : '💵'

  return (
    <div className="page bill-page">
      <header className="topbar">
        <button className="back-btn" onClick={() => navigate('/orders')}>← Orders</button>
        <div className="logo-sm">🧾 Bill Summary</div>
        <button className="icon-btn" onClick={() => navigate('/')}>🏠 Home</button>
      </header>

      <div className="bill-container">
        {/* Header */}
        <div className="bill-card">
          <div className="bill-header">
            <div className="bill-logo">⬡ VocaBite</div>
            <div className="bill-meta">
              <span>Order #{orderId}</span>
              <span className={`bill-status status-${order?.status?.replace(/\s+/g,'-')}`}>{order?.status}</span>
            </div>
          </div>

          <div className="bill-divider" />

          {/* Line items */}
          <div className="bill-items">
            {bill.line_items.map((li, i) => (
              <div key={i} className="bill-line">
                <div className="bill-line-left">
                  <span className="bill-item-name">{li.quantity}× {li.item_name}</span>
                  {li.customizations?.length > 0 && (
                    <div className="bill-customs">
                      {li.customizations.map((c,j) => <span key={j} className="custom-chip">{c}</span>)}
                    </div>
                  )}
                  <span className="bill-unit-price">₹{li.unit_price} each {li.extra_cost > 0 ? `+ ₹${li.extra_cost} extras` : ''}</span>
                </div>
                <span className="bill-line-total">₹{li.total}</span>
              </div>
            ))}
          </div>

          <div className="bill-divider dashed" />

          {/* Totals */}
          <div className="bill-totals">
            <div className="bill-row"><span>Subtotal</span><span>₹{bill.subtotal}</span></div>
            <div className="bill-row"><span>GST & Taxes (5%)</span><span>₹{bill.tax}</span></div>
            <div className="bill-row"><span>Delivery Fee</span><span>₹{bill.delivery_fee}</span></div>
            <div className="bill-divider" />
            <div className="bill-row total-row"><span>Total</span><span>₹{bill.total}</span></div>
          </div>

          <div className="bill-divider" />

          {/* Payment */}
          <div className="bill-payment">
            <span>{payIcon} Payment: <strong>{order?.payment_method?.toUpperCase()}</strong></span>
            <span className={`pay-status ${order?.payment_status}`}>
              {order?.payment_status === 'refunded' ? '💰 Refunded' : order?.payment_method === 'upi' ? '✅ Paid' : '🕐 Pay on Delivery'}
            </span>
          </div>

          {/* Refund notice */}
          {order?.status === 'Cancelled' && (
            <div className="refund-notice">
              💰 Refund of ₹{bill.total} has been initiated. It will reflect in 2-3 business days.
            </div>
          )}

          <div className="bill-actions">
            <button className="primary-btn" onClick={() => navigate('/')}>Order Again 🔁</button>
            <button className="secondary-btn" onClick={() => navigate('/orders')}>View All Orders</button>
          </div>
        </div>
      </div>
    </div>
  )
}
