// src/api/vaomApi.js — single source for all HTTP calls
import axios from 'axios'

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE || 'http://localhost:5000',
  timeout: 10000,
})

// Attach JWT token to every request
api.interceptors.request.use(cfg => {
  const token = localStorage.getItem('vaom_token')
  if (token) cfg.headers.Authorization = `Bearer ${token}`
  return cfg
})

// Auth
export const register  = (data)        => api.post('/api/auth/register', data).then(r => r.data)
export const login     = (data)        => api.post('/api/auth/login', data).then(r => r.data)
export const getMe     = ()            => api.get('/api/auth/me').then(r => r.data)

// Menu & Restaurants
export const getRestaurants = ()       => api.get('/api/restaurants').then(r => r.data)
export const getMenu        = (rid, lang='en') =>
  api.get('/api/menu', { params: { restaurant_id: rid, lang } }).then(r => r.data)

// AI Command
export const sendCommand = (text, lang='en', restaurant_id=null) =>
  api.post('/api/command', { text, lang, restaurant_id }).then(r => r.data)

// Orders
export const getOrders   = ()          => api.get('/api/orders').then(r => r.data)
export const createOrder = (data)      => api.post('/api/orders', data).then(r => r.data)
export const getOrder    = (id)        => api.get(`/api/orders/${id}`).then(r => r.data)
export const cancelOrder = (id)        => api.post(`/api/orders/${id}/cancel`).then(r => r.data)
export const getBill     = (id)        => api.get(`/api/orders/${id}/bill`).then(r => r.data)
export const getHistory  = ()          => api.get('/api/history').then(r => r.data)

// Combos & Recommendations
export const getCombos  = ()           => api.get('/api/combos').then(r => r.data)
export const getRecommend = (mood, budget, lang='en') =>
  api.get('/api/recommend', { params: { mood, budget, lang } }).then(r => r.data)

export const healthCheck = ()          => api.get('/api/health').then(r => r.data)
