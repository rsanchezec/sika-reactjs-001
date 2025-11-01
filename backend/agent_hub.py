# Ejemplo de aplicación de voz para probar la API de Azure Voice Live con AI Hub
# Este script implementa un cliente de chat de voz en tiempo real usando Azure Voice Live API
# con conexión a través de AI Hub (diferencia principal con agent.py)
#Speech example to test the Azure Voice Live API

# ===== IMPORTACIONES DE LIBRERÍAS ESTÁNDAR =====
import os  # Módulo para interactuar con el sistema operativo (rutas, variables de entorno)
import uuid  # Módulo para generar identificadores únicos universales (UUID)
import json  # Módulo para serializar y deserializar datos en formato JSON
import time  # Módulo para operaciones de tiempo, esperas y mediciones de performance
import base64  # Módulo para codificación/decodificación de datos binarios en base64
import logging  # Sistema de logging para registrar eventos, errores y debugging
import threading  # Módulo para programación con múltiples hilos de ejecución
import numpy as np  # Librería NumPy para operaciones numéricas y procesamiento de arrays de audio
import sounddevice as sd  # Librería para captura y reproducción de audio desde/hacia dispositivos
import queue  # Módulo para implementar colas thread-safe (seguras entre hilos)
import signal  # Módulo para manejo de señales del sistema operativo (SIGINT, SIGTERM)
import sys  # Módulo con funciones y variables específicas del intérprete de Python

# ===== IMPORTACIONES ESPECÍFICAS DE MÓDULOS =====
from collections import deque  # Importa deque (cola de doble extremo) para buffer eficiente de audio
from dotenv import load_dotenv  # Función para cargar variables de entorno desde archivo .env
from azure.core.credentials import TokenCredential  # Clase base para credenciales de Azure
from azure.identity import DefaultAzureCredential  # Autenticación automática con Azure (usa múltiples métodos)
from typing import Dict, Union, Literal, Set  # Tipos para anotaciones de tipo estáticas
from typing_extensions import Iterator, TypedDict, Required  # Tipos extendidos para anotaciones avanzadas
import websocket  # Librería para implementar conexiones WebSocket
from websocket import WebSocketApp  # Clase específica para crear aplicaciones WebSocket
from datetime import datetime  # Clase para trabajar con fechas y horas

# ===== VARIABLES GLOBALES PARA COORDINACIÓN ENTRE HILOS =====
# Global variables for thread coordination
stop_event = threading.Event()  # Evento para señalizar a todos los hilos cuándo deben detenerse
connection_queue = queue.Queue()  # Cola thread-safe para compartir conexiones (no usada actualmente)

