# Ejemplo de Integración con React

Este documento muestra cómo conectar el frontend React con el backend de Azure AI Assistant.

## 1. Iniciar el Servidor Backend

```bash
cd backend
python assistant_websocket.py
```

El servidor estará disponible en:
- API: `http://localhost:8000`
- WebSocket: `ws://localhost:8000/ws/chat`
- Health Check: `http://localhost:8000/health`

## 2. Código React para Conectarse

### Hook personalizado para el WebSocket

```jsx
// src/hooks/useAIChat.js
import { useState, useEffect, useRef, useCallback } from 'react';

export const useAIChat = (userId) => {
  const [messages, setMessages] = useState([]);
  const [isConnected, setIsConnected] = useState(false);
  const [isProcessing, setIsProcessing] = useState(false);
  const [threadId, setThreadId] = useState(null);
  const ws = useRef(null);

  useEffect(() => {
    // Conectar al WebSocket
    ws.current = new WebSocket('ws://localhost:8000/ws/chat');

    ws.current.onopen = () => {
      console.log('✅ Conectado al asistente');

      // Inicializar sesión
      ws.current.send(JSON.stringify({
        type: 'init',
        user_id: userId
      }));
    };

    ws.current.onmessage = (event) => {
      const data = JSON.parse(event.data);

      switch(data.type) {
        case 'session_ready':
          setIsConnected(true);
          setThreadId(data.thread_id);

          if (!data.is_new_session) {
            // Mostrar mensaje de bienvenida cuando se recupera historial
            setMessages(prev => [{
              type: 'system',
              content: '💾 Historial de conversación recuperado'
            }, ...prev]);
          }
          break;

        case 'processing':
          setIsProcessing(true);
          break;

        case 'bot_message':
          setIsProcessing(false);
          setMessages(prev => [...prev, {
            type: 'bot',
            content: data.message
          }]);
          break;

        case 'session_cleared':
          setMessages([]);
          setMessages([{
            type: 'system',
            content: data.message
          }]);
          break;

        case 'error':
          setIsProcessing(false);
          console.error('Error:', data.message);
          setMessages(prev => [...prev, {
            type: 'error',
            content: data.message
          }]);
          break;
      }
    };

    ws.current.onerror = (error) => {
      console.error('❌ WebSocket error:', error);
      setIsConnected(false);
    };

    ws.current.onclose = () => {
      console.log('🔌 Desconectado del asistente');
      setIsConnected(false);
    };

    return () => {
      if (ws.current) {
        ws.current.close();
      }
    };
  }, [userId]);

  const sendMessage = useCallback((message) => {
    if (!isConnected) {
      console.error('No conectado');
      return;
    }

    // Agregar mensaje del usuario
    setMessages(prev => [...prev, {
      type: 'user',
      content: message
    }]);

    // Enviar al servidor
    ws.current.send(JSON.stringify({
      type: 'message',
      message: message
    }));
  }, [isConnected]);

  const clearSession = useCallback(() => {
    if (!isConnected) return;

    ws.current.send(JSON.stringify({
      type: 'clear_session'
    }));
  }, [isConnected]);

  return {
    messages,
    isConnected,
    isProcessing,
    threadId,
    sendMessage,
    clearSession
  };
};
```

### Componente de Chat

```jsx
// src/components/AIChat.jsx
import React, { useState } from 'react';
import { useAIChat } from '../hooks/useAIChat';

export const AIChat = () => {
  const [inputMessage, setInputMessage] = useState('');
  const userId = 'usuario_123'; // Puedes obtener esto del contexto de autenticación

  const {
    messages,
    isConnected,
    isProcessing,
    threadId,
    sendMessage,
    clearSession
  } = useAIChat(userId);

  const handleSubmit = (e) => {
    e.preventDefault();
    if (inputMessage.trim() && !isProcessing) {
      sendMessage(inputMessage);
      setInputMessage('');
    }
  };

  return (
    <div className="chat-container">
      {/* Header */}
      <div className="chat-header">
        <h2>SIKA AI Assistant</h2>
        <div className="status">
          {isConnected ? (
            <span className="connected">● Conectado</span>
          ) : (
            <span className="disconnected">● Desconectado</span>
          )}
        </div>
        {threadId && (
          <div className="thread-info">
            Session ID: {threadId.substring(0, 8)}...
          </div>
        )}
      </div>

      {/* Mensajes */}
      <div className="messages-container">
        {messages.map((msg, index) => (
          <div key={index} className={`message message-${msg.type}`}>
            {msg.type === 'user' && <strong>Tú: </strong>}
            {msg.type === 'bot' && <strong>🤖 Asistente: </strong>}
            {msg.type === 'system' && <strong>ℹ️ Sistema: </strong>}
            <span>{msg.content}</span>
          </div>
        ))}

        {isProcessing && (
          <div className="message message-processing">
            ⏳ Procesando...
          </div>
        )}
      </div>

      {/* Input */}
      <form onSubmit={handleSubmit} className="chat-input">
        <input
          type="text"
          value={inputMessage}
          onChange={(e) => setInputMessage(e.target.value)}
          placeholder="Escribe tu mensaje..."
          disabled={!isConnected || isProcessing}
        />
        <button
          type="submit"
          disabled={!isConnected || isProcessing || !inputMessage.trim()}
        >
          Enviar
        </button>
        <button
          type="button"
          onClick={clearSession}
          disabled={!isConnected}
          className="clear-button"
        >
          🗑️ Limpiar Historial
        </button>
      </form>
    </div>
  );
};
```

