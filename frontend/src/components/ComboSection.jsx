// src/components/ComboSection.jsx
export default function ComboSection({ combos, onAdd }) {
  return (
    <div className="combo-section">
      <h3 className="section-title">🍱 Smart Combo Deals</h3>
      <div className="combo-scroll">
        {combos.map(combo => (
          <div key={combo.combo_id} className="combo-card">
            <div className="combo-top">
              <span className="combo-emoji">{combo.emoji}</span>
              <div className="combo-info">
                <h4 className="combo-name">{combo.name}</h4>
                <p className="combo-desc">{combo.description}</p>
                <p className="combo-items">{combo.items?.join(' + ')}</p>
              </div>
            </div>
            <div className="combo-footer">
              <div className="combo-price-wrap">
                <span className="combo-price">₹{combo.price}</span>
                <span className="combo-saving">Save ₹{combo.saving}</span>
              </div>
              <button className="add-btn" onClick={() => onAdd(combo)}>+ Add Combo</button>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