# ===== FUNCIÓN PRINCIPAL =====
# This is the main function to run the Voice Live API client.
def main() -> None:  # Función principal que ejecuta el cliente de Voice Live API
    # ----- Configuración de variables de entorno y credenciales -----
    # Set environment variables or edit the corresponding values here.
    # Obtiene el endpoint de Azure desde variable de entorno o usa valor por defecto
    endpoint = os.environ.get("AZURE_VOICELIVE_ENDPOINT") or "<https://your-endpoint.azure.com/>"
    # Obtiene el ID del agente de IA desde variable de entorno o usa valor por defecto
    agent_id = os.environ.get("AI_FOUNDRY_AGENT_ID") or "<your-agent-id>"
    # Obtiene el connection string del agente para AI Hub (diferente a project_name en agent.py)
    agent_connection_string = os.environ.get("AI_FOUNDRY_AGENT_CONNECTION_STRING") or "<your-agent-connection-string>"
    # Obtiene la versión de la API desde variable de entorno o usa la versión por defecto
    api_version = os.environ.get("AZURE_VOICELIVE_API_VERSION") or "2025-10-01"
    # Clave API comentada porque se usa autenticación con token
    #api_key = os.environ.get("AZURE_VOICELIVE_API_KEY") or "<your-api-key>"

    # ----- Autenticación sin clave (keyless) con Microsoft Entra -----
    # For the recommended keyless authentication, get and
    # use the Microsoft Entra token instead of api_key:
    # Crea un objeto de credenciales que intentará múltiples métodos de autenticación automáticamente
    credential = DefaultAzureCredential()

    # ----- Token para la API de Voice Live -----
    # Token para la API de Voice Live
    # Define el scope para el servicio de Azure AI
    scopes = "https://ai.azure.com/.default"
    # Solicita y obtiene el token de acceso para Voice Live API
    token = credential.get_token(scopes)

    # ----- Token separado para el agente con scope diferente para AI Hub -----
    # Token separado para el agente con scope diferente para hub
    # Define el scope específico para Azure ML (usado por AI Hub)
    agent_scopes = "https://ml.azure.com/.default"
    # Obtiene el token para el agente con el scope de ML
    agent_token = credential.get_token(agent_scopes)
    # Extrae el token como string para pasarlo a la conexión
    agent_access_token = agent_token.token

    # ----- Creación del cliente de Azure Voice Live -----
    # Instancia el cliente de Voice Live con los parámetros de configuración
    client = AzureVoiceLive(
        azure_endpoint = endpoint,  # Endpoint del servicio Azure Voice Live
        api_version = api_version,  # Versión de la API a utilizar
        token = token.token,  # Token de autenticación obtenido previamente
        # api_key = api_key,  # Clave API (comentada porque se usa token en su lugar)
    )

    # ----- Establecimiento de conexión WebSocket -----
    # Conecta al servicio usando connection string del agente (para AI Hub)
    connection = client.connect(
        agent_connection_string=agent_connection_string,  # Connection string específico del agente para Hub
        agent_id=agent_id,  # Identificador único del agente
        agent_access_token=agent_access_token  # Token de acceso con scope de ML para el agente
    )

    # ----- Configuración de la sesión de Voice Live -----
    # Objeto JSON con la configuración completa de la sesión
    session_update = {
        "type": "session.update",  # Tipo de mensaje: actualización de sesión
        "session": {  # Objeto que contiene toda la configuración de la sesión
            # Configuración de detección de turnos de conversación (cuándo habla el usuario)
            "turn_detection": {
                "type": "azure_semantic_vad",  # Usa detección de actividad de voz semántica de Azure
                "threshold": 0.3,  # Umbral de sensibilidad para detectar voz (0-1)
                "prefix_padding_ms": 200,  # Milisegundos de audio a incluir antes del inicio detectado
                "silence_duration_ms": 300,  # Milisegundos de silencio para considerar fin de habla
                "remove_filler_words": False,  # No remover muletillas (eh, um, ah, etc.)
                # Configuración de detección semántica del fin de una oración/expresión
                "end_of_utterance_detection": {
                    "model": "semantic_detection_v1",  # Modelo de detección semántica v1
                    "threshold": 0.01,  # Umbral de confianza para detectar fin de expresión
                    "timeout": 2,  # Tiempo máximo en segundos antes de considerar fin forzado
                },
            },
            # Configuración de reducción de ruido en el audio de entrada
            "input_audio_noise_reduction": {
                "type": "azure_deep_noise_suppression"  # Usa supresión profunda de ruido de Azure
            },
            # Configuración de cancelación de eco en el audio de entrada
            "input_audio_echo_cancellation": {
                "type": "server_echo_cancellation"  # Cancelación de eco procesada en el servidor
            },
            # Configuración de la voz del agente (síntesis de voz/TTS)
            "voice": {
                "name": "en-US-Emma2:DragonHDLatestNeural",  # Voz neural Emma2 en inglés US
                "type": "azure-standard",  # Tipo de voz estándar de Azure
                "temperature": 0.8,  # Variabilidad/creatividad en la entonación (0-1)
                "speaking-rate": 1  # Velocidad de habla (1 = velocidad normal)
            },
        },
        "event_id": ""  # ID del evento (vacío para este mensaje inicial)
    }
    # Envía la configuración de sesión al servidor en formato JSON
    connection.send(json.dumps(session_update))
    print("Session created: ", json.dumps(session_update))

    # Log session configuration
    # Registra la configuración de la sesión en el archivo de log de conversación
    write_conversation_log(f'Session Config: {json.dumps(session_update)}')

    # ----- Creación de hilos para operaciones concurrentes -----
    # Create and start threads
    # Hilo para capturar audio del micrófono y enviarlo al servidor
    send_thread = threading.Thread(target=listen_and_send_audio, args=(connection,))
    # Hilo para recibir audio del servidor y reproducirlo en los altavoces
    receive_thread = threading.Thread(target=receive_audio_and_playback, args=(connection,))
    # Hilo para monitorear entrada del teclado y permitir salir del chat
    keyboard_thread = threading.Thread(target=read_keyboard_and_quit)

    print("Starting the chat ...")

    # Inicia los tres hilos de ejecución concurrente
    send_thread.start()  # Comienza a capturar y enviar audio
    receive_thread.start()  # Comienza a recibir y reproducir audio
    keyboard_thread.start()  # Comienza a monitorear el teclado

    # ----- Espera y sincronización de hilos -----
    # Wait for any thread to complete (usually the keyboard thread when user quits)
    # Espera a que el hilo del teclado termine (cuando el usuario presiona 'q')
    keyboard_thread.join()

    # Signal other threads to stop
    # Señaliza a todos los hilos que deben detenerse
    stop_event.set()

    # Wait for other threads to finish
    # Espera a que los hilos de audio terminen (con timeout de 2 segundos cada uno)
    send_thread.join(timeout=2)  # Espera al hilo de envío de audio
    receive_thread.join(timeout=2)  # Espera al hilo de recepción de audio

    # Cierra la conexión WebSocket con el servidor
    connection.close()
    print("Chat done.")

