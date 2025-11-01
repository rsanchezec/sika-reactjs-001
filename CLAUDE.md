# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

SIKA AI Assistant is a conversational AI chatbot with a ChatGPT-style interface, built using React + FastAPI + WebSockets + Azure AI. The application features **dual-mode interaction** (text and voice), persistent sessions, real-time communication, and Azure AI integration for intelligent responses.

**Key Features:**
- 💬 **Text Mode**: Traditional text-based chat with full history persistence
- 🎤 **Voice Mode**: Real-time voice conversation using Azure Voice Live API
- 🔄 **Shared Context**: Both modes use the same Azure AI Agent for coherent conversations
- 💾 **Persistent Sessions**: Conversation history maintained across sessions

## Architecture

### Monorepo Structure
- **frontend/**: React application with Vite (port 5173)
- **backend/**: FastAPI WebSocket server (port 8000)

### Backend Architecture

The backend uses a **dual WebSocket architecture** with separate servers for text and voice modes:

#### Text Mode Server (Port 8000)

1. **assistant_websocket.py** (Primary - Text Chat)
   - Production server with Azure AI integration
   - Manages persistent chat sessions using Azure AI Threads
   - WebSocket endpoint: `ws://localhost:8000/ws/chat`
   - Main class: `PersistentChatManager` orchestrates connections and sessions
   - Delegates to `ProductionAssistant` (from call_agent.py) for AI operations

2. **main.py** (Basic - No AI)
   - Simple fallback server without Azure AI
   - Basic echo-style responses for testing
   - Main class: `ConnectionManager` handles WebSocket connections

#### Voice Mode Server (Port 8001)

1. **voice_websocket.py** (Voice Chat)
   - WebSocket server for real-time voice conversation
   - WebSocket endpoint: `ws://localhost:8001/ws/voice`
   - Main class: `VoiceConnectionManager` manages voice sessions
   - Uses the **same AZURE_AGENT_ID** as text mode for context coherence
   - Delegates to `VoiceManager` for Azure Voice Live API operations

2. **voice_manager.py** (Azure Voice Live Integration)
   - Core voice processing class
   - Manages connection to Azure Voice Live API
   - Handles audio streaming (24kHz, 16-bit PCM, mono)
   - Provides callbacks for transcriptions and responses
   - Features: VAD, noise suppression, echo cancellation, TTS

**Key Design Decision:** Both servers use the same `AZURE_AGENT_ID` to ensure the AI agent maintains context awareness, even though Azure Voice Live may manage its own conversation state internally.

#### Key Backend Classes

**ProductionAssistant** (call_agent.py):
- Core Azure AI integration class
- Manages Azure AI Agents and Threads (conversation contexts)
- Thread lifecycle: create_session() → send_message() → cleanup_thread()
- Maintains `user_threads` dictionary mapping user_id → thread_id (in-memory)
- Note: In production, this should use a database instead of in-memory storage

**PersistentChatManager** (assistant_websocket.py):
- WebSocket connection manager
- Wraps ProductionAssistant for real-time communication
- Handles WebSocket protocol (init, message, clear_session, get_stats)
- Maintains `active_connections` dictionary for WebSocket management

### Frontend Architecture

**ChatInterface.jsx** (Main Component):
- Handles **dual WebSocket** connections for text and voice modes
- Generates unique user_id on mount: `user_${Date.now()}_${Math.random()}`
- Manages state for both text and voice sessions

**Text Mode Flow:**
1. Connect to `ws://localhost:8000/ws/chat`
2. Send 'init' message with user_id
3. Wait for 'session_ready' response
4. Exchange text messages with bot

**Voice Mode Flow:**
1. User clicks microphone button → activates voice mode
2. Connect to `ws://localhost:8001/ws/voice`
3. Request microphone access from browser
4. Stream audio to server (PCM 16-bit, 24kHz, mono)
5. Receive transcriptions and display in chat
6. Audio responses played automatically by Azure Voice Live
7. Click microphone again to deactivate

**Important:** Only one mode is active at a time. When voice mode activates, text input is disabled. Both modes share the same chat message display.

**App.jsx**:
- Minimal wrapper that renders ChatInterface

## Development Commands

### Backend Setup & Run

```bash
cd backend

# Create and activate virtual environment with Python 3.11
uv venv --python 3.11
.venv\Scripts\activate  # Windows
source .venv/bin/activate  # macOS/Linux

# Install dependencies
uv pip install -r requirements.txt

# Run Text Mode server (Port 8000)
uv run python assistant_websocket.py

# Run Voice Mode server (Port 8001) - IN SEPARATE TERMINAL
uv run python voice_websocket.py

# OR run basic server (no AI)
python main.py
```

**For full functionality, run BOTH servers simultaneously:**
- Terminal 1: `uv run python assistant_websocket.py` (text mode)
- Terminal 2: `uv run python voice_websocket.py` (voice mode)

### Frontend Setup & Run

```bash
cd frontend

# Install dependencies
npm install

# Development server
npm run dev

# Production build
npm run build

# Preview production build
npm run preview
```

### Quick Start (Both Services)

The START.bat file in the root can launch both services on Windows.

## Configuration

### Required Environment Variables (backend/.env)

For full functionality (text + voice), create `backend/.env`:

```env
# ===== AZURE AI AGENT (REQUIRED) =====
PROJECT_CONNECTION_STRING=your_project_connection_string
AZURE_AGENT_ID=your_agent_id  # SAME ID used by both text and voice modes
MODEL_DEPLOYMENT_NAME=gpt-4

# ===== SESSION MANAGEMENT (OPTIONAL) =====
THREAD_RETENTION_DAYS=30
MAX_THREADS_PER_USER=5
AUTO_CLEANUP_ENABLED=true

# ===== AZURE VOICE LIVE API (REQUIRED for voice mode) =====
AZURE_VOICELIVE_ENDPOINT=https://your-endpoint.azure.com
AI_FOUNDRY_AGENT_CONNECTION_STRING=your_agent_connection_string
AZURE_VOICELIVE_API_VERSION=2025-10-01
```

**Important:** The `AZURE_AGENT_ID` must be the same for both text and voice modes to maintain conversation coherence.

### WebSocket Protocol

#### Text Mode Protocol (`ws://localhost:8000/ws/chat`)

**Client → Server Messages:**
- `{"type": "init", "user_id": "user_123"}` - Initialize session
- `{"type": "message", "message": "user question"}` - Send message
- `{"type": "clear_session"}` - Clear conversation history

**Server → Client Messages:**
- `{"type": "session_ready", "thread_id": "...", "is_new_session": bool}` - Session initialized
- `{"type": "processing"}` - AI is thinking
- `{"type": "bot_message", "message": "...", "status": "success"}` - AI response
- `{"type": "session_cleared"}` - History cleared
- `{"type": "error", "message": "..."}` - Error occurred

#### Voice Mode Protocol (`ws://localhost:8001/ws/voice`)

**Client → Server Messages:**
- `{"type": "init_voice", "user_id": "user_123"}` - Initialize voice session
- `<binary audio data>` - Stream audio chunks (PCM 16-bit, 24kHz, mono)
- `{"type": "stop_voice"}` - Stop voice session

**Server → Client Messages:**
- `{"type": "voice_session_ready", "session_id": "..."}` - Voice session initialized
- `{"type": "user_transcript", "text": "..."}` - User speech transcribed
- `{"type": "agent_text", "text": "..."}` - Agent text response
- `{"type": "agent_transcript", "text": "..."}` - Agent audio transcription
- `{"type": "voice_session_stopped"}` - Session stopped
- `{"type": "error", "message": "..."}` - Error occurred

**Note:** Audio playback is handled directly by Azure Voice Live on the client side (browser receives and plays audio automatically).

## Important Implementation Details

### Session Persistence
- Sessions are stored in-memory in `ProductionAssistant.user_threads` dictionary
- When a user reconnects with the same user_id, their Azure AI Thread is recovered
- **Production Warning**: The in-memory storage means sessions are lost on server restart. For production, implement database persistence.

### User ID Generation
- Frontend generates user_id on component mount: `user_${timestamp}_${random}`
- Stored in a useRef to persist across re-renders but not across page reloads
- Browser refresh = new user_id = new session

### Azure AI Thread Management
- Each user gets one persistent Thread (conversation context)
- Threads maintain full message history in Azure AI
- `create_session(user_id, persistent=True)` creates or retrieves Thread
- `cleanup_thread(thread_id, user_id)` permanently deletes a Thread
- Auto-cleanup controlled by `AUTO_CLEANUP_ENABLED` env var

### Connection Flow
1. Frontend WebSocket connects
2. Frontend sends init message with user_id
3. Backend creates/retrieves Azure AI Thread
4. Backend responds with session_ready
5. Frontend enables messaging interface
6. User messages trigger Azure AI processing
7. Responses stream back through WebSocket

## Testing & Debugging

### Health Check Endpoints
```bash
# Server status
curl http://localhost:8000/

# Health check with statistics
curl http://localhost:8000/health

# Detailed statistics
curl http://localhost:8000/api/stats
```

### Common Issues

**"Session not initialized" error:**
- Ensure init message was sent and session_ready was received
- Check browser console for WebSocket connection status
- Verify backend is running and Azure credentials are valid

**Messages not getting responses:**
- Verify AZURE_AGENT_ID is correct
- Check Azure account has credits/quota
- Review backend terminal for Azure API errors
- Confirm MODEL_DEPLOYMENT_NAME matches your Azure deployment

**Session history not persisting:**
- user_id changes on page refresh (by design)
- Sessions lost on backend restart (in-memory storage)
- Check AUTO_CLEANUP_ENABLED setting

## Dependencies

### Backend (Python 3.8+)
- fastapi - Async web framework
- uvicorn - ASGI server
- azure-ai-projects==1.0.0b10 - Azure AI SDK
- azure-identity==1.21.0 - Azure authentication
- python-dotenv==1.1.0 - Environment variable management

### Frontend (Node.js 18+)
- react@18.3.1 - UI framework
- react-dom@18.3.1 - React DOM rendering
- vite@6.0.0 - Build tool and dev server
- @vitejs/plugin-react@4.3.4 - Vite React plugin

## Code Style Notes

- Backend uses extensive inline comments (Spanish and English mix)
- Frontend uses functional React with hooks
- WebSocket communication uses JSON message protocol
- Error handling includes both console logging and user-facing messages
