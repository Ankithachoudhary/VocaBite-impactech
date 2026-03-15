// src/pages/RestaurantsPage.jsx
import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { useCart } from '../context/CartContext'
import { getRestaurants } from '../api/vaomApi'

const CUISINE_EMOJIS = {
  'American': '🍔', 'Indian': '🍛', 'Café & Desserts': '☕',
  'Multi-Cuisine': '🍽️', 'Fast Food': '🌯'
}

export default function RestaurantsPage() {
  const [restaurants, setRestaurants] = useState([])
  const [loading,     setLoading]     = useState(true)
  const { user, signOut } = useAuth()
  const { setRestaurantId } = useCart()
  const navigate = useNavigate()

  useEffect(() => {
    getRestaurants().then(setRestaurants).finally(() => setLoading(false))
  }, [])

  const choose = (r) => {
    setRestaurantId(r.restaurant_id)
    navigate(`/menu/${r.restaurant_id}`)
  }

  const stars = (rating) => {
    const full = Math.floor(rating)
    const half = rating % 1 >= 0.5
    return '★'.repeat(full) + (half ? '½' : '') + '☆'.repeat(5 - full - (half ? 1 : 0))
  }

  return (
    <div className="page">
      <header className="topbar">
        <div className="logo-sm">⬡ <span className="acc">·</span>VocaBite</div>
        <div className="topbar-right">
          <span className="welcome-name">Hey, {user?.name?.split(' ')[0]} 👋</span>
          <button className="icon-btn" onClick={() => navigate('/orders')}>📋 Orders</button>
          <button className="icon-btn danger" onClick={signOut}>Logout</button>
        </div>
      </header>

      <div className="page-hero">
        <h1>Choose a Restaurant</h1>
        <p>Tap a restaurant to browse their menu and order by voice 🎤</p>
      </div>

      {loading ? (
        <div className="loading-grid">
          {[1,2,3,4,5].map(i => <div key={i} className="skeleton-card" />)}
        </div>
      ) : (
        <div className="restaurant-grid">
          {restaurants.map(r => (
            <div key={r.restaurant_id} className="restaurant-card" onClick={() => choose(r)}>
              <div className="rest-emoji">{r.image_url || CUISINE_EMOJIS[r.cuisine] || '🍽️'}</div>
              <div className="rest-info">
                <h3 className="rest-name">{r.name}</h3>
                <p className="rest-cuisine">{r.cuisine}</p>
                <div className="rest-meta">
                  <span className="rest-rating">
                    <span className="stars">{stars(r.rating)}</span>
                    <span className="rating-num">{r.rating}</span>
                  </span>
                  <span className="rest-time">🕐 {r.delivery_time}</span>
                </div>
                <p className="rest-address">📍 {r.address}</p>
              </div>
              <button className="rest-cta">Order Now →</button>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