# --- Fin de la Función Principal ---
# --- End of Main Function ---

# ===== CONFIGURACIÓN DE LOGGING Y CONSTANTES =====
logger = logging.getLogger(__name__)  # Crea un logger para este módulo
AUDIO_SAMPLE_RATE = 24000  # Frecuencia de muestreo del audio en Hz (24 kHz)

# ===== CLASE DE CONEXIÓN WEBSOCKET =====
class VoiceLiveConnection:
    """Clase que maneja la conexión WebSocket con el servicio Azure Voice Live"""

    def __init__(self, url: str, headers: dict) -> None:
        """Inicializa la conexión con URL y headers"""
        self._url = url  # URL del endpoint WebSocket
        self._headers = headers  # Headers HTTP para la conexión (autenticación, etc.)
        self._ws = None  # Objeto WebSocketApp (inicialmente None)
        self._message_queue = queue.Queue()  # Cola para almacenar mensajes recibidos
        self._connected = False  # Flag que indica si la conexión está establecida

    def connect(self) -> None:
        """Establece la conexión WebSocket con el servidor"""

        # ----- Funciones callback para eventos del WebSocket -----

        def on_message(ws, message):
            """Callback ejecutado cuando se recibe un mensaje del servidor"""
            self._message_queue.put(message)  # Agrega el mensaje a la cola para procesarlo después

        def on_error(ws, error):
            """Callback ejecutado cuando ocurre un error en el WebSocket"""
            logger.error(f"WebSocket error: {error}")  # Registra el error en el log

        def on_close(ws, close_status_code, close_msg):
            """Callback ejecutado cuando el WebSocket se cierra"""
            logger.info("WebSocket connection closed")  # Registra el cierre en el log
            self._connected = False  # Marca la conexión como cerrada

        def on_open(ws):
            """Callback ejecutado cuando el WebSocket se abre exitosamente"""
            logger.info("WebSocket connection opened")  # Registra la apertura en el log
            self._connected = True  # Marca la conexión como establecida

        # ----- Creación del WebSocketApp -----
        # Crea la aplicación WebSocket con los callbacks definidos
        self._ws = websocket.WebSocketApp(
            self._url,  # URL del endpoint WebSocket
            header=self._headers,  # Headers de autenticación
            on_message=on_message,  # Callback para mensajes recibidos
            on_error=on_error,  # Callback para errores
            on_close=on_close,  # Callback para cierre de conexión
            on_open=on_open  # Callback para apertura de conexión
        )

        # ----- Ejecución del WebSocket en hilo separado -----
        # Start WebSocket in a separate thread
        # Crea un hilo para ejecutar el WebSocket sin bloquear el hilo principal
        self._ws_thread = threading.Thread(target=self._ws.run_forever)
        self._ws_thread.daemon = True  # Hilo daemon (se cierra cuando el programa termina)
        self._ws_thread.start()  # Inicia el hilo

        # ----- Espera hasta que la conexión se establezca -----
        # Wait for connection to be established
        timeout = 10  # Tiempo máximo de espera en segundos
        start_time = time.time()  # Registra el tiempo de inicio
        # Espera activa: verifica cada 100ms si la conexión se estableció
        while not self._connected and time.time() - start_time < timeout:
            time.sleep(0.1)  # Espera 100 milisegundos entre verificaciones

        # Si después del timeout no se conectó, lanza una excepción
        if not self._connected:
            raise ConnectionError("Failed to establish WebSocket connection")

    def recv(self) -> str:
        """Recibe un mensaje de la cola de mensajes (bloqueante con timeout)"""
        try:
            # Intenta obtener un mensaje de la cola, esperando máximo 1 segundo
            return self._message_queue.get(timeout=1)
        except queue.Empty:
            # Si no hay mensajes en 1 segundo, retorna None
            return None

    def send(self, message: str) -> None:
        """Envía un mensaje al servidor a través del WebSocket"""
        # Solo envía si el WebSocket existe y está conectado
        if self._ws and self._connected:
            self._ws.send(message)  # Envía el mensaje como string

    def close(self) -> None:
        """Cierra la conexión WebSocket"""
        if self._ws:  # Si existe el objeto WebSocket
            self._ws.close()  # Cierra la conexión
            self._connected = False  # Marca como desconectado

