// src/components/MenuItemCard.jsx
export default function MenuItemCard({ item, onAdd }) {
  return (
    <div className="menu-card">
      <div className="menu-card-img-wrap">
        <img src={item.image_url} alt={item.item_name} className="menu-card-img"
          onError={e => { e.target.style.display='none' }} />
        <span className="menu-card-emoji">{item.emoji}</span>
        <span className={`veg-badge ${item.is_veg ? 'veg' : 'nonveg'}`}>{item.is_veg ? '🟢' : '🔴'}</span>
      </div>
      <div className="menu-card-body">
        <h4 className="mc-name">{item.item_name}</h4>
        <p className="mc-desc">{item.description}</p>
        <div className="mc-footer">
          <span className="mc-price">₹{item.price}</span>
          <button className="add-btn" onClick={() => onAdd(item)}>+ Add</button>
        </div>
      </div>
    </div>
  )
}
