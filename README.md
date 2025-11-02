# SIKA AI Assistant - Bot Conversacional con Azure AI 🤖

Bot conversacional inteligente con interfaz estilo ChatGPT, construido con React + FastAPI + WebSockets + Azure AI.

**✨ Ahora con modo de VOZ y sesiones persistentes integradas!**

## 🏗️ Estructura del Proyecto

```
sika/
├── frontend/                       # Aplicación React
│   ├── src/
│   │   ├── components/
│   │   │   ├── ChatInterface.jsx   # Chat con Azure AI (ACTUALIZADO)
│   │   │   └── ChatInterface.css   # Estilos del chat (ACTUALIZADO)
│   │   ├── App.jsx
│   │   ├── App.css
│   │   └── main.jsx
│   ├── index.html
│   ├── package.json
│   └── vite.config.js
│
├── backend/                        # API FastAPI
│   ├── assistant_websocket.py     # WebSocket para modo TEXTO (Puerto 8000) ⭐
│   ├── voice_websocket.py         # WebSocket para modo VOZ (Puerto 8001) 🎤
│   ├── call_agent.py              # ProductionAssistant de Azure AI
│   ├── voice_manager.py           # VoiceManager para Azure Voice Live 🎙️
│   ├── main.py                    # API REST principal (básico)
│   ├── requirements.txt
│   ├── .env                       # Configuración (REQUERIDO)
│   ├── .env.example
│   └── EJEMPLO_FRONTEND_REACT.md  # Ejemplos de código
│
└── README.md
```

## ✨ Características

### 🆕 Nuevas Funcionalidades (Azure AI + Voz)
- 🧠 **Integración con Azure AI** - Asistente inteligente con GPT-4
- 🎤 **Modo VOZ en tiempo real** - Conversación hablada con Azure Voice Live ⭐ NUEVO
- 🎙️ **Transcripción automática** - Convierte voz a texto en ambas direcciones
- 🔊 **Respuestas por voz** - El asistente habla contigo naturalmente
- 💾 **Sesiones persistentes** - Tu historial se guarda automáticamente
- 🔄 **Recuperación de historial** - Al reconectarte, recuperas tus conversaciones
- ⏳ **Indicador de procesamiento** - Muestra cuando el asistente está pensando
- 🗑️ **Limpiar historial** - Botón para eliminar conversaciones
- 🔢 **Session ID** - Identificador único de tu sesión en el header

### ⚡ Funcionalidades Base
- 💬 **Dual mode**: Alterna entre texto y voz con un click
- 🎨 **Interfaz moderna** estilo ChatGPT con tema oscuro
- 🔄 **Reconexión automática** si se pierde la conexión
- 📱 **Diseño responsive** para móviles y desktop
- 🔌 **Indicador de conexión** en tiempo real (texto y voz)
- 🚀 **Auto-scroll** a nuevos mensajes

## 🚀 Instalación y Configuración

### Requisitos Previos

- **Node.js** (v18 o superior)
- **Python 3.11** (recomendado - el proyecto usa `uv` para gestión)
- **uv** (gestor de paquetes y entornos Python) - Se instala automáticamente si usas los comandos indicados
- **Micrófono** (opcional - solo para modo voz)

### 1. Configurar el Backend (FastAPI + Azure AI + Voice)

```bash
# Navegar a la carpeta backend
cd backend

# Crear entorno virtual con Python 3.11 usando uv
uv venv --python 3.11

# Activar entorno virtual (opcional con uv, pero recomendado)
# En Windows:
.venv\Scripts\activate
# En macOS/Linux:
source .venv/bin/activate

# Instalar dependencias
uv pip install -r requirements.txt
```

**Nota:** `uv` automáticamente descargará Python 3.11 si no lo tienes instalado.

#### Configurar Azure AI y Voice Live

Edita el archivo `backend/.env` con tus credenciales de Azure:

```env
# ===== AZURE AI AGENT (REQUERIDO para modo texto) =====
PROJECT_CONNECTION_STRING=your_project_connection_string_here
AZURE_AGENT_ID=your_agent_id_here  # MISMO ID para texto y voz
MODEL_DEPLOYMENT_NAME=gpt-4

# ===== SESIONES PERSISTENTES (OPCIONAL) =====
THREAD_RETENTION_DAYS=30
MAX_THREADS_PER_USER=5
AUTO_CLEANUP_ENABLED=true

# ===== AZURE VOICE LIVE API (REQUERIDO para modo voz) =====
AZURE_VOICELIVE_ENDPOINT=https://your-endpoint.azure.com
AI_FOUNDRY_AGENT_CONNECTION_STRING=your_agent_connection_string_here
AZURE_VOICELIVE_API_VERSION=2025-10-01
```