# ===== CLASE CLIENTE DE AZURE VOICE LIVE =====
class AzureVoiceLive:
    """Cliente principal para interactuar con el servicio Azure Voice Live"""

    def __init__(
        self,
        *,  # Fuerza que todos los parámetros se pasen por nombre (keyword-only)
        azure_endpoint: str | None = None,  # URL del endpoint de Azure
        api_version: str | None = None,  # Versión de la API a utilizar
        token: str | None = None,  # Token de autenticación (opción recomendada)
        api_key: str | None = None,  # Clave API (alternativa al token)
    ) -> None:
        """Inicializa el cliente con las credenciales y configuración necesarias"""

        self._azure_endpoint = azure_endpoint  # Almacena el endpoint
        self._api_version = api_version  # Almacena la versión de la API
        self._token = token  # Almacena el token de autenticación
        self._api_key = api_key  # Almacena la clave API (si se usa)
        self._connection = None  # Referencia a la conexión (inicialmente None)

    def connect(self, agent_connection_string: str, agent_id: str, agent_access_token: str) -> VoiceLiveConnection:
        """Establece una conexión con Voice Live usando connection string del agente (para AI Hub)"""

        # ----- Validaciones de parámetros -----
        # Verifica que no haya una conexión previa activa
        if self._connection is not None:
            raise ValueError("Already connected to the Voice Live API.")
        # Valida que se proporcione el connection string del agente (específico para Hub)
        if not agent_connection_string:
            raise ValueError("Agent connection string is required.")
        # Valida que se proporcione el ID del agente
        if not agent_id:
            raise ValueError("Agent ID is required.")
        # Valida que se proporcione el token de acceso del agente
        if not agent_access_token:
            raise ValueError("Agent access token is required.")

        # ----- Construcción de la URL del WebSocket -----
        # Convierte el endpoint HTTP a WebSocket (wss://) y elimina slash final
        azure_ws_endpoint = self._azure_endpoint.rstrip('/').replace("https://", "wss://")

        # Construye la URL con agent-connection-string (para Hub) en lugar de agent-project-name
        url = f"{azure_ws_endpoint}/voice-live/realtime?api-version={self._api_version}&agent-connection-string={agent_connection_string}&agent-id={agent_id}&agent-access-token={agent_access_token}"

        # ----- Construcción de headers de autenticación -----
        # Crea el header de autenticación: Bearer token si existe, sino api-key
        auth_header = {"Authorization": f"Bearer {self._token}"} if self._token else {"api-key": self._api_key}
        # Genera un ID único para esta solicitud (útil para debugging y tracking)
        request_id = uuid.uuid4()
        # Combina el request ID con el header de autenticación
        headers = {"x-ms-client-request-id": str(request_id), **auth_header}

        # ----- Creación y establecimiento de la conexión -----
        # Crea el objeto de conexión con la URL y headers
        self._connection = VoiceLiveConnection(url, headers)
        # Establece la conexión WebSocket
        self._connection.connect()
        # Retorna la conexión establecida
        return self._connection