### Estilos CSS Básicos

```css
/* src/components/AIChat.css */
.chat-container {
  display: flex;
  flex-direction: column;
  height: 100vh;
  max-width: 800px;
  margin: 0 auto;
  border: 1px solid #ddd;
}

.chat-header {
  padding: 1rem;
  background: #007bff;
  color: white;
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.status .connected {
  color: #00ff00;
}

.status .disconnected {
  color: #ff6b6b;
}

.thread-info {
  font-size: 0.8rem;
  opacity: 0.8;
}

.messages-container {
  flex: 1;
  overflow-y: auto;
  padding: 1rem;
  background: #f5f5f5;
}

.message {
  margin-bottom: 1rem;
  padding: 0.75rem;
  border-radius: 8px;
}

.message-user {
  background: #e3f2fd;
  text-align: right;
}

.message-bot {
  background: white;
  border: 1px solid #ddd;
}

.message-system {
  background: #fff9c4;
  text-align: center;
  font-style: italic;
}

.message-error {
  background: #ffebee;
  color: #c62828;
}

.message-processing {
  background: #f0f0f0;
  text-align: center;
  font-style: italic;
}

.chat-input {
  padding: 1rem;
  background: white;
  border-top: 1px solid #ddd;
  display: flex;
  gap: 0.5rem;
}

.chat-input input {
  flex: 1;
  padding: 0.75rem;
  border: 1px solid #ddd;
  border-radius: 4px;
  font-size: 1rem;
}

.chat-input button {
  padding: 0.75rem 1.5rem;
  background: #007bff;
  color: white;
  border: none;
  border-radius: 4px;
  cursor: pointer;
}

.chat-input button:disabled {
  background: #ccc;
  cursor: not-allowed;
}

.clear-button {
  background: #dc3545 !important;
}
```

## 3. Usar el Componente

```jsx
// src/App.jsx
import React from 'react';
import { AIChat } from './components/AIChat';
import './components/AIChat.css';

function App() {
  return (
    <div className="App">
      <AIChat />
    </div>
  );
}

export default App;
```

## 4. Características

✅ **Sesiones Persistentes**: El historial se mantiene entre reconexiones
✅ **Recuperación Automática**: Al reconectarse con el mismo user_id, recupera el historial
✅ **Indicador de Procesamiento**: Muestra cuando el asistente está pensando
✅ **Limpieza de Sesión**: Permite borrar el historial si lo deseas
✅ **Manejo de Errores**: Muestra errores de conexión o procesamiento

## 5. Protocolo de Mensajes

### Inicialización
```json
{
  "type": "init",
  "user_id": "usuario_123"
}
```

### Enviar Mensaje
```json
{
  "type": "message",
  "message": "¿Qué tipo de membrana es Sikalastic-560?"
}
```

### Limpiar Sesión
```json
{
  "type": "clear_session"
}
```

### Respuestas del Servidor

**Sesión Lista:**
```json
{
  "type": "session_ready",
  "message": "Sesión recuperada. Tu historial está disponible.",
  "thread_id": "thread_abc123",
  "is_new_session": false
}
```

**Mensaje del Bot:**
```json
{
  "type": "bot_message",
  "message": "Sikalastic-560 es una membrana líquida...",
  "status": "success"
}
```

**Procesando:**
```json
{
  "type": "processing",
  "message": "Procesando tu mensaje..."
}
```

## 6. Notas Importantes

- 💾 Las conversaciones se guardan automáticamente
- 🔄 El mismo `user_id` siempre recupera su historial
- 🗑️ Usa `clear_session` solo cuando quieras borrar todo
- 🔌 La conexión WebSocket se reconecta automáticamente
