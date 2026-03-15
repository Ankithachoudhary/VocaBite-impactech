// src/components/CustomizeModal.jsx
import { useState } from 'react'

export default function CustomizeModal({ item, onConfirm, onClose }) {
  const [qty,     setQty]     = useState(1)
  const [customs, setCustoms] = useState([])

  const options = (() => {
    try { return JSON.parse(item.customizations || '[]') } catch { return [] }
  })()

  const toggle = (opt) => {
    setCustoms(p => p.includes(opt) ? p.filter(c => c !== opt) : [...p, opt])
  }

  const extraCost = customs.reduce((s, c) => {
    const m = c.match(/\+₹(\d+)/); return s + (m ? parseInt(m[1]) : 0)
  }, 0)

  const total = (item.price + extraCost) * qty

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-card" onClick={e => e.stopPropagation()}>
        <button className="modal-close" onClick={onClose}>✕</button>

        <div className="modal-header">
          <span className="modal-emoji">{item.emoji}</span>
          <div>
            <h3 className="modal-title">{item.item_name}</h3>
            <p className="modal-desc">{item.description}</p>
          </div>
        </div>

        {options.length > 0 && (
          <div className="modal-section">
            <h4 className="modal-sec-title">Customizations</h4>
            <div className="custom-options">
              {options.map(opt => (
                <label key={opt} className={`custom-opt ${customs.includes(opt) ? 'selected' : ''}`}>
                  <input type="checkbox" checked={customs.includes(opt)} onChange={() => toggle(opt)} hidden />
                  {opt}
                </label>
              ))}
            </div>
          </div>
        )}

        <div className="modal-section">
          <h4 className="modal-sec-title">Quantity</h4>
          <div className="qty-row">
            <button className="qty-btn" onClick={() => setQty(q => Math.max(1, q-1))}>−</button>
            <span className="qty-val">{qty}</span>
            <button className="qty-btn" onClick={() => setQty(q => q+1)}>+</button>
          </div>
        </div>

        <div className="modal-footer">
          <span className="modal-total">Total: ₹{total}</span>
          <button className="primary-btn" onClick={() => onConfirm(item, qty, customs)}>
            Add to Cart 🛒
          </button>
        </div>
      </div>
    </div>
  )
}