# ===== CLASE DE REPRODUCTOR DE AUDIO ASÍNCRONO =====
class AudioPlayerAsync:
    """Clase que reproduce audio de manera asíncrona usando un buffer en cola"""

    def __init__(self):
        """Inicializa el reproductor con su buffer, stream y estado"""
        self.queue = deque()  # Cola de doble extremo para buffer de datos de audio
        self.lock = threading.Lock()  # Lock para sincronización entre hilos (thread-safe)
        # Crea un stream de salida de audio con configuración específica
        self.stream = sd.OutputStream(
            callback=self.callback,  # Función que será llamada para obtener datos de audio
            samplerate=AUDIO_SAMPLE_RATE,  # Frecuencia de muestreo (24 kHz)
            channels=1,  # Audio mono (1 canal)
            dtype=np.int16,  # Tipo de datos: enteros de 16 bits con signo
            blocksize=2400,  # Tamaño del bloque de audio en frames (100ms a 24kHz)
        )
        self.playing = False  # Flag que indica si el reproductor está activo

    def callback(self, outdata, frames, time, status):
        """Callback llamado por el stream de audio cuando necesita datos para reproducir"""
        # Si hay algún problema con el stream, lo registra en el log
        if status:
            logger.warning(f"Stream status: {status}")

        # Sección crítica: acceso thread-safe a la cola
        with self.lock:
            # Crea un array vacío donde se acumularán los datos de audio
            data = np.empty(0, dtype=np.int16)

            # Llena el buffer con datos de la cola hasta tener suficientes frames
            while len(data) < frames and len(self.queue) > 0:
                item = self.queue.popleft()  # Extrae el primer elemento de la cola
                frames_needed = frames - len(data)  # Calcula cuántos frames faltan
                # Concatena los datos necesarios al array de salida
                data = np.concatenate((data, item[:frames_needed]))
                # Si el item tiene más datos de los necesarios, devuelve el resto a la cola
                if len(item) > frames_needed:
                    self.queue.appendleft(item[frames_needed:])

            # Si no hay suficientes datos, rellena con silencio (ceros)
            if len(data) < frames:
                data = np.concatenate((data, np.zeros(frames - len(data), dtype=np.int16)))

        # Escribe los datos al buffer de salida (reshape para formato mono)
        outdata[:] = data.reshape(-1, 1)

    def add_data(self, data: bytes):
        """Agrega datos de audio al buffer de reproducción"""
        # Sección crítica: acceso thread-safe a la cola
        with self.lock:
            # Convierte los bytes a un array NumPy de enteros de 16 bits
            np_data = np.frombuffer(data, dtype=np.int16)
            # Agrega los datos al final de la cola
            self.queue.append(np_data)
            # Si no está reproduciendo y hay datos en la cola, inicia la reproducción
            if not self.playing and len(self.queue) > 0:
                self.start()

    def start(self):
        """Inicia la reproducción de audio"""
        if not self.playing:  # Solo inicia si no está ya reproduciendo
            self.playing = True  # Marca como reproduciendo
            self.stream.start()  # Inicia el stream de audio

    def stop(self):
        """Detiene la reproducción y limpia el buffer"""
        with self.lock:  # Acceso thread-safe
            self.queue.clear()  # Limpia todos los datos pendientes en la cola
        self.playing = False  # Marca como no reproduciendo
        self.stream.stop()  # Detiene el stream de audio

    def terminate(self):
        """Termina completamente el reproductor y libera recursos"""
        with self.lock:  # Acceso thread-safe
            self.queue.clear()  # Limpia la cola
        self.stream.stop()  # Detiene el stream
        self.stream.close()  # Cierra y libera los recursos del stream

