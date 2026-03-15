// src/context/AuthContext.jsx
import { createContext, useContext, useState, useEffect } from 'react'
import { getMe } from '../api/vaomApi'

const AuthCtx = createContext(null)

export function AuthProvider({ children }) {
  const [user,    setUser]    = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const token = localStorage.getItem('vaom_token')
    if (token) {
      getMe().then(setUser).catch(() => localStorage.removeItem('vaom_token'))
        .finally(() => setLoading(false))
    } else {
      setLoading(false)
    }
  }, [])

  const signIn = (token, userData) => {
    localStorage.setItem('vaom_token', token)
    setUser(userData)
  }

  const signOut = () => {
    localStorage.removeItem('vaom_token')
    setUser(null)
  }

  return (
    <AuthCtx.Provider value={{ user, loading, signIn, signOut }}>
      {children}
    </AuthCtx.Provider>
  )
}

export const useAuth = () => useContext(AuthCtx)
