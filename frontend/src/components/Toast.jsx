// src/components/Toast.jsx
import { useEffect, useState } from 'react'

export default function Toast({ message, onDone }) {
  const [visible, setVisible] = useState(false)
  useEffect(() => {
    if (!message) return
    setVisible(true)
    const t = setTimeout(() => { setVisible(false); setTimeout(onDone, 300) }, 2500)
    return () => clearTimeout(t)
  }, [message])
  if (!message) return null
  return <div className={`toast ${visible ? 'toast-show' : ''}`}>{message}</div>
}