# ===== FUNCIÓN PARA CAPTURAR Y ENVIAR AUDIO =====
def listen_and_send_audio(connection: VoiceLiveConnection) -> None:
    """Captura audio del micrófono y lo envía al servidor en tiempo real"""
    logger.info("Starting audio stream ...")

    # Crea un stream de entrada de audio (micrófono)
    stream = sd.InputStream(channels=1, samplerate=AUDIO_SAMPLE_RATE, dtype="int16")
    try:
        stream.start()  # Inicia la captura de audio
        # Calcula el tamaño de lectura: 20ms de audio (0.02 segundos)
        read_size = int(AUDIO_SAMPLE_RATE * 0.02)

        # Bucle principal: continúa hasta que se active el evento de parada
        while not stop_event.is_set():
            # Verifica si hay suficientes datos de audio disponibles para leer
            if stream.read_available >= read_size:
                # Lee los datos de audio del stream
                data, _ = stream.read(read_size)
                # Codifica los datos binarios en base64 para transmitirlos como texto
                audio = base64.b64encode(data).decode("utf-8")
                # Construye el mensaje JSON con el tipo y los datos de audio
                param = {"type": "input_audio_buffer.append", "audio": audio, "event_id": ""}
                # Convierte el diccionario a string JSON
                data_json = json.dumps(param)
                # Envía el mensaje al servidor a través del WebSocket
                connection.send(data_json)
            else:
                # Si no hay datos disponibles, espera un poco para evitar busy waiting
                time.sleep(0.001)  # Small sleep to prevent busy waiting
    except Exception as e:
        # Si ocurre algún error, lo registra en el log
        logger.error(f"Audio stream interrupted. {e}")
    finally:
        # Siempre ejecuta esta sección al terminar (normal o por error)
        stream.stop()  # Detiene la captura de audio
        stream.close()  # Cierra el stream y libera recursos
        logger.info("Audio stream closed.")

