import React, { useState, useRef, useEffect } from 'react';
import { Bot, Send, X, Loader } from 'lucide-react';
import api from '../api/axios';

export default function Chatbot() {
  const [isOpen, setIsOpen] = useState(false);
  const [messages, setMessages] = useState([
    { text: "Hi! I'm your medical assistant. Ask me anything about brain scans, patient care, or how to use this system.", isUser: false }
  ]);
  const [inputValue, setInputValue] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const scrollRef = useRef(null);

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages, isLoading]);

  const handleSend = async () => {
    if (!inputValue.trim()) return;

    const userMessage = inputValue.trim();
    setMessages(prev => [...prev, { text: userMessage, isUser: true }]);
    setInputValue('');
    setIsLoading(true);

    try {
      const response = await api.post('/api/chat', {
        message: userMessage
      });
      setMessages(prev => [...prev, { text: response.data.response, isUser: false }]);
    } catch (error) {
      setMessages(prev => [...prev, { text: "⚠️ Error connecting to AI. Please ensure the backend is running.", isUser: false }]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleKeyPress = (e) => {
    if (e.key === 'Enter') {
      handleSend();
    }
  };

  return (
    <div style={{ position: 'fixed', bottom: '2rem', right: '2rem', zIndex: 9999 }}>
      
      {/* Chat Window */}
      {isOpen && (
        <div className="glass-card" style={{ 
          position: 'absolute', 
          bottom: '5rem', 
          right: '0', 
          width: '380px', 
          height: '500px', 
          padding: 0,
          display: 'flex', 
          flexDirection: 'column',
          overflow: 'hidden',
          animation: 'fadeIn 0.2s ease-out'
        }}>
          {/* Header */}
          <div style={{ 
            background: 'linear-gradient(135deg, var(--accent-primary) 0%, var(--accent-primary-hover) 100%)',
            padding: '1rem',
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center'
          }}>
            <h3 style={{ margin: 0, fontSize: '1.1rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <Bot size={20} /> MedAssist AI
            </h3>
            <button 
              onClick={() => setIsOpen(false)}
              style={{ background: 'transparent', border: 'none', color: 'white', cursor: 'pointer' }}
            >
              <X size={20} />
            </button>
          </div>

          {/* Messages */}
          <div ref={scrollRef} style={{ flex: 1, overflowY: 'auto', padding: '1rem', display: 'flex', flexDirection: 'column', gap: '1rem' }}>
            {messages.map((msg, idx) => (
              <div key={idx} style={{ 
                alignSelf: msg.isUser ? 'flex-end' : 'flex-start',
                maxWidth: '80%',
                background: msg.isUser ? 'linear-gradient(135deg, var(--accent-primary) 0%, var(--accent-primary-hover) 100%)' : 'rgba(255,255,255,0.05)',
                border: msg.isUser ? 'none' : '1px solid var(--glass-border)',
                padding: '0.75rem 1rem',
                borderRadius: msg.isUser ? '16px 16px 0 16px' : '16px 16px 16px 0',
                color: 'white',
                fontSize: '0.9rem',
                lineHeight: '1.4'
              }}>
                {msg.text}
              </div>
            ))}
            {isLoading && (
              <div style={{ alignSelf: 'flex-start', alignItems: 'center', display: 'flex', gap: '0.5rem', color: 'var(--text-muted)' }}>
                <Loader className="spinner" size={16} /> AI is thinking...
              </div>
            )}
          </div>

          {/* Input Area */}
          <div style={{ padding: '1rem', borderTop: '1px solid var(--glass-border)', display: 'flex', gap: '0.5rem' }}>
            <input 
              type="text" 
              className="input-field" 
              placeholder="Ask a medical question..." 
              value={inputValue}
              onChange={e => setInputValue(e.target.value)}
              onKeyPress={handleKeyPress}
              disabled={isLoading}
              style={{ margin: 0 }}
            />
            <button 
              className="btn-primary" 
              onClick={handleSend}
              disabled={isLoading || !inputValue.trim()}
              style={{ padding: '0.75rem', borderRadius: '50%', display: 'flex', alignItems: 'center', justifyContent: 'center' }}
            >
              <Send size={18} />
            </button>
          </div>
        </div>
      )}

      {/* Fab Button */}
      <button 
        className="btn-primary"
        onClick={() => setIsOpen(!isOpen)}
        style={{ 
          width: '64px', height: '64px', borderRadius: '50%', padding: 0, 
          display: 'flex', alignItems: 'center', justifyContent: 'center',
          boxShadow: '0 8px 32px rgba(102, 126, 234, 0.5)'
        }}
      >
        {isOpen ? <X size={28} /> : <Bot size={28} />}
      </button>

      <style>{`
        .spinner { animation: spin 2s linear infinite; }
        @keyframes spin { 100% { transform: rotate(360deg); } }
        @keyframes fadeIn { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: translateY(0); } }
      `}</style>
    </div>
  );
}
