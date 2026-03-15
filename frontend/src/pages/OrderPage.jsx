// src/pages/OrderPage.jsx
import { useState, useEffect, useCallback } from 'react'
import { useNavigate } from 'react-router-dom'
import { getOrders, cancelOrder } from '../api/vaomApi'
import Toast from '../components/Toast'

const STATUS_STEPS = ['Pending','Confirmed','Preparing','Out for Delivery','Delivered']
const STATUS_ICONS = { Pending:'⏳', Confirmed:'✅', Preparing:'👨‍🍳', 'Out for Delivery':'🛵', Delivered:'🎉', Cancelled:'❌' }

function StatusBar({ status }) {
  const idx = STATUS_STEPS.indexOf(status)
  return (
    <div className="status-bar">
      {STATUS_STEPS.map((s, i) => (
        <div key={s} className={`status-step ${i <= idx ? 'done' : ''} ${s === status ? 'current' : ''}`}>
          <div className="step-dot">{i <= idx ? '●' : '○'}</div>
          <span className="step-label">{s}</span>
          {i < STATUS_STEPS.length - 1 && <div className={`step-line ${i < idx ? 'done' : ''}`} />}
        </div>
      ))}
    </div>
  )
}

export default function OrderPage() {
  const [orders,  setOrders]  = useState([])
  const [loading, setLoading] = useState(true)
  const [toast,   setToast]   = useState('')
  const navigate = useNavigate()

  const load = useCallback(() => {
    getOrders().then(setOrders).finally(() => setLoading(false))
  }, [])

  useEffect(() => { load(); const t = setInterval(load, 15000); return () => clearInterval(t) }, [load])

  const cancel = async (order) => {
    if (!['Pending','Confirmed','Preparing'].includes(order.status)) {
      setToast('Cannot cancel — order already ' + order.status); return
    }
    const res = await cancelOrder(order.order_id)
    if (res.success) { setToast(res.message); load() }
    else setToast(res.message)
  }

  return (
    <div className="page">
      <header className="topbar">
        <button className="back-btn" onClick={() => navigate('/')}>← Home</button>
        <div className="logo-sm">📋 My Orders</div>
        <button className="icon-btn" onClick={load}>↺ Refresh</button>
      </header>

      <div className="orders-container">
        {loading ? (
          <p className="dim-text">Loading orders...</p>
        ) : orders.length === 0 ? (
          <div className="empty-state">
            <div className="empty-icon">🍽️</div>
            <h3>No active orders</h3>
            <p>Place your first order!</p>
            <button className="primary-btn" onClick={() => navigate('/')}>Browse Restaurants</button>
          </div>
        ) : (
          orders.map(order => (
            <div key={order.order_id} className={`order-card ${order.status === 'Cancelled' ? 'cancelled' : ''}`}>
              <div className="order-header">
                <span className="order-id">Order #{order.order_id}</span>
                <span className={`order-status-badge status-${order.status.replace(/\s+/g,'-')}`}>
                  {STATUS_ICONS[order.status]} {order.status}
                </span>
              </div>

              <div className="order-items-list">
                {(order.items || []).map((item, i) => (
                  <div key={i} className="order-item-row">
                    <span>{item.quantity}× {item.item_name}</span>
                    {item.customizations?.length > 0 && (
                      <span className="custom-tags">{item.customizations.join(', ')}</span>
                    )}
                  </div>
                ))}
              </div>

              {order.status !== 'Cancelled' && <StatusBar status={order.status} />}

              <div className="order-footer">
                <span className="order-total">Total: ₹{order.total_amount}</span>
                <span className="order-payment">{order.payment_method?.toUpperCase()}</span>
                <div className="order-actions">
                  <button className="view-btn" onClick={() => navigate(`/bill/${order.order_id}`)}>View Bill</button>
                  {['Pending','Confirmed','Preparing'].includes(order.status) && (
                    <button className="cancel-order-btn" onClick={() => cancel(order)}>Cancel Order</button>
                  )}
                </div>
              </div>
            </div>
          ))
        )}
      </div>

      <Toast message={toast} onDone={() => setToast('')} />
    </div>
  )
}
