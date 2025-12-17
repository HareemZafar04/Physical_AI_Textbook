import React, { useEffect, useRef, useState } from 'react';
import './ChatWidget.css';

// Local ClientOnly wrapper for React compatibility
const ClientOnly = ({ children }) => {
  if (typeof window === "undefined") return null;
  return children;
};

// Helper function to get auth token
const getAuthToken = () => {
  return localStorage.getItem('better-auth-token') || sessionStorage.getItem('better-auth-token');
};

/**
 * Client-only component to avoid using document/window during SSR.
 * Move any DOM or global-window usage into the useEffect below or dynamically import modules there.
 */
function ChatWidgetClient(props) {
  const [isOpen, setIsOpen] = useState(false);
  const [messages, setMessages] = useState([]);
  const [inputValue, setInputValue] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [selectedText, setSelectedText] = useState('');
  const [selectedAgent, setSelectedAgent] = useState('default'); // Default to regular chat
  const [availableAgents, setAvailableAgents] = useState([]);
  const messagesEndRef = useRef(null);
  const inputRef = useRef(null);

  // Fetch available agents on component mount
  useEffect(() => {
    const fetchAgents = async () => {
      try {
        // Get backend URL from props or use default
        const backendUrl = props.ragBackendUrl || (typeof window !== 'undefined' ? window.ENV?.RAG_BACKEND_URL : null) || process.env.RAG_BACKEND_URL || 'http://localhost:8000';

        // Get auth token and add to headers if available
        const token = getAuthToken();
        const headers = {
          'Content-Type': 'application/json'
        };
        if (token) {
          headers['Authorization'] = `Bearer ${token}`;
        }

        const response = await fetch(`${backendUrl}/subagents`, {
          method: 'GET',
          headers: headers
        });
        if (response.ok) {
          const data = await response.json();
          setAvailableAgents(data.subagents || []);
        }
      } catch (error) {
        console.error('Error fetching agents:', error);
      }
    };

    fetchAgents();
  }, [props.ragBackendUrl]);

  useEffect(() => {
    // Safe: runs only in the browser
    const handleTextSelection = () => {
      const sel = window.getSelection?.().toString().trim();
      if (sel) setSelectedText(sel);
    };
    const handleContextMenu = (e) => {
      // optional: prevent default or show custom menu
    };

    document.addEventListener('mouseup', handleTextSelection);
    document.addEventListener('contextmenu', handleContextMenu);
    return () => {
      document.removeEventListener('mouseup', handleTextSelection);
      document.removeEventListener('contextmenu', handleContextMenu);
    };
  }, []);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const handleSend = async (e) => {
    e?.preventDefault();
    if (!inputValue.trim() || isLoading) return;

    const userMessage = { id: Date.now(), text: inputValue, sender: 'user' };
    const newMessages = [...messages, userMessage];
    setMessages(newMessages);
    setInputValue('');
    setIsLoading(true);

    try {
      // Get backend URL from props or use default
      const backendUrl = props.ragBackendUrl || (typeof window !== 'undefined' ? window.ENV?.RAG_BACKEND_URL : null) || process.env.RAG_BACKEND_URL || 'http://localhost:8000';

      // Get auth token and add to headers if available
      const token = getAuthToken();
      const baseHeaders = {
        'Content-Type': 'application/json'
      };
      if (token) {
        baseHeaders['Authorization'] = `Bearer ${token}`;
      }

      let response;

      // If a specific agent is selected (not default), call the subagent endpoint
      if (selectedAgent !== 'default') {
        response = await fetch(`${backendUrl}/subagent-call`, {
          method: 'POST',
          headers: baseHeaders,
          body: JSON.stringify({
            subagent_name: selectedAgent,
            query: inputValue,
            context: {
              selected_text: selectedText,
              history: newMessages.filter(m => m.sender === 'user').map(msg => ({ role: 'user', content: msg.text }))
            }
          })
        });
      } else {
        // Use regular RAG query
        if (selectedText) {
          response = await fetch(`${backendUrl}/api/query-selected`, {
            method: 'POST',
            headers: baseHeaders,
            body: JSON.stringify({
              selected_text: selectedText,
              query: inputValue,
              history: newMessages.filter(m => m.sender === 'user').map(msg => ({ role: 'user', content: msg.text }))
            })
          });
          setSelectedText('');
        } else {
          response = await fetch(`${backendUrl}/api/query`, {
            method: 'POST',
            headers: baseHeaders,
            body: JSON.stringify({
              query: inputValue,
              history: newMessages.filter(m => m.sender === 'user').map(msg => ({ role: 'user', content: msg.text }))
            })
          });
        }
      }

      if (!response.ok) {
        // Check if it's an authentication error
        if (response.status === 401) {
          throw new Error(`Authentication required: ${response.status}. Please make sure you're logged in.`);
        } else {
          throw new Error(`API request failed: ${response.status} - ${response.statusText}`);
        }
      }
      const data = await response.json();

      // Format the response based on whether it's from a subagent or regular query
      let botResponse;
      if (selectedAgent !== 'default') {
        // Format subagent response (it might be a complex object)
        if (data.result && typeof data.result === 'object') {
          botResponse = JSON.stringify(data.result, null, 2);
        } else {
          botResponse = data.result || 'Subagent response received';
        }
      } else {
        // Handle different possible response structures from the backend
        if (data.answer) {
          botResponse = data.answer;
        } else if (data.response) {
          botResponse = data.response;
        } else if (data.passages && Array.isArray(data.passages)) {
          // If it's the QueryResponse format
          botResponse = data.passages.map(p => p.text).join('\n\n') || 'Response received';
        } else {
          botResponse = data.text || data.message || 'Response received';
        }
      }

      setMessages(prev => [...prev, { id: Date.now() + 1, text: botResponse, sender: 'bot' }]);
    } catch (err) {
      console.error('Error sending message:', err);
      setMessages(prev => [...prev, { id: Date.now() + 1, text: `Sorry, I encountered an error: ${err.message}`, sender: 'bot' }]);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="chat-widget-root">
      {!isOpen && (
        <button
          className="chat-widget-button"
          onClick={() => setIsOpen(true)}
          aria-label="Open chat"
        >
          💬
        </button>
      )}
      {isOpen && (
        <div className="chat-widget-panel">
          <div className="chat-widget-header">
            <div className="chat-header-title">AI Assistant</div>
            <div className="chat-header-actions">
              <button
                className="chat-clear-button"
                onClick={() => setIsOpen(false)}
                aria-label="Close chat"
              >
                ✕
              </button>
            </div>
          </div>
          <div className="chat-messages">
            {messages.length === 0 ? (
              <div className="chat-welcome-message">
                Hello! How can I help you today?
              </div>
            ) : (
              messages.map(m => (
                <div key={m.id} className={`chat-message ${m.sender}-message`}>
                  <div className="message-content">{m.text}</div>
                </div>
              ))
            )}
            {isLoading && (
              <div className="chat-message bot-message">
                <div className="message-content">
                  <div className="typing-indicator">
                    <span></span>
                    <span></span>
                    <span></span>
                  </div>
                </div>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>

          {/* Agent Selection Dropdown */}
          <div className="agent-selector">
            <label htmlFor="agent-select">Agent:</label>
            <select
              id="agent-select"
              value={selectedAgent}
              onChange={(e) => setSelectedAgent(e.target.value)}
              disabled={isLoading}
            >
              <option value="default">Default (RAG)</option>
              {availableAgents.map(agent => (
                <option key={agent.name} value={agent.name}>
                  {agent.name} - {agent.description || 'No description'}
                </option>
              ))}
            </select>
          </div>

          <form onSubmit={handleSend} className="chat-input-form">
            <input
              ref={inputRef}
              className="chat-input"
              value={inputValue}
              onChange={e => setInputValue(e.target.value)}
              placeholder="Type a message..."
              disabled={isLoading}
            />
            <button type="submit" className="chat-send-button" disabled={isLoading}>Send</button>
          </form>
        </div>
      )}
    </div>
  );
}

export default function ChatWidget(props) {
  return (
    <ClientOnly fallback={null}>
      <ChatWidgetClient {...props} />
    </ClientOnly>
  );
}
