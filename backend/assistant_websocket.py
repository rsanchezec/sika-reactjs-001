"""
assistant_websocket.py - API WebSocket para integrar el asistente de Azure AI con React

Este archivo crea un servidor FastAPI con WebSocket que permite al frontend
comunicarse con el asistente de Azure AI usando conversaciones persistentes.

Basado en la función demo_conversacion_persistente de call_agent.py
Las conversaciones mantienen el historial entre sesiones.
"""

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from typing import Dict, Optional
import json
import uvicorn
from call_agent import ProductionAssistant

app = FastAPI(title="SIKA AI Assistant API")

# Configurar CORS para permitir conexiones desde React
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],  # Puerto de Vite por defecto
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class PersistentChatManager:
    """
    Gestor de sesiones de chat persistentes con Azure AI Assistant

    Similar a demo_conversacion_persistente, mantiene el historial de conversación
    entre sesiones para cada usuario.
    """

    def __init__(self):
        # Instancia única del asistente de Azure AI
        self.assistant = ProductionAssistant()

        # Diccionario para rastrear conexiones WebSocket activas por usuario
        # Formato: {user_id: websocket}
        self.active_connections: Dict[str, WebSocket] = {}

        print("✅ Persistent Chat Manager inicializado")
        print(f"🤖 Agent ID: {self.assistant.agent_id}")

    async def connect(self, websocket: WebSocket, user_id: str):
        """
        Conecta un usuario y crea o recupera su sesión persistente

        Args:
            websocket: Conexión WebSocket del cliente
            user_id: Identificador del usuario

        Returns:
            thread_id si se creó/recuperó exitosamente, None en caso de error
        """
        try:
            # No llamar a accept() aquí - ya se hizo en el endpoint
            self.active_connections[user_id] = websocket

            # Crear sesión persistente (persistent=True)
            # Si el usuario ya tiene una sesión, la recupera automáticamente
            thread_id = self.assistant.create_session(user_id, persistent=True)

            if thread_id:
                print(f"✅ Usuario {user_id} conectado con thread: {thread_id}")
                return thread_id
            else:
                print(f"❌ Error conectando usuario {user_id}")
                return None

        except Exception as e:
            print(f"❌ Error en conexión: {e}")
            return None

    def disconnect(self, user_id: str):
        """
        Desconecta un usuario pero MANTIENE su sesión persistente

        Args:
            user_id: Identificador del usuario
        """
        if user_id in self.active_connections:
            del self.active_connections[user_id]
            print(f"🔌 Usuario {user_id} desconectado (sesión persistente mantenida)")

    async def send_to_assistant(self, user_id: str, message: str) -> Optional[str]:
        """
        Envía un mensaje al asistente y obtiene la respuesta

        Args:
            user_id: Identificador del usuario
            message: Mensaje del usuario

        Returns:
            Respuesta del asistente o None si hay error
        """
        try:
            # Obtener el thread_id del usuario desde el diccionario del asistente
            if user_id not in self.assistant.user_threads:
                print(f"⚠️ No hay sesión para el usuario {user_id}")
                return None

            thread_id = self.assistant.user_threads[user_id]

            # Enviar mensaje al asistente
            response = self.assistant.send_message(thread_id, message)

            return response

        except Exception as e:
            print(f"❌ Error enviando mensaje: {e}")
            return None

    def cleanup_user_session(self, user_id: str):
        """
        Elimina permanentemente la sesión de un usuario
        (solo si el usuario lo solicita explícitamente)

        Args:
            user_id: Identificador del usuario
        """
        try:
            if user_id in self.assistant.user_threads:
                thread_id = self.assistant.user_threads[user_id]
                self.assistant.cleanup_thread(thread_id, user_id)
                print(f"🗑️ Sesión del usuario {user_id} eliminada permanentemente")
                return True
            return False
        except Exception as e:
            print(f"⚠️ Error limpiando sesión: {e}")
            return False

    def get_stats(self) -> dict:
        """Obtiene estadísticas del sistema"""
        stats = self.assistant.get_stats()
        stats["active_websocket_connections"] = len(self.active_connections)
        return stats


# Crear instancia global del gestor de chat persistente
chat_manager = PersistentChatManager()


@app.get("/")
async def root():
    """Endpoint de prueba"""
    return {
        "message": "SIKA AI Assistant API - Persistent Sessions",
        "status": "online",
        "active_connections": len(chat_manager.active_connections),
        "persistent_sessions": len(chat_manager.assistant.user_threads)
    }


@app.get("/health")
async def health():
    """Health check endpoint con estadísticas"""
    stats = chat_manager.get_stats()
    return {
        "status": "healthy",
        "stats": stats
    }


@app.get("/api/stats")
async def get_stats():
    """Endpoint para obtener estadísticas detalladas"""
    return chat_manager.get_stats()


