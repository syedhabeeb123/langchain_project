import React, { useState, useEffect, useRef } from "react";

const API_URL = "";

function generateUUID() {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return crypto.randomUUID();
  }
  return "thread-" + Date.now().toString(36) + "-" + Math.random().toString(36).substring(2, 9);
}

const SAMPLE_PROMPTS = [
  { label: "👟 Nike Shoes Status", text: "Where are my Nike running shoes?" },
  { label: "🧥 Denim Jacket Status", text: "What is the status of my Levi's denim jacket?" },
  { label: "↩️ Return Polo T-Shirt", text: "I want to return my Roadster polo t-shirt because the size is too small." },
  { label: "📦 Show My Orders", text: "Show me all my orders." },
  { label: "🛍️ Browse Shoes", text: "What running shoes or sneakers do you sell and what are their prices?" },
];

export default function App() {
  const [customerId, setCustomerId] = useState("customer-1");
  const [messages, setMessages] = useState([
    {
      id: "welcome",
      role: "assistant",
      text: "👋 Hi there! I'm **ShopAssist AI**, your local e-commerce support concierge.\n\nI can help you check orders, process return requests, explore available inventory, or explain store policies.",
      timestamp: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })
    }
  ]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [threadId, setThreadId] = useState(generateUUID);
  const [backendStatus, setBackendStatus] = useState("checking");
  const messagesEndRef = useRef(null);
  const inputRef = useRef(null);

  useEffect(() => {
    async function checkHealth() {
      try {
        const res = await fetch(`${API_URL}/health`, { signal: AbortSignal.timeout(3000) });
        if (res.ok) {
          setBackendStatus("connected");
        } else {
          setBackendStatus("offline");
        }
      } catch {
        setBackendStatus("offline");
      }
    }
    checkHealth();
    const interval = setInterval(checkHealth, 10000);
    return () => clearInterval(interval);
  }, []);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, busy]);

  async function handleSend(queryText) {
    const textToSend = (queryText || input).trim();
    if (!textToSend || busy) return;

    const userMessage = {
      id: generateUUID(),
      role: "user",
      text: textToSend,
      timestamp: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })
    };

    setMessages(prev => [...prev, userMessage]);
    setInput("");
    setBusy(true);

    try {
      const response = await fetch(`${API_URL}/api/chat`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-Demo-Customer-ID": customerId
        },
        body: JSON.stringify({ message: textToSend, thread_id: threadId })
      });

      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.detail || `Server returned ${response.status}`);
      }

      setMessages(prev => [
        ...prev,
        {
          id: generateUUID(),
          role: "assistant",
          text: data.answer || "No response received.",
          timestamp: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })
        }
      ]);
    } catch (error) {
      setMessages(prev => [
        ...prev,
        {
          id: generateUUID(),
          role: "assistant",
          isError: true,
          text: `⚠️ **Error connecting to ShopAssist backend:**\n${error.message}\n\nPlease verify that the FastAPI backend is running on ${API_URL}.`,
          timestamp: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })
        }
      ]);
    } finally {
      setBusy(false);
      setTimeout(() => inputRef.current?.focus(), 50);
    }
  }

  function handleReset() {
    setThreadId(generateUUID());
    setMessages([
      {
        id: generateUUID(),
        role: "assistant",
        text: `Conversation reset. Acting as **${customerId}**. How can I help you today?`,
        timestamp: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })
      }
    ]);
  }

  function handleKeyDown(e) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  }

  return (
    <div className="app-container">
      {/* Background ambient lighting */}
      <div className="ambient-glow glow-1"></div>
      <div className="ambient-glow glow-2"></div>

      <div className="chat-card">
        {/* Top Header */}
        <header className="chat-header">
          <div className="header-brand">
            <div className="logo-badge">
              <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
                <path d="M6 2L3 6v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V6l-3-4z"></path>
                <line x1="3" y1="6" x2="21" y2="6"></line>
                <path d="M16 10a4 4 0 0 1-8 0"></path>
              </svg>
            </div>
            <div>
              <div className="brand-title-row">
                <h1>ShopAssist AI</h1>
                <span className="badge-agent">Qwen3:4b Local Agent</span>
              </div>
              <p className="brand-subtitle">LangChain Tool Calling • SQLite • ChromaDB</p>
            </div>
          </div>

          <div className="header-controls">
            <div className="status-indicator">
              <span className={`status-dot ${backendStatus}`}></span>
              <span className="status-text">
                {backendStatus === "connected" ? "Backend Online" : backendStatus === "checking" ? "Checking…" : "Backend Offline"}
              </span>
            </div>

            <div className="customer-select-wrapper" title="Demo Customer Identity Header">
              <span className="customer-label">Identity:</span>
              <select
                value={customerId}
                onChange={e => {
                  setCustomerId(e.target.value);
                  setThreadId(generateUUID());
                }}
                className="customer-select"
              >
                <option value="customer-1">customer-1 (Nike Shoes, Jacket, Polo)</option>
                <option value="customer-2">customer-2 (Puma Sneakers)</option>
              </select>
            </div>

            <button onClick={handleReset} className="btn-icon" title="Start new session">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"></path>
                <path d="M3 3v5h5"></path>
              </svg>
            </button>
          </div>
        </header>

        {/* Suggestion Chips */}
        <div className="quick-prompts-bar">
          <div className="quick-prompts-track">
            {SAMPLE_PROMPTS.map((p, idx) => (
              <button
                key={idx}
                type="button"
                className="chip"
                onClick={() => handleSend(p.text)}
                disabled={busy}
              >
                {p.label}
              </button>
            ))}
          </div>
        </div>

        {/* Chat Messages */}
        <div className="messages-area">
          {messages.map(msg => (
            <div key={msg.id} className={`message-row ${msg.role}`}>
              <div className="avatar">
                {msg.role === "user" ? (
                  <span>👤</span>
                ) : (
                  <span>🤖</span>
                )}
              </div>
              <div className="message-content">
                <div className="message-header-meta">
                  <span className="sender-name">{msg.role === "user" ? "You" : "ShopAssist"}</span>
                  <span className="timestamp">{msg.timestamp}</span>
                </div>
                <div className={`message-bubble ${msg.isError ? "error" : ""}`}>
                  <p>{msg.text}</p>
                </div>
              </div>
            </div>
          ))}

          {busy && (
            <div className="message-row assistant">
              <div className="avatar">
                <span>🤖</span>
              </div>
              <div className="message-content">
                <div className="message-header-meta">
                  <span className="sender-name">ShopAssist</span>
                  <span className="timestamp">Thinking…</span>
                </div>
                <div className="message-bubble typing-bubble">
                  <span className="dot"></span>
                  <span className="dot"></span>
                  <span className="dot"></span>
                  <span className="typing-label">Executing tools & analyzing response</span>
                </div>
              </div>
            </div>
          )}
          <div ref={messagesEndRef} />
        </div>

        {/* Input Form */}
        <footer className="chat-footer">
          <form
            onSubmit={e => {
              e.preventDefault();
              handleSend();
            }}
            className="input-form"
          >
            <input
              ref={inputRef}
              type="text"
              value={input}
              onChange={e => setInput(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="Ask about orders, returns, warranty, or store inventory…"
              disabled={busy}
              autoFocus
            />
            <button
              type="submit"
              className="send-button"
              disabled={busy || !input.trim()}
              title="Send message"
            >
              {busy ? (
                <div className="spinner"></div>
              ) : (
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round">
                  <line x1="22" y1="2" x2="11" y2="13"></line>
                  <polygon points="22 2 15 22 11 13 2 9 22 2"></polygon>
                </svg>
              )}
            </button>
          </form>
          <div className="footer-disclaimer">
            <span>🛡️ Demo Mode: Requests authenticated via <code>X-Demo-Customer-ID: {customerId}</code></span>
            <span>•</span>
            <span>FastAPI: <code>{API_URL || "via Vite proxy (/api)"}</code></span>
          </div>
        </footer>
      </div>
    </div>
  );
}