> 💡 **¿Cómo obtener las credenciales?**
>
> **Para Modo Texto:**
> 1. Ve a [Azure AI Studio](https://ai.azure.com/)
> 2. Crea un proyecto de Azure AI
> 3. Copia la cadena de conexión del proyecto (`PROJECT_CONNECTION_STRING`)
> 4. Crea un agente y copia su ID (`AZURE_AGENT_ID`)
>
> **Para Modo Voz (adicional):**
> 1. En Azure AI Studio, habilita Azure Voice Live
> 2. Copia el endpoint de Voice Live (`AZURE_VOICELIVE_ENDPOINT`)
> 3. Obtén el Agent Connection String (`AI_FOUNDRY_AGENT_CONNECTION_STRING`)
>
> **⚠️ IMPORTANTE:** Usa el **mismo** `AZURE_AGENT_ID` para ambos modos

#### Iniciar los servidores backend

**El proyecto ahora tiene DOS servidores para funcionalidad completa:**

**Terminal 1 - Servidor de Modo Texto (Puerto 8000):**
```bash
# Iniciar servidor con Azure AI para chat de texto
uv run python assistant_websocket.py
```

**Terminal 2 - Servidor de Modo Voz (Puerto 8001):**
```bash
# Iniciar servidor con Azure Voice Live para chat de voz
uv run python voice_websocket.py
```

**NOTA:** Para funcionalidad completa (texto + voz), debes ejecutar **AMBOS servidores** simultáneamente.

Si solo quieres modo texto, ejecuta únicamente `assistant_websocket.py`.

Los servidores estarán corriendo en:
- **Modo Texto WebSocket**: `ws://localhost:8000/ws/chat`
- **Modo Voz WebSocket**: `ws://localhost:8001/ws/voice`
- **Health (texto)**: `http://localhost:8000/health`
- **Health (voz)**: `http://localhost:8001/health`
- **Stats**: `http://localhost:8000/api/stats`

### 2. Configurar el Frontend (React)

```bash
# En otra terminal, navegar a la carpeta frontend
cd frontend

# Instalar dependencias
npm install

# Iniciar el servidor de desarrollo
npm run dev
```

La aplicación estará disponible en: `http://localhost:5173`

## 🎯 Uso

### Inicio Rápido (Modo Texto + Voz)

1. **Inicia el servidor de texto** (Terminal 1 - puerto 8000)
   ```bash
   cd backend
   uv run python assistant_websocket.py
   ```

2. **Inicia el servidor de voz** (Terminal 2 - puerto 8001)
   ```bash
   cd backend
   uv run python voice_websocket.py
   ```

3. **Inicia el frontend** (Terminal 3 - puerto 5173)
   ```bash
   cd frontend
   npm run dev
   ```

4. **Abre tu navegador** en `http://localhost:5173`

### 💬 Modo Texto (Chat Tradicional)

   - ✍️ **Escribe un mensaje** y presiona Enter o haz clic en enviar
   - 🤖 **El asistente de Azure AI responderá** en tiempo real
   - 💾 **Tu historial se guarda automáticamente**
   - 🔄 **Si cierras y vuelves a abrir**, recuperarás tu historial
   - 🗑️ **Haz clic en el icono de basura** en el header para limpiar tu historial
   - 🔢 **Verás tu Session ID** en el header (ej: #abc12345)

### 🎤 Modo Voz (Conversación Hablada)

   - 🎙️ **Haz clic en el botón del micrófono** para activar modo voz
   - 🗣️ **Habla directamente** al micrófono (el navegador pedirá permisos)
   - 📝 **Verás tu transcripción** aparecer en el chat automáticamente
   - 🔊 **Escucharás la respuesta** del asistente por voz
   - 📄 **La transcripción del asistente** también se muestra en el chat
   - 🛑 **Haz clic de nuevo en el micrófono** para desactivar modo voz

**NOTA:** Solo un modo está activo a la vez. Cuando activas modo voz, el modo texto se desactiva automáticamente y viceversa.

## 🔧 Configuración Avanzada

### Backend

El archivo `.env` controla el comportamiento del asistente:

```env
# ===== AZURE AI AGENT (REQUERIDO para modo texto) =====
PROJECT_CONNECTION_STRING=your_connection_string
AZURE_AGENT_ID=your_agent_id  # MISMO ID usado por texto y voz
MODEL_DEPLOYMENT_NAME=gpt-4

# ===== SESIONES PERSISTENTES (OPCIONAL) =====
# Días que se mantienen las conversaciones en memoria
THREAD_RETENTION_DAYS=30

# Máximo de conversaciones por usuario
MAX_THREADS_PER_USER=5

# Limpiar conversaciones automáticamente al desconectar
AUTO_CLEANUP_ENABLED=true

# ===== AZURE VOICE LIVE API (REQUERIDO para modo voz) =====
# Endpoint de Azure Voice Live
AZURE_VOICELIVE_ENDPOINT=https://your-endpoint.azure.com

# Agent Connection String para AI Hub
AI_FOUNDRY_AGENT_CONNECTION_STRING=your_agent_connection_string

# Versión de la API de Voice Live
AZURE_VOICELIVE_API_VERSION=2025-10-01
```

**⚠️ IMPORTANTE:**
- El `AZURE_AGENT_ID` debe ser el **MISMO** para ambos modos (texto y voz) para mantener coherencia conversacional
- Si solo usas modo texto, las variables de Voice Live son opcionales

### Frontend

Las URLs de los backends se configuran mediante variables de entorno:

**Desarrollo Local** (`.env.development`):
```bash
VITE_WS_TEXT_URL=ws://localhost:8000/ws/chat
VITE_WS_VOICE_URL=ws://localhost:8001/ws/voice
```

**Producción** (`.env.production`):
```bash
# Reemplazar con las URLs reales de Azure Container Apps
VITE_WS_TEXT_URL=wss://backend-text.eastus.azurecontainerapps.io/ws/chat
VITE_WS_VOICE_URL=wss://backend-voice.eastus.azurecontainerapps.io/ws/voice
```

**Nota:** En desarrollo usa `ws://` (sin SSL), en producción usa `wss://` (con SSL)

## 📡 Protocolo WebSocket

### 💬 Modo Texto (`ws://localhost:8000/ws/chat`)

#### Cliente → Servidor

**1. Inicializar sesión**
```json
{
  "type": "init",
  "user_id": "usuario_123"
}
```

**2. Enviar mensaje**
```json
{
  "type": "message",
  "message": "¿Qué tipo de membrana es Sikalastic-560?"
}
```

**3. Limpiar historial**
```json
{
  "type": "clear_session"
}
```

#### Servidor → Cliente

**Sesión lista**
```json
{
  "type": "session_ready",
  "message": "Sesión recuperada. Tu historial está disponible.",
  "thread_id": "thread_abc123",
  "is_new_session": false,
  "status": "success"
}
```

**Procesando**
```json
{
  "type": "processing",
  "message": "Procesando tu mensaje..."
}
```

**Respuesta del bot**
```json
{
  "type": "bot_message",
  "message": "Respuesta del asistente...",
  "status": "success"
}
```

**Error**
```json
{
  "type": "error",
  "message": "Descripción del error"
}
```

### 🎤 Modo Voz (`ws://localhost:8001/ws/voice`)

#### Cliente → Servidor

**1. Inicializar sesión de voz**
```json
{
  "type": "init_voice",
  "user_id": "usuario_123"
}
```

**2. Stream de audio**
- Envía datos binarios de audio (PCM 16-bit, mono, 24kHz)

**3. Detener sesión de voz**
```json
{
  "type": "stop_voice"
}
```

#### Servidor → Cliente

**Sesión de voz lista**
```json
{
  "type": "voice_session_ready",
  "session_id": "voice_session_xyz"
}
```

**Transcripción del usuario**
```json
{
  "type": "user_transcript",
  "text": "Lo que dijo el usuario"
}
```

**Respuesta del agente (texto)**
```json
{
  "type": "agent_text",
  "text": "Respuesta del asistente"
}
```

**Transcripción del agente (audio)**
```json
{
  "type": "agent_transcript",
  "text": "Transcripción de lo que dijo el asistente"
}
```

**Error**
```json
{
  "type": "error",
  "message": "Descripción del error"
}
```

## 📡 API Endpoints

### REST Endpoints

- `GET /` - Información del servidor y sesiones activas
  ```json
  {
    "message": "SIKA AI Assistant API - Persistent Sessions",
    "status": "online",
    "active_connections": 2,
    "persistent_sessions": 5
  }
  ```

- `GET /health` - Estado del servidor y estadísticas
  ```json
  {
    "status": "healthy",
    "stats": {
      "agent_id": "asst_abc123",
      "active_threads": 5,
      "users": ["user_1", "user_2", "user_3"],
      "auto_cleanup": true,
      "retention_days": 30,
      "active_websocket_connections": 2
    }
  }
  ```

- `GET /api/stats` - Estadísticas detalladas del sistema

### WebSocket Endpoint

- `WS /ws/chat` - Conexión WebSocket para chat en tiempo real con Azure AI

#### Flujo de comunicación

1. Cliente se conecta al WebSocket
2. Cliente envía mensaje `init` con su `user_id`
3. Servidor crea/recupera sesión persistente de Azure AI
4. Cliente puede enviar mensajes con `type: "message"`
5. Servidor procesa con Azure AI y responde
6. Cliente puede limpiar historial con `type: "clear_session"`

## 🛠️ Tecnologías Utilizadas

### Frontend
- **React** 18.3 - Framework UI
- **Vite** 6.0 - Build tool y dev server
- **WebSocket API** - Comunicación en tiempo real
- **CSS3** - Estilos con tema oscuro personalizado

### Backend
- **FastAPI** - Framework web moderno y asíncrono
- **Azure AI Projects SDK** - Integración con Azure AI
- **Azure Identity** - Autenticación con Azure
- **Uvicorn** - Servidor ASGI de alto rendimiento
- **WebSockets** - Protocolo de comunicación bidireccional
- **Python-dotenv** - Gestión de variables de entorno
- **Pydantic** - Validación de datos

## 🏛️ Arquitectura Interna

### 📋 Clases Principales

#### **Frontend**

**`ChatInterface`** (`frontend/src/components/ChatInterface.jsx`)
- Componente principal de React
- Gestiona **dos conexiones WebSocket** simultáneas (texto y voz)
- Genera `user_id` único en cada carga: `user_${timestamp}_${random}`
- Coordina el estado de ambos modos (solo uno activo a la vez)

#### **Backend - Modo Texto (Puerto 8000)**

**1. `PersistentChatManager`** (`backend/assistant_websocket.py:30-142`)
```python
class PersistentChatManager:
    def __init__(self):
        self.assistant = ProductionAssistant()  # Crea el asistente
        self.active_connections = {}  # WebSocket connections

    async def connect(self, websocket, user_id)
    async def send_to_assistant(self, user_id, message)
    def cleanup_user_session(self, user_id)
```
**Responsabilidad:** Gestiona conexiones WebSocket y coordina operaciones de chat

**2. `ProductionAssistant`** (`backend/call_agent.py:25-341`)
```python
class ProductionAssistant:
    def __init__(self):
        self.agent_id = os.getenv("AZURE_AGENT_ID")
        self.user_threads = {}  # user_id → thread_id

    def create_session(self, user_id, persistent=False)
    def send_message(self, thread_id, message)
    def cleanup_thread(self, thread_id, user_id)
```
**Responsabilidad:** Interactúa directamente con Azure AI Agent

#### **Backend - Modo Voz (Puerto 8001)**

**3. `VoiceConnectionManager`** (`backend/voice_websocket.py:38-163`)
```python
class VoiceConnectionManager:
    def __init__(self, agent_id):
        self.agent_id = agent_id  # Mismo ID que modo texto
        self.active_sessions = {}  # user_id → (websocket, voice_manager)

    async def start_session(self, websocket, user_id)
    def send_audio(self, user_id, audio_data)
    def stop_session(self, user_id)
```
**Responsabilidad:** Gestiona sesiones de voz WebSocket

**4. `VoiceManager`** (`backend/voice_manager.py`)
- Se crea una instancia **por cada usuario** en modo voz
- Responsabilidad: Conecta con Azure Voice Live API y procesa audio

### 🔄 Flujo de Conexión y Comunicación

#### **Modo Texto - Inicialización**

```
1. ChatInterface (React)
   └─ connectWebSocket() (línea 43)
      └─ new WebSocket('ws://localhost:8000/ws/chat')
          ↓
2. Backend FastAPI
   └─ @app.websocket("/ws/chat") (assistant_websocket.py:175)
      └─ await websocket.accept()
      └─ Recibe {"type": "init", "user_id": "user_xxx"}
          ↓
3. PersistentChatManager
   └─ connect(websocket, user_id) (línea 49)
      └─ self.assistant.create_session(user_id, persistent=True)
          ↓
4. ProductionAssistant
   └─ create_session() (call_agent.py:145)
      └─ client = self._get_client()
      └─ thread = client.agents.create_thread()
      └─ self.user_threads[user_id] = thread_id
          ↓
5. Frontend recibe
   └─ {"type": "session_ready", "thread_id": "..."}
```

#### **Modo Texto - Envío de Mensaje**

```
1. Frontend
   └─ handleSendMessage() (ChatInterface.jsx:160)
      └─ ws.send({"type": "message", "message": "..."})
          ↓
2. Backend WebSocket
   └─ if message_type == "message" (assistant_websocket.py:289)
      └─ chat_manager.send_to_assistant(user_id, message)
          ↓
3. PersistentChatManager
   └─ send_to_assistant() (línea 90)
      └─ thread_id = self.assistant.user_threads[user_id]
      └─ response = self.assistant.send_message(thread_id, message)
          ↓
4. ProductionAssistant
   └─ send_message() (call_agent.py:195)
      └─ client.agents.create_message(thread_id, "user", message)
      └─ run = client.agents.create_run(thread_id, agent_id)
      └─ [Espera respuesta de Azure AI]
      └─ return assistant_response
          ↓
5. Frontend recibe
   └─ {"type": "bot_message", "message": "..."}
```

#### **Modo Voz - Inicialización**

```
1. Frontend
   └─ handleMicrophoneClick() (ChatInterface.jsx:380)
      └─ connectVoiceWebSocket()
      └─ new WebSocket('ws://localhost:8001/ws/voice')
          ↓
2. Backend Voice
   └─ @app.websocket("/ws/voice") (voice_websocket.py:197)
      └─ await websocket.accept()
      └─ Recibe {"type": "init_voice", "user_id": "..."}
          ↓
3. VoiceConnectionManager
   └─ start_session(websocket, user_id) (línea 58)
      └─ voice_manager = VoiceManager(agent_id=self.agent_id)
      └─ voice_manager.on_user_transcript = callback
      └─ session_id = voice_manager.start()
      └─ self.active_sessions[user_id] = (websocket, voice_manager)
          ↓
4. Frontend recibe
   └─ {"type": "voice_session_ready", "session_id": "..."}
```

#### **Modo Voz - Streaming de Audio**

```
1. Frontend
   └─ processor.onaudioprocess (ChatInterface.jsx:315)
      └─ Convierte Float32 → Int16 (PCM 16-bit)
      └─ voiceWs.send(int16Data.buffer)  ← Datos binarios
          ↓
2. Backend Voice WebSocket
   └─ elif "bytes" in message (voice_websocket.py:294)
      └─ voice_manager.send_audio(user_id, audio_data)
          ↓
3. VoiceConnectionManager
   └─ send_audio() (línea 126)
      └─ voice_manager.send_audio(audio_data)
          ↓
4. VoiceManager
   └─ Envía a Azure Voice Live API
   └─ Azure procesa y retorna callbacks:
      ├─ Transcripción del usuario
      ├─ Respuesta de texto del agente
      └─ Audio TTS del agente
          ↓
5. Frontend recibe eventos
   ├─ {"type": "user_transcript", "text": "..."}
   ├─ {"type": "agent_text", "text": "..."}
   └─ {"type": "agent_transcript", "text": "..."}
```

### 🔗 Diagrama de Relaciones

```
┌─────────────────────────────────────────┐
│        ChatInterface (React)             │
│  frontend/src/components/ChatInterface.jsx│
└───────────────┬─────────────────────────┘
                │
        ┌───────┴───────┐
        │               │
        ▼               ▼
┌───────────────┐   ┌───────────────┐
│ ws.current    │   │ voiceWs.current│
│ (Modo Texto)  │   │ (Modo Voz)    │
└───────┬───────┘   └───────┬───────┘
        │                   │
        ▼                   ▼
┌────────────────────┐  ┌─────────────────────┐
│ PersistentChat     │  │ VoiceConnection     │
│ Manager            │  │ Manager             │
│ (Puerto 8000)      │  │ (Puerto 8001)       │
└────────┬───────────┘  └────────┬────────────┘
         │                       │
         ▼                       ▼
┌────────────────────┐  ┌─────────────────────┐
│ Production         │  │ VoiceManager        │
│ Assistant          │  │ (por usuario)       │
└────────┬───────────┘  └────────┬────────────┘
         │                       │
         ▼                       ▼
┌────────────────────┐  ┌─────────────────────┐
│ Azure AI Agent     │  │ Azure Voice Live    │
│ (AZURE_AGENT_ID)   │  │ API                 │
└────────────────────┘  └─────────────────────┘
         │                       │
         └───────────┬───────────┘
                     │
                     ▼
          ⚠️ MISMO AZURE_AGENT_ID
          (Mantiene coherencia conversacional)
```

### 📦 Instanciación de Clases

#### **Backend Texto**
```python
# assistant_websocket.py:145
chat_manager = PersistentChatManager()  # ← INSTANCIA GLOBAL
    ↓
# Internamente (línea 40):
self.assistant = ProductionAssistant()  # ← CREA ProductionAssistant
```

#### **Backend Voz**
```python
# voice_websocket.py:173
AGENT_ID = os.getenv("AZURE_AGENT_ID")  # ← Mismo ID que texto
voice_manager = VoiceConnectionManager(agent_id=AGENT_ID)  # ← INSTANCIA GLOBAL
    ↓
# Para cada sesión (línea 74):
voice_manager = VoiceManager(agent_id=self.agent_id)  # ← Por usuario
```

### 🔑 Puntos Clave de Diseño

1. **Dos servidores independientes** pero coordinados:
   - Puerto 8000: Modo texto (WebSocket + Azure AI Agent)
   - Puerto 8001: Modo voz (WebSocket + Azure Voice Live)

2. **Mismo `AZURE_AGENT_ID`** para ambos modos:
   - Garantiza coherencia conversacional
   - El agente mantiene contexto entre modos

3. **Sesiones persistentes** en memoria:
   - `ProductionAssistant.user_threads` mapea `user_id` → `thread_id`
   - ⚠️ Producción requiere base de datos (se pierde al reiniciar)

4. **Un solo modo activo** a la vez:
   - Frontend desactiva texto cuando voz está activo
   - Los mensajes se muestran en la misma interfaz de chat

5. **Callbacks asíncronos** en modo voz:
   - `VoiceManager` usa callbacks para eventos en tiempo real
   - Transcripciones y respuestas se envían al frontend vía WebSocket

## 📝 Scripts Disponibles

### Frontend

```bash
npm run dev      # Inicia servidor de desarrollo (puerto 5173)
npm run build    # Construye para producción
npm run preview  # Vista previa de la build de producción
```

### Backend

```bash
# Con Azure AI (recomendado)
python assistant_websocket.py

# Sin Azure AI (básico)
python main.py
```

## ☁️ Despliegue a Azure Cloud

Para desplegar SIKA AI Assistant a Azure en producción, consulta la guía completa:

📘 **[AZURE_DEPLOYMENT.md](./AZURE_DEPLOYMENT.md)** - Guía completa de despliegue a Azure

La guía incluye:
- ✅ Arquitectura con Azure Container Apps (recomendado)
- ✅ Dockerfiles listos para usar
- ✅ Scripts de despliegue con Azure CLI
- ✅ Estimación de costos (~$50-85/mes)
- ✅ CI/CD con GitHub Actions
- ✅ Monitoreo y troubleshooting

## 🔜 Próximas Funcionalidades

### Ya Implementadas ✅
- [x] ✅ **Historial de conversación persistente** - Implementado con Azure AI
- [x] ✅ **Recuperación de sesiones** - Al reconectarse recupera el historial
- [x] ✅ **Indicador de procesamiento** - Muestra cuando está pensando
- [x] ✅ **Limpiar historial** - Botón para eliminar conversaciones

### En Desarrollo / Planeadas 🚧
- [ ] Implementar reconocimiento de voz con Web Speech API
- [ ] Base de datos para persistir sesiones (actualmente en memoria)
- [ ] Autenticación de usuarios con OAuth
- [ ] Soporte para subir archivos e imágenes
- [ ] Respuestas con streaming (palabra por palabra)
- [ ] Modo de voz continuo
- [ ] Temas claro/oscuro (toggle)
- [ ] Export de conversaciones (PDF, TXT, JSON)
- [ ] Múltiples conversaciones/hilos por usuario
- [ ] Búsqueda en historial

## 🤝 Contribuir

Las contribuciones son bienvenidas. Por favor:

1. Haz un fork del proyecto
2. Crea una rama para tu feature (`git checkout -b feature/AmazingFeature`)
3. Commit tus cambios (`git commit -m 'Add some AmazingFeature'`)
4. Push a la rama (`git push origin feature/AmazingFeature`)
5. Abre un Pull Request

## 📄 Licencia

Este proyecto está bajo la Licencia MIT.

## 🆘 Solución de Problemas

### ❌ Backend no inicia

**Problema**: Error al iniciar `assistant_websocket.py`

**Soluciones**:
1. ✅ Verifica que el archivo `.env` exista y tenga las credenciales correctas
2. ✅ Verifica que las credenciales de Azure AI sean válidas
3. ✅ Asegúrate de haber activado el entorno virtual: `.venv\Scripts\activate`
4. ✅ Instala las dependencias: `pip install -r requirements.txt`
5. ✅ Revisa los logs del terminal para ver el error específico

### ❌ Frontend no se conecta

**Problema**: "Desconectado" en el status del chat

**Soluciones**:
1. ✅ Verifica que el backend esté corriendo en puerto 8000
2. ✅ Abre la consola del navegador (F12) y busca errores de WebSocket
3. ✅ Verifica que la URL en `ChatInterface.jsx` sea correcta: `ws://localhost:8000/ws/chat`
4. ✅ Intenta acceder a `http://localhost:8000/health` en tu navegador

### ❌ El asistente no responde

**Problema**: Los mensajes no reciben respuesta

**Soluciones**:
1. ✅ Verifica que el `AZURE_AGENT_ID` en `.env` sea válido
2. ✅ Verifica que tengas créditos/saldo en tu cuenta de Azure
3. ✅ Revisa los logs del backend para ver errores de Azure AI
4. ✅ Verifica que el `MODEL_DEPLOYMENT_NAME` coincida con tu despliegue en Azure
5. ✅ Prueba el endpoint de health: `curl http://localhost:8000/health`

### ❌ Historial no se recupera

**Problema**: Al reconectarse no aparece el historial previo

**Soluciones**:
1. ✅ El `user_id` se genera automáticamente en el navegador
2. ✅ Si limpias el caché o usas navegación privada, se genera un nuevo `user_id`
3. ✅ Para mantener el historial, usa siempre el mismo navegador sin limpiar caché
4. ✅ Las sesiones se guardan en memoria - si reinicias el backend se pierden

### ❌ Error "Session not initialized"

**Problema**: Al enviar mensaje aparece "Esperando inicialización de sesión..."

**Soluciones**:
1. ✅ Espera unos segundos después de conectarte
2. ✅ Verifica que el backend haya respondido con `session_ready`
3. ✅ Revisa la consola del navegador para ver el flujo de mensajes
4. ✅ Recarga la página (F5)

### 🔧 Verificar estado del sistema

```bash
# Health check
curl http://localhost:8000/health

# Ver estadísticas
curl http://localhost:8000/api/stats

# Ver información general
curl http://localhost:8000
```

### 📊 Logs útiles

**Backend (Terminal)**:
```
✅ Conectado al servidor WebSocket
📤 Inicializando sesión para usuario: user_xyz
✅ Sesión lista. Thread ID: thread_abc123
💬 Mensaje enviado
⏳ Procesando...
```

**Frontend (Consola del navegador - F12)**:
```
✅ Conectado al servidor WebSocket
📤 Inicializando sesión para usuario: user_xyz
📥 Mensaje recibido: {"type":"session_ready",...}
📤 Enviando mensaje: ¿Qué tipo de membrana...?
```

## 📧 Contacto

Para preguntas o sugerencias, abre un issue en el repositorio.

---

Hecho con ❤️ para la comunidad
