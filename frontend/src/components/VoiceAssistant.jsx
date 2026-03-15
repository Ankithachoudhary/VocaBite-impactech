// src/components/VoiceAssistant.jsx
import { useState, useRef, useEffect } from 'react'
import { useSpeech } from '../hooks/useSpeech'

const QUICK_CMDS = [
  'Order 2 Burgers', 'Suggest something under ₹150',
  'Show combos', 'Track my order', "I'm hungry", 'Cancel my order'
]

const PAYMENT_OPTIONS = [
  { method: 'cash', label: '💵 Cash on Delivery' },
  { method: 'upi',  label: '📱 UPI / Online' },
]

export default function VoiceAssistant({ messages, lang, onCommand, onOrderItem, showPayment, pendingItems, onPaymentSelect }) {
  const [text,    setText]    = useState('')
  const [loading, setLoading] = useState(false)
  const chatRef = useRef(null)

  const handleCmd = async (cmd) => {
    setText('')
    setLoading(true)
    await onCommand(cmd)
    setLoading(false)
  }

  const { listening, supported, transcript, start, stop } = useSpeech(handleCmd, lang)

  useEffect(() => {
    if (chatRef.current) chatRef.current.scrollTop = chatRef.current.scrollHeight
  }, [messages])

  const SENTIMENT_COLORS = {
    sad: '#ff5e7d', happy: '#00ff9d', tired: '#f5a623',
    hungry: '#a87cff', stressed: '#ff8c42', excited: '#00c8ff', neutral: '#5b7a99'
  }

  const lastSentiment = [...messages].reverse().find(m => m.role === 'bot' && m.sentiment)?.sentiment || 'neutral'

  return (
    <div className="voice-panel">
      <h2 className="panel-title">🤖 AI ASSISTANT</h2>

      {/* Orb */}
      <div className="orb-wrap">
        <div
          className={`orb ${listening ? 'listening' : ''} ${!supported ? 'disabled' : ''}`}
          onClick={listening ? stop : start}
          style={{ '--orb-color': SENTIMENT_COLORS[lastSentiment] }}
        >
          <div className="ring r1" /><div className="ring r2" /><div className="ring r3" />
          <span className="orb-icon">{listening ? '🔴' : '🎙️'}</span>
        </div>
        <p className="orb-label">
          {!supported ? 'USE TEXT' : listening ? (transcript || 'LISTENING...') : 'TAP TO SPEAK'}
        </p>
        {listening && <div className="sound-wave"><span/><span/><span/><span/><span/></div>}
      </div>

      {/* Sentiment indicator */}
      {lastSentiment !== 'neutral' && (
        <div className="mood-strip" style={{ background: SENTIMENT_COLORS[lastSentiment] + '22', borderColor: SENTIMENT_COLORS[lastSentiment] }}>
          <span style={{ color: SENTIMENT_COLORS[lastSentiment] }}>
            {{ sad:'😔', happy:'😄', tired:'😴', hungry:'🍔', stressed:'😰', excited:'🎉' }[lastSentiment]} Mood: {lastSentiment}
          </span>
        </div>
      )}

      {/* Chat */}
      <div className="chat-box" ref={chatRef}>
        {messages.map((msg, i) => (
          <div key={i} className={`chat-msg ${msg.role}`}>
            <div className="bubble" style={{ whiteSpace: 'pre-line' }}>{msg.text}</div>

            {/* AI Suggestion cards */}
            {msg.items && msg.items.length > 0 && (
              <div className="sug-cards">
                {msg.items.slice(0,4).map((item, j) => (
                  <div key={j} className="sug-card" onClick={() => onOrderItem(item.item_name)}>
                    <img src={item.image_url} alt={item.item_name} className="sug-img" onError={e => e.target.style.display='none'} />
                    <span className="sug-emoji">{item.emoji}</span>
                    <span className="sug-name">{item.item_name}</span>
                    <span className="sug-price">₹{item.price}</span>
                    {item.is_veg ? <span className="veg-dot">🟢</span> : <span className="veg-dot">🔴</span>}
                  </div>
                ))}
              </div>
            )}

            {/* Combo cards */}
            {msg.combos && msg.combos.length > 0 && (
              <div className="sug-cards">
                {msg.combos.map((c, j) => (
                  <div key={j} className="sug-card combo-card" onClick={() => onCommand(`order combo ${c.name}`)}>
                    <span className="sug-emoji">{c.emoji}</span>
                    <span className="sug-name">{c.name}</span>
                    <span className="sug-price">₹{c.price} <s className="saving">Save ₹{c.saving}</s></span>
                  </div>
                ))}
              </div>
            )}

            {/* Bill preview in chat */}
            {msg.bill && (
              <div className="chat-bill">
                <div className="cb-row"><span>Subtotal</span><span>₹{msg.bill.subtotal}</span></div>
                <div className="cb-row"><span>Tax</span><span>₹{msg.bill.tax}</span></div>
                <div className="cb-row"><span>Delivery</span><span>₹{msg.bill.delivery_fee}</span></div>
                <div className="cb-row total"><span>Total</span><span>₹{msg.bill.total}</span></div>
              </div>
            )}
          </div>
        ))}

        {loading && (
          <div className="chat-msg bot">
            <div className="bubble typing"><span/><span/><span/></div>
          </div>
        )}
      </div>

      {/* Payment selector */}
      {showPayment && (
        <div className="payment-strip">
          <p className="pay-label">Choose payment method:</p>
          <div className="pay-btns">
            {PAYMENT_OPTIONS.map(opt => (
              <button key={opt.method} className="pay-opt-btn" onClick={() => onPaymentSelect(opt.method)}>
                {opt.label}
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Text input */}
      <div className="input-row">
        <input
          className="text-input"
          placeholder={lang === 'hi' ? 'यहाँ टाइप करें...' : lang === 'te' ? 'ఇక్కడ టైప్ చేయండి...' : 'Or type a command...'}
          value={text}
          onChange={e => setText(e.target.value)}
          onKeyDown={e => e.key === 'Enter' && text.trim() && handleCmd(text)}
          disabled={loading}
        />
        <button className="send-btn" onClick={() => text.trim() && handleCmd(text)} disabled={loading || !text.trim()}>
          {loading ? '…' : '▶'}
        </button>
      </div>

      {/* Quick commands */}
      <div className="quick-row">
        <span className="qc-label">QUICK:</span>
        {QUICK_CMDS.map(cmd => (
          <button key={cmd} className="qc-btn" onClick={() => handleCmd(cmd)}>{cmd}</button>
        ))}
      </div>
    </div>
  )
}
