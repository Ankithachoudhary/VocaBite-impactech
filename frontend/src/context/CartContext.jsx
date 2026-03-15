// src/context/CartContext.jsx
import { createContext, useContext, useState } from 'react'

const CartCtx = createContext(null)

export function CartProvider({ children }) {
  const [cartItems,     setCartItems]     = useState([])
  const [restaurantId,  setRestaurantId]  = useState(null)

  const addItem = (item, quantity = 1, customizations = []) => {
    setCartItems(prev => {
      const existing = prev.find(i => i.item_name === item.item_name &&
        JSON.stringify(i.customizations) === JSON.stringify(customizations))
      if (existing) {
        return prev.map(i => i.item_name === item.item_name ? { ...i, quantity: i.quantity + quantity } : i)
      }
      return [...prev, { ...item, quantity, customizations }]
    })
  }

  const removeItem = (item_name) => setCartItems(p => p.filter(i => i.item_name !== item_name))

  const updateQty = (item_name, qty) => {
    if (qty <= 0) return removeItem(item_name)
    setCartItems(p => p.map(i => i.item_name === item_name ? { ...i, quantity: qty } : i))
  }

  const clearCart = () => setCartItems([])

  const total = cartItems.reduce((sum, i) => {
    let base = i.price * i.quantity
    ;(i.customizations || []).forEach(c => {
      const m = c.match(/\+₹(\d+)/)
      if (m) base += parseInt(m[1]) * i.quantity
    })
    return sum + base
  }, 0)

  return (
    <CartCtx.Provider value={{ cartItems, restaurantId, setRestaurantId, addItem, removeItem, updateQty, clearCart, total }}>
      {children}
    </CartCtx.Provider>
  )
}

export const useCart = () => useContext(CartCtx)
