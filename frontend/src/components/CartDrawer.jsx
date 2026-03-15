// src/components/CartDrawer.jsx
import { useState } from 'react'
import { useCart } from '../context/CartContext'

export default function CartDrawer({ onClose, onPlaceOrder }) {
  const { cartItems, updateQty, removeItem, total } = useCart()
  const [method, setMethod] = useState('cash')

  const tax      = Math.round(total * 0.05)
  const delivery = 30
  const grand    = total + tax + delivery

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="cart-drawer" onClick={e => e.stopPropagation()}>
        <div className="cart-header">
          <h3>🛒 Your Cart</h3>
          <button className="modal-close" onClick={onClose}>✕</button>
        </div>

        {cartItems.length === 0 ? (
          <div className="empty-state"><p>Your cart is empty</p></div>
        ) : (
          <>
            <div className="cart-items">
              {cartItems.map((item, i) => (
                <div key={i} className="cart-item">
                  <span className="cart-emoji">{item.emoji}</span>
                  <div className="cart-item-info">
                    <span className="cart-item-name">{item.item_name}</span>
                    {item.customizations?.length > 0 && (
                      <span className="cart-customs">{item.customizations.join(', ')}</span>
                    )}
                    <span className="cart-item-price">₹{item.price} each</span>
                  </div>
                  <div className="cart-qty-ctrl">
                    <button onClick={() => updateQty(item.item_name, item.quantity - 1)}>−</button>
                    <span>{item.quantity}</span>
                    <button onClick={() => updateQty(item.item_name, item.quantity + 1)}>+</button>
                  </div>
                  <span className="cart-line-total">₹{item.price * item.quantity}</span>
                  <button className="remove-btn" onClick={() => removeItem(item.item_name)}>✕</button>
                </div>
              ))}
            </div>

            <div className="cart-summary">
              <div className="bill-row"><span>Subtotal</span><span>₹{total}</span></div>
              <div className="bill-row"><span>GST (5%)</span><span>₹{tax}</span></div>
              <div className="bill-row"><span>Delivery</span><span>₹{delivery}</span></div>
              <div className="bill-row total-row"><span>Total</span><span>₹{grand}</span></div>
            </div>

            <div className="cart-payment">
              <p className="cart-pay-label">Payment Method:</p>
              <div className="pay-btns">
                {[{k:'cash',l:'💵 Cash on Delivery'},{k:'upi',l:'📱 UPI / Online'}].map(o => (
                  <button key={o.k} className={`pay-opt-btn ${method===o.k?'selected':''}`} onClick={() => setMethod(o.k)}>
                    {o.l}
                  </button>
                ))}
              </div>
            </div>

            <button className="primary-btn full" onClick={() => onPlaceOrder(method)}>
              Confirm Order • ₹{grand}
            </button>
          </>
        )}
      </div>
    </div>
  )
}