@app.websocket("/ws/chat")
async def websocket_chat_endpoint(websocket: WebSocket):
    """
    WebSocket endpoint para chat persistente con el asistente de Azure AI

    PROTOCOLO DE COMUNICACIÓN:

    1. Cliente se conecta e inicializa sesión:
    {
        "type": "init",
        "user_id": "usuario_123"
    }

    Respuesta:
    {
        "type": "session_ready",
        "message": "Sesión iniciada/recuperada",
        "thread_id": "thread_abc123",
        "is_new_session": true/false
    }

    2. Cliente envía mensaje:
    {
        "type": "message",
        "message": "¿Qué tipo de membrana es Sikalastic-560?"
    }

    Respuesta:
    {
        "type": "bot_message",
        "message": "Respuesta del asistente...",
        "status": "success"
    }

    3. Cliente solicita limpiar sesión (opcional):
    {
        "type": "clear_session"
    }

    Respuesta:
    {
        "type": "session_cleared",
        "message": "Tu historial ha sido eliminado"
    }
    """

    current_user_id = None

    try:
        # Aceptar la conexión WebSocket primero
        await websocket.accept()

        # Esperar mensaje de inicialización
        data = await websocket.receive_text()

        try:
            init_data = json.loads(data)

            if init_data.get("type") != "init":
                error_response = {
                    "type": "error",
                    "message": "Debes enviar un mensaje 'init' primero con tu user_id"
                }
                await websocket.send_text(json.dumps(error_response))
                await websocket.close()
                return

            user_id = init_data.get("user_id", "anonymous_user")
            current_user_id = user_id

            # Verificar si es una sesión existente
            is_new_session = user_id not in chat_manager.assistant.user_threads

            # Conectar y crear/recuperar sesión
            thread_id = await chat_manager.connect(websocket, user_id)

            if thread_id:
                response = {
                    "type": "session_ready",
                    "message": "Sesión recuperada. Tu historial está disponible." if not is_new_session else "Nueva sesión creada.",
                    "thread_id": thread_id,
                    "is_new_session": is_new_session,
                    "status": "success"
                }
            else:
                response = {
                    "type": "error",
                    "message": "No se pudo inicializar la sesión",
                    "status": "error"
                }
                await websocket.send_text(json.dumps(response))
                await websocket.close()
                return

            await websocket.send_text(json.dumps(response))

        except json.JSONDecodeError:
            error_response = {
                "type": "error",
                "message": "Formato JSON inválido"
            }
            await websocket.send_text(json.dumps(error_response))
            await websocket.close()
            return

        # Loop principal de mensajes
        while True:
            data = await websocket.receive_text()

            try:
                message_data = json.loads(data)
                message_type = message_data.get("type", "")

                # Procesar mensaje del usuario
                if message_type == "message":
                    user_message = message_data.get("message", "")

                    if not user_message:
                        response = {
                            "type": "error",
                            "message": "Mensaje vacío"
                        }
                        await websocket.send_text(json.dumps(response))
                        continue

                    # Enviar indicador de procesamiento
                    processing_response = {
                        "type": "processing",
                        "message": "Procesando tu mensaje..."
                    }
                    await websocket.send_text(json.dumps(processing_response))

                    # Obtener respuesta del asistente
                    bot_response = await chat_manager.send_to_assistant(current_user_id, user_message)

                    if bot_response:
                        response = {
                            "type": "bot_message",
                            "message": bot_response,
                            "status": "success"
                        }
                    else:
                        response = {
                            "type": "error",
                            "message": "No se pudo obtener respuesta del asistente",
                            "status": "error"
                        }

                    await websocket.send_text(json.dumps(response))

                # Limpiar sesión del usuario
                elif message_type == "clear_session":
                    success = chat_manager.cleanup_user_session(current_user_id)

                    if success:
                        response = {
                            "type": "session_cleared",
                            "message": "Tu historial de conversación ha sido eliminado permanentemente."
                        }
                    else:
                        response = {
                            "type": "error",
                            "message": "No se pudo limpiar la sesión"
                        }

                    await websocket.send_text(json.dumps(response))

                # Obtener estadísticas
                elif message_type == "get_stats":
                    stats = chat_manager.get_stats()
                    response = {
                        "type": "stats",
                        "data": stats
                    }
                    await websocket.send_text(json.dumps(response))

                # Tipo desconocido
                else:
                    response = {
                        "type": "error",
                        "message": f"Tipo de mensaje desconocido: {message_type}"
                    }
                    await websocket.send_text(json.dumps(response))

            except json.JSONDecodeError:
                error_response = {
                    "type": "error",
                    "message": "Formato JSON inválido"
                }
                await websocket.send_text(json.dumps(error_response))

            except Exception as e:
                error_response = {
                    "type": "error",
                    "message": f"Error procesando mensaje: {str(e)}"
                }
                await websocket.send_text(json.dumps(error_response))

    except WebSocketDisconnect:
        print(f"🔌 Cliente desconectado: {current_user_id}")
        if current_user_id:
            chat_manager.disconnect(current_user_id)

    except Exception as e:
        print(f"❌ Error en WebSocket: {e}")
        if current_user_id:
            chat_manager.disconnect(current_user_id)


if __name__ == "__main__":
    print("\n" + "="*60)
    print("🚀 SIKA AI Assistant - Persistent Sessions API")
    print("="*60)
    print("📍 URL: http://localhost:8000")
    print("🔌 WebSocket: ws://localhost:8000/ws/chat")
    print("📊 Health: http://localhost:8000/health")
    print("📈 Stats: http://localhost:8000/api/stats")
    print("="*60)
    print("💾 Las conversaciones se mantienen entre sesiones")
    print("🔄 Los usuarios pueden recuperar su historial")
    print("="*60 + "\n")

    uvicorn.run(
        "assistant_websocket:app",
        host="0.0.0.0",
        port=8000,
        reload=True  # Auto-reload en desarrollo
    )
