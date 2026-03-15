// src/pages/AuthPage.jsx
import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { login, register } from '../api/vaomApi'

export default function AuthPage() {
  const [mode,    setMode]    = useState('login')   // 'login' | 'register'
  const [form,    setForm]    = useState({ name:'', email:'', password:'', phone:'' })
  const [error,   setError]   = useState('')
  const [loading, setLoading] = useState(false)
  const { signIn } = useAuth()
  const navigate   = useNavigate()

  const handle = e => setForm(f => ({ ...f, [e.target.name]: e.target.value }))

  const submit = async (e) => {
    e.preventDefault()
    setError(''); setLoading(true)
    try {
      const fn   = mode === 'login' ? login : register
      const data = await fn(form)
      signIn(data.token, data.user)
      navigate('/')
    } catch (err) {
      setError(err.response?.data?.error || 'Something went wrong')
    } finally { setLoading(false) }
  }

  return (
    <div className="auth-page">
      <div className="auth-glow" />
      <div className="auth-card">
        <div className="auth-logo">⬡ <span className="acc">·</span>VocaBite</div>
        <p className="auth-sub">Voice Controlled Food Ordering</p>

        <div className="auth-tabs">
          <button className={`tab-btn ${mode==='login'?'active':''}`}    onClick={() => setMode('login')}>Login</button>
          <button className={`tab-btn ${mode==='register'?'active':''}`} onClick={() => setMode('register')}>Register</button>
        </div>

        <form className="auth-form" onSubmit={submit}>
          {mode === 'register' && (
            <>
              <div className="field">
                <label>Full Name</label>
                <input name="name" placeholder="Ananya" value={form.name} onChange={handle} required />
              </div>
              <div className="field">
                <label>Phone</label>
                <input name="phone" placeholder="+91 9999999999" value={form.phone} onChange={handle} />
              </div>
            </>
          )}
          <div className="field">
            <label>Email</label>
            <input name="email" type="email" placeholder="you@email.com" value={form.email} onChange={handle} required />
          </div>
          <div className="field">
            <label>Password</label>
            <input name="password" type="password" placeholder="••••••••" value={form.password} onChange={handle} required />
          </div>

          {error && <p className="auth-error">{error}</p>}

          <button className="auth-btn" type="submit" disabled={loading}>
            {loading ? 'Please wait...' : mode === 'login' ? '🚀 Login' : '✨ Create Account'}
          </button>
        </form>

        <p className="auth-hint">
          {mode === 'login' ? "Don't have an account? " : 'Already have an account? '}
          <button className="link-btn" onClick={() => { setMode(mode==='login'?'register':'login'); setError('') }}>
            {mode === 'login' ? 'Register' : 'Login'}
          </button>
        </p>
      </div>
    </div>
  )
}
