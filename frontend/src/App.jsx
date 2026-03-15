// src/App.jsx
import { Routes, Route, Navigate } from 'react-router-dom'
import { AuthProvider, useAuth } from './context/AuthContext'
import { CartProvider } from './context/CartContext'

import AuthPage        from './pages/AuthPage'
import RestaurantsPage from './pages/RestaurantsPage'
import MenuPage        from './pages/MenuPage'
import OrderPage       from './pages/OrderPage'
import BillPage        from './pages/BillPage'

function ProtectedRoute({ children }) {
  const { user, loading } = useAuth()
  if (loading) return <div className="splash">Loading...</div>
  return user ? children : <Navigate to="/auth" replace />
}

export default function App() {
  return (
    <AuthProvider>
      <CartProvider>
        <Routes>
          <Route path="/auth" element={<AuthPage />} />
          <Route path="/" element={<ProtectedRoute><RestaurantsPage /></ProtectedRoute>} />
          <Route path="/menu/:restaurantId" element={<ProtectedRoute><MenuPage /></ProtectedRoute>} />
          <Route path="/orders" element={<ProtectedRoute><OrderPage /></ProtectedRoute>} />
          <Route path="/bill/:orderId" element={<ProtectedRoute><BillPage /></ProtectedRoute>} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </CartProvider>
    </AuthProvider>
  )
}