# ===== FUNCIÓN PARA RECIBIR Y REPRODUCIR AUDIO =====
def receive_audio_and_playback(connection: VoiceLiveConnection) -> None:
    """Recibe eventos del servidor, procesa audio y transcripciones, y reproduce el audio"""
    last_audio_item_id = None  # Guarda el ID del último item de audio procesado
    audio_player = AudioPlayerAsync()  # Crea el reproductor de audio asíncrono

    logger.info("Starting audio playback ...")
    try:
        # Bucle principal: continúa hasta que se active el evento de parada
        while not stop_event.is_set():
            # Recibe un mensaje del servidor (bloqueante con timeout de 1 segundo)
            raw_event = connection.recv()
            # Si no hay mensaje (timeout), continúa al siguiente ciclo
            if raw_event is None:
                continue

            try:
                # Parsea el mensaje JSON recibido
                event = json.loads(raw_event)
                # Extrae el tipo de evento
                event_type = event.get("type")
                print(f"Received event:", {event_type})

                # ----- Procesamiento de diferentes tipos de eventos -----

                # Evento: sesión creada
                if event_type == "session.created":
                    session = event.get("session")  # Obtiene los datos de la sesión
                    logger.info(f"Session created: {session.get('id')}")  # Log del ID de sesión
                    # Registra el ID de sesión en el archivo de conversación
                    write_conversation_log(f"SessionID: {session.get('id')}")

                # Evento: transcripción del audio del usuario completada
                elif event_type == "conversation.item.input_audio_transcription.completed":
                    # Formatea la transcripción del usuario
                    user_transcript = f'User Input:\t{event.get("transcript", "")}'
                    print(f'\n\t{user_transcript}\n')  # Imprime en consola
                    write_conversation_log(user_transcript)  # Guarda en log de conversación

                # Evento: respuesta de texto del agente completada
                elif event_type == "response.text.done":
                    # Formatea la respuesta de texto del agente
                    agent_text = f'Agent Text Response:\t{event.get("text", "")}'
                    print(f'\n\t{agent_text}\n')  # Imprime en consola
                    write_conversation_log(agent_text)  # Guarda en log de conversación

                # Evento: transcripción del audio del agente completada
                elif event_type == "response.audio_transcript.done":
                    # Formatea la transcripción del audio del agente
                    agent_audio = f'Agent Audio Response:\t{event.get("transcript", "")}'
                    print(f'\n\t{agent_audio}\n')  # Imprime en consola
                    write_conversation_log(agent_audio)  # Guarda en log de conversación

                # Evento: delta de audio (fragmento de audio del agente)
                elif event_type == "response.audio.delta":
                    # Si es un nuevo item de audio, actualiza el ID
                    if event.get("item_id") != last_audio_item_id:
                        last_audio_item_id = event.get("item_id")

                    # Decodifica el audio de base64 a bytes
                    bytes_data = base64.b64decode(event.get("delta", ""))
                    # Si hay datos, registra la longitud en el log de debug
                    if bytes_data:
                        logger.debug(f"Received audio data of length: {len(bytes_data)}")
                    # Agrega los datos de audio al reproductor para que los reproduzca
                    audio_player.add_data(bytes_data)

                # Evento: el usuario empezó a hablar
                elif event.get("type") == "input_audio_buffer.speech_started":
                    print("Speech started")
                    # Detiene la reproducción del agente para escuchar al usuario
                    audio_player.stop()

                # Evento: error recibido del servidor
                elif event.get("type") == "error":
                    # Extrae los detalles del error
                    error_details = event.get("error", {})
                    error_type = error_details.get("type", "Unknown")
                    error_code = error_details.get("code", "Unknown")
                    error_message = error_details.get("message", "No message provided")
                    # Lanza una excepción con los detalles del error
                    raise ValueError(f"Error received: Type={error_type}, Code={error_code}, Message={error_message}")

            # Manejo de error al parsear JSON
            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse JSON event: {e}")
                continue  # Continúa con el siguiente evento
            # Manejo de errores de codificación Unicode (caracteres especiales)
            except UnicodeEncodeError as e:
                # Manejar errores de codificación sin interrumpir la conversación
                logger.warning(f"Unicode encoding error (continuing): {e}")
                continue  # Continúa con el siguiente evento

    # Manejo de cualquier otra excepción no capturada
    except Exception as e:
        logger.error(f"Error in audio playback: {e}")
    finally:
        # Siempre se ejecuta al finalizar (normal o por error)
        audio_player.terminate()  # Termina el reproductor y libera recursos
        logger.info("Playback done.")

# ===== FUNCIÓN PARA MONITOREAR TECLADO Y SALIR =====
def read_keyboard_and_quit() -> None:
    """Monitorea la entrada del teclado y permite salir del chat presionando 'q'"""
    print("Press 'q' and Enter to quit the chat.")
    # Bucle que continúa hasta que se active el evento de parada
    while not stop_event.is_set():
        try:
            # Lee la entrada del usuario desde el teclado
            user_input = input()
            # Si el usuario ingresa 'q' (ignorando espacios y mayúsculas)
            if user_input.strip().lower() == 'q':
                print("Quitting the chat...")
                stop_event.set()  # Activa el evento de parada para todos los hilos
                break  # Sale del bucle
        except EOFError:
            # Maneja el caso donde la entrada es interrumpida (Ctrl+D, stdin cerrado, etc.)
            # Handle case where input is interrupted
            break

