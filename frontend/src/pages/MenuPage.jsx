// src/pages/MenuPage.jsx
import { useState, useEffect, useCallback } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { useCart } from '../context/CartContext'
import { useAuth } from '../context/AuthContext'
import { getMenu, getCombos, getRestaurants, sendCommand, createOrder } from '../api/vaomApi'
import VoiceAssistant    from '../components/VoiceAssistant'
import MenuItemCard      from '../components/MenuItemCard'
import CustomizeModal    from '../components/CustomizeModal'
import ComboSection      from '../components/ComboSection'
import CartDrawer        from '../components/CartDrawer'
import Toast             from '../components/Toast'

const CATEGORIES = ['all','burgers','mains','sides','desserts','drinks']

export default function MenuPage() {
  const { restaurantId }   = useParams()
  const navigate           = useNavigate()
  const { user }           = useAuth()
  const { cartItems, addItem, total, clearCart } = useCart()

  const [menuItems,   setMenuItems]   = useState([])
  const [combos,      setCombos]      = useState([])
  const [restaurant,  setRestaurant]  = useState(null)
  const [activeTab,   setActiveTab]   = useState('all')
  const [lang,        setLang]        = useState('en')
  const [loading,     setLoading]     = useState(true)
  const [customItem,  setCustomItem]  = useState(null)   // item being customized
  const [cartOpen,    setCartOpen]    = useState(false)
  const [toast,       setToast]       = useState('')
  const [chatMsgs,    setChatMsgs]    = useState([{
    role: 'bot',
    text: "👋 Hi! I'm VocaBite. Say 'order a burger', 'suggest something under ₹150', or 'show combos'! You can speak in English, Hindi or Telugu 🎤"
  }])
  const [pendingItems, setPendingItems] = useState(null)
  const [showPayment,  setShowPayment]  = useState(false)

  useEffect(() => {
    Promise.all([
      getMenu(restaurantId, lang),
      getCombos(),
      getRestaurants()
    ]).then(([menu, combosData, rests]) => {
      setMenuItems(menu)
      setCombos(combosData)
      setRestaurant(rests.find(r => r.restaurant_id === restaurantId))
    }).finally(() => setLoading(false))
  }, [restaurantId, lang])

  const filtered = activeTab === 'all'
    ? menuItems
    : menuItems.filter(i => i.category === activeTab)

  // ── AI Command handler ────────────────────────────────────────────────────
  const handleCommand = useCallback(async (text) => {
    setChatMsgs(m => [...m, { role: 'user', text }])
    try {
      const data = await sendCommand(text, lang, restaurantId)
      setChatMsgs(m => [...m, { role: 'bot', text: data.response, items: data.items, combos: data.combos, bill: data.bill, order: data.order }])

      if (data.action === 'ask_customizations' && data.items) {
        setPendingItems(data.items)
      }
      if (data.action === 'ask_payment' && data.items) {
        setPendingItems(data.items)
        setShowPayment(true)
      }
      if (data.action === 'order_confirmed' && data.order) {
        clearCart()
        setToast(`✅ Order #${data.order.order_id} confirmed!`)
        setTimeout(() => navigate(`/bill/${data.order.order_id}`), 1500)
      }
      if (data.action === 'order_cancelled') {
        setToast(`🚫 Cancelled — ₹${data.refund || 0} refund initiated`)
      }
    } catch {
      setChatMsgs(m => [...m, { role: 'bot', text: '⚠️ Connection error. Is the backend running?' }])
    }
  }, [lang, restaurantId, navigate, clearCart])

  // ── Place order from cart ──────────────────────────────────────────────────
  const placeCartOrder = async (paymentMethod) => {
    try {
      const items = cartItems.map(i => ({
        item_name: i.item_name, quantity: i.quantity, customizations: i.customizations || []
      }))
      const data = await createOrder({ items, restaurant_id: restaurantId, payment_method: paymentMethod })
      clearCart(); setCartOpen(false)
      setToast(`✅ Order #${data.order.order_id} placed!`)
      setTimeout(() => navigate(`/bill/${data.order.order_id}`), 1200)
    } catch {
      setToast('❌ Failed to place order. Try again.')
    }
  }

  const cartCount = cartItems.reduce((s, i) => s + i.quantity, 0)

  return (
    <div className="menu-page">
      {/* Topbar */}
      <header className="topbar">
        <button className="back-btn" onClick={() => navigate('/')}>← Back</button>
        <div className="logo-sm">⬡ {restaurant?.name || 'Menu'}</div>
        <div className="topbar-right">
          {/* Language switcher */}
          <div className="lang-switch">
            {['en','hi','te'].map(l => (
              <button key={l} className={`lang-btn ${lang===l?'active':''}`} onClick={() => setLang(l)}>
                {l === 'en' ? '🇬🇧 EN' : l === 'hi' ? '🇮🇳 HI' : '🏴 TE'}
              </button>
            ))}
          </div>
          <button className="cart-btn" onClick={() => setCartOpen(true)}>
            🛒 {cartCount > 0 && <span className="cart-badge">{cartCount}</span>}
            <span className="cart-total">₹{total}</span>
          </button>
          <button className="icon-btn" onClick={() => navigate('/orders')}>📋</button>
        </div>
      </header>

      <div className="menu-layout">
        {/* LEFT: Menu */}
        <div className="menu-left">
          {/* Category tabs */}
          <div className="cat-tabs">
            {CATEGORIES.map(cat => (
              <button key={cat} className={`cat-tab ${activeTab===cat?'active':''}`} onClick={() => setActiveTab(cat)}>
                {cat.charAt(0).toUpperCase() + cat.slice(1)}
              </button>
            ))}
          </div>

          {/* Combos section */}
          {activeTab === 'all' && combos.length > 0 && (
            <ComboSection combos={combos} onAdd={(combo) => {
              combo.items.forEach(name => {
                const item = menuItems.find(m => m.item_name === name)
                if (item) addItem(item, 1, [])
              })
              setToast(`🍱 ${combo.name} added to cart!`)
            }} />
          )}

          {/* Menu grid */}
          {loading ? (
            <div className="menu-grid">
              {[1,2,3,4,5,6].map(i => <div key={i} className="skeleton-card" />)}
            </div>
          ) : (
            <div className="menu-grid">
              {filtered.map(item => (
                <MenuItemCard
                  key={item.item_id}
                  item={item}
                  onAdd={() => setCustomItem(item)}
                />
              ))}
            </div>
          )}
        </div>

        {/* RIGHT: Voice Assistant */}
        <div className="menu-right">
          <VoiceAssistant
            messages={chatMsgs}
            lang={lang}
            onCommand={handleCommand}
            onOrderItem={(name) => handleCommand(`Order 1 ${name}`)}
            showPayment={showPayment}
            pendingItems={pendingItems}
            onPaymentSelect={(method) => {
              setShowPayment(false)
              handleCommand(method === 'upi' ? 'UPI' : 'Cash')
            }}
          />
        </div>
      </div>

      {/* Customization modal */}
      {customItem && (
        <CustomizeModal
          item={customItem}
          onConfirm={(item, qty, customs) => {
            addItem(item, qty, customs)
            setToast(`✅ ${item.item_name} added to cart!`)
            setCustomItem(null)
          }}
          onClose={() => setCustomItem(null)}
        />
      )}

      {/* Cart drawer */}
      {cartOpen && (
        <CartDrawer
          onClose={() => setCartOpen(false)}
          onPlaceOrder={placeCartOrder}
        />
      )}

      <Toast message={toast} onDone={() => setToast('')} />
    </div>
  )
}
