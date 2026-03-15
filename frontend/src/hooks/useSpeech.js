// src/hooks/useSpeech.js
import { useState, useRef, useCallback } from 'react'

const LANG_MAP = { en: 'en-IN', hi: 'hi-IN', te: 'te-IN' }

export function useSpeech(onResult, lang = 'en') {
  const [listening,  setListening]  = useState(false)
  const [supported,  setSupported]  = useState(true)
  const [transcript, setTranscript] = useState('')
  const recRef = useRef(null)

  const start = useCallback(() => {
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition
    if (!SR) { setSupported(false); return }

    const rec = new SR()
    rec.lang            = LANG_MAP[lang] || 'en-IN'
    rec.interimResults  = true
    rec.maxAlternatives = 1
    rec.continuous      = false

    rec.onstart  = () => { setListening(true); setTranscript('') }
    rec.onend    = () => setListening(false)
    rec.onerror  = () => setListening(false)

    rec.onresult = (e) => {
      const t = Array.from(e.results).map(r => r[0].transcript).join('')
      setTranscript(t)
      if (e.results[e.results.length - 1].isFinal) {
        onResult(t)
        setTranscript('')
      }
    }

    recRef.current = rec
    try { rec.start() } catch (e) {}
  }, [onResult, lang])

  const stop = useCallback(() => {
    recRef.current?.abort()
    setListening(false)
    setTranscript('')
  }, [])

  return { listening, supported, transcript, start, stop }
}