# ===== FUNCIÓN PARA ESCRIBIR EN EL LOG DE CONVERSACIÓN =====
def write_conversation_log(message: str) -> None:
    """Escribe un mensaje en el archivo de log de conversación con manejo de errores UTF-8"""
    """Write a message to the conversation log."""
    # FIX: Agregar encoding='utf-8' para manejar caracteres especiales
    try:
        # Abre el archivo en modo append con codificación UTF-8 para soportar caracteres especiales
        with open(f'logs/{logfilename}', 'a', encoding='utf-8') as conversation_log:
            conversation_log.write(message + "\n")  # Escribe el mensaje con salto de línea
    except Exception as e:
        # Si falla el logging, continuar sin interrumpir la conversación
        # Registra la advertencia en el log pero no interrumpe la ejecución
        logger.warning(f"Could not write to conversation log: {e}")

# ===== BLOQUE PRINCIPAL DE EJECUCIÓN =====
if __name__ == "__main__":
    try:
        # ----- Configuración inicial del entorno -----
        # Change to the directory where this script is located
        # Cambia el directorio de trabajo al directorio donde está este script
        os.chdir(os.path.dirname(os.path.abspath(__file__)))

        # Add folder for logging
        # Crea el directorio 'logs' si no existe
        if not os.path.exists('logs'):
            os.makedirs('logs')

        # Add timestamp for logfiles
        # Genera un timestamp para los nombres de archivos de log
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        # Define el nombre del archivo de log de conversación
        logfilename = f"{timestamp}_conversation.log"

        # ----- Configuración mejorada del sistema de logging con UTF-8 -----
        # FIX: Configurar logging con UTF-8
        # Crear un manejador de archivo con codificación UTF-8
        # Crea un handler para escribir logs a archivo con codificación UTF-8
        file_handler = logging.FileHandler(
            f'logs/{timestamp}_voicelive.log',  # Archivo de log con timestamp
            mode='w',  # Modo escritura (sobreescribe si existe)
            encoding='utf-8'  # Codificación UTF-8 para soportar caracteres especiales
        )
        file_handler.setLevel(logging.DEBUG)  # Nivel de logging del handler

        # Crear formato para el logging
        # Define el formato de los mensajes de log
        formatter = logging.Formatter('%(asctime)s:%(name)s:%(levelname)s:%(message)s')
        file_handler.setFormatter(formatter)  # Asigna el formato al handler

        # Configurar el logger raíz
        # Configura el logging básico con el handler personalizado
        logging.basicConfig(
            level=logging.DEBUG,  # Nivel de logging: DEBUG (registra todo)
            handlers=[file_handler]  # Lista de handlers (en este caso solo el archivo)
        )

        # ----- Carga de variables de entorno -----
        # Load environment variables from .env file
        # Carga las variables de entorno desde el archivo .env
        load_dotenv("./.env", override=True)

        # ----- Configuración de manejadores de señales -----
        # Set up signal handler for graceful shutdown
        def signal_handler(signum, frame):
            """Manejador de señales para cierre graceful del programa"""
            print("\nReceived interrupt signal, shutting down...")
            stop_event.set()  # Activa el evento de parada
            sys.exit(0)  # Sale del programa

        # Registra el manejador para SIGINT (Ctrl+C)
        signal.signal(signal.SIGINT, signal_handler)
        # Registra el manejador para SIGTERM (terminación del proceso)
        signal.signal(signal.SIGTERM, signal_handler)

        # ----- Ejecución de la función principal -----
        main()

    except Exception as e:
        # Captura cualquier excepción no manejada e imprime el error
        print(f"Error: {e}")
        stop_event.set()  # Activa el evento de parada para detener todos los hilos