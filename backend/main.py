from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from typing import List
import json
import uvicorn

app = FastAPI(title="SIKA Chatbot API")

# Configurar CORS para permitir conexiones desde React
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],  # Puerto de Vite
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ConnectionManager:
    """Gestor de conexiones WebSocket"""

    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
        print(f"Cliente conectado. Total conexiones: {len(self.active_connections)}")

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)
        print(f"Cliente desconectado. Total conexiones: {len(self.active_connections)}")

    async def send_message(self, message: str, websocket: WebSocket):
        await websocket.send_text(message)


manager = ConnectionManager()


@app.get("/")
async def root():
    """Endpoint de prueba"""
    return {"message": "SIKA Chatbot API está funcionando"}


@app.get("/health")
async def health():
    """Health check endpoint"""
    return {"status": "healthy", "active_connections": len(manager.active_connections)}


@app.websocket("/ws/chat")
async def websocket_endpoint(websocket: WebSocket):
    """
    WebSocket endpoint para chat en tiempo real
    """
    await manager.connect(websocket)

    try:
        while True:
            # Recibir mensaje del cliente
            data = await websocket.receive_text()
            print(f"Mensaje recibido: {data}")

            # Parsear el mensaje
            try:
                message_data = json.loads(data)
                user_message = message_data.get("message", "")

                # Aquí procesarías el mensaje con tu modelo de IA
                # Por ahora, enviamos una respuesta de ejemplo
                bot_response = await process_message(user_message)

                # Enviar respuesta al cliente
                response = {
                    "type": "bot_message",
                    "message": bot_response,
                    "timestamp": None  # Puedes añadir timestamp si quieres
                }

                await manager.send_message(json.dumps(response), websocket)

            except json.JSONDecodeError:
                error_response = {
                    "type": "error",
                    "message": "Formato de mensaje inválido"
                }
                await manager.send_message(json.dumps(error_response), websocket)

    except WebSocketDisconnect:
        manager.disconnect(websocket)
        print("Cliente desconectado")


async def process_message(message: str) -> str:
    """
    Procesa el mensaje del usuario y genera una respuesta.

    Aquí deberías integrar tu modelo de IA, GPT, o cualquier
    lógica de procesamiento de lenguaje natural.

    Args:
        message: Mensaje del usuario

    Returns:
        Respuesta del bot
    """

    # EJEMPLO: Respuestas simples
    # Reemplaza esto con tu lógica real del chatbot

    message_lower = message.lower()

    if "hola" in message_lower or "hey" in message_lower:
        return "¡Hola! Soy SIKA, tu asistente virtual. ¿En qué puedo ayudarte hoy?"

    elif "cómo estás" in message_lower:
        return "¡Estoy funcionando perfectamente! Gracias por preguntar. ¿Cómo puedo asistirte?"

    elif "ayuda" in message_lower:
        return "Puedo ayudarte con diversas tareas. Cuéntame, ¿qué necesitas?"

    elif "adiós" in message_lower or "chao" in message_lower:
        return "¡Hasta luego! Fue un placer ayudarte. Vuelve pronto."

    else:
        # Respuesta genérica
        return f'Recibí tu mensaje: "{message}". Estoy procesando tu solicitud. (Aquí integrarías tu modelo de IA)'


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True  # Auto-reload en desarrollo
    )
