# agent_001.py - Versión CORREGIDA
# Este script implementa un asistente de producción usando Azure AI

# Importar el módulo os para acceder a variables de entorno y funcionalidades del sistema operativo
import os
# Importar time para manejar pausas y esperas durante la ejecución
import time
# Importar json para serializar y deserializar datos en formato JSON
import json
# Importar datetime y timedelta para manejar fechas y duraciones temporales
from datetime import datetime, timedelta
# Importar Optional y Dict para anotaciones de tipo, mejorando la claridad del código
from typing import Optional, Dict
# Importar AIProjectClient para conectarse y gestionar el proyecto de Azure AI
from azure.ai.projects import AIProjectClient
# Importar DefaultAzureCredential para autenticación automática con Azure
from azure.identity import DefaultAzureCredential
# Importar load_dotenv para cargar variables de entorno desde un archivo .env
from dotenv import load_dotenv

# Cargar variables de entorno desde el archivo .env en el directorio actual
# Esto permite configurar credenciales y parámetros sin hardcodearlos en el código
load_dotenv()

class ProductionAssistant:
    """
    Asistente de producción que reutiliza un agente existente
    y gestiona hilos de manera eficiente
    """

    def __init__(self):
        """Inicializa las configuraciones y obtiene el ID del agente existente"""
        # Obtener la cadena de conexión del proyecto de Azure desde las variables de entorno
        # Esta cadena contiene toda la información necesaria para conectarse al proyecto
        self.connection_string = os.getenv("PROJECT_CONNECTION_STRING")

        # Obtener el ID del agente de Azure AI que se reutilizará
        # Este ID identifica un agente ya creado en Azure
        self.agent_id = os.getenv("AZURE_AGENT_ID")

        # Obtener el nombre del modelo de despliegue (ej: gpt-4, gpt-35-turbo, etc.)
        # Este es el modelo de IA que procesará las consultas
        self.model = os.getenv("MODEL_DEPLOYMENT_NAME")

        # Obtener el número de días que se mantendrán los hilos antes de eliminarlos
        # Si no está definido en .env, se usa 30 días por defecto
        self.retention_days = int(os.getenv("THREAD_RETENTION_DAYS", "30"))

        # Obtener el número máximo de hilos que puede tener un usuario simultáneamente
        # Si no está definido, se permite un máximo de 5 hilos por defecto
        self.max_threads_per_user = int(os.getenv("MAX_THREADS_PER_USER", "5"))

        # Determinar si la limpieza automática de hilos está habilitada
        # Convierte el valor a minúsculas y compara con "true" para obtener un booleano
        self.auto_cleanup = os.getenv("AUTO_CLEANUP_ENABLED", "true").lower() == "true"

        # Inicializar un diccionario para almacenar los hilos activos de cada usuario
        # Clave: user_id, Valor: thread_id
        # En un entorno de producción real, esto debería guardarse en una base de datos
        self.user_threads = {}

        # Imprimir mensaje de confirmación de inicialización
        print(f"🚀 Asistente inicializado")
        # Mostrar el ID del agente que se está utilizando
        print(f"📌 Agent ID: {self.agent_id}")
        # Mostrar el modelo de IA configurado
        print(f"🤖 Modelo: {self.model}")
        # Mostrar si la limpieza automática está activada o desactivada
        print(f"🔧 Auto-limpieza: {self.auto_cleanup}")
        # Mostrar el número de días que se retendrán los hilos
        print(f"📅 Retención de hilos: {self.retention_days} días")

        # Llamar al método privado para verificar que el agente configurado existe en Azure
        # Si no existe, se intentará crear uno nuevo
        self._verify_agent()
    
    def _get_client(self):
        """Crea un nuevo cliente para cada operación"""
        # Crear y retornar una instancia del cliente de Azure AI Projects
        # Se crea una nueva instancia por cada operación para evitar problemas de conexión persistente
        return AIProjectClient.from_connection_string(
            # Usar DefaultAzureCredential que intenta varios métodos de autenticación automáticamente
            # (variables de entorno, identidad administrada, Azure CLI, etc.)
            credential=DefaultAzureCredential(),
            # Pasar la cadena de conexión que identifica el proyecto de Azure AI
            conn_str=self.connection_string
        )

    def _verify_agent(self):
        """Verifica que el agente configurado existe"""
        try:
            # Obtener una nueva instancia del cliente
            client = self._get_client()
            # Usar context manager (with) para asegurar el cierre apropiado del cliente
            with client:
                # Intentar obtener el agente desde Azure usando el ID configurado
                # Si el agente no existe, esto lanzará una excepción
                agent = client.agents.get_agent(agent_id=self.agent_id)
                # Si llegamos aquí, el agente existe - mostrar confirmación con su nombre
                print(f"✅ Agente verificado: {agent.name}")
                # Retornar True indicando que la verificación fue exitosa
                return True
        except Exception as e:
            # Si hay cualquier error al verificar el agente (no existe, problemas de red, etc.)
            # Mostrar mensaje de advertencia con el ID del agente que no se pudo verificar
            print(f"⚠️ Error: No se pudo verificar el agente {self.agent_id}")
            # Mostrar los detalles técnicos del error para debugging
            print(f"   Detalles: {e}")
            # Informar al usuario que se creará un nuevo agente
            print(f"   Creando nuevo agente...")
            # Llamar al método que crea un nuevo agente en Azure
            self._create_new_agent()
    
    def _create_new_agent(self):
        """Crea un nuevo agente si el configurado no existe"""
        try:
            # Obtener una nueva instancia del cliente de Azure AI
            client = self._get_client()
            # Usar context manager para manejo seguro de la conexión
            with client:
                # Crear un nuevo agente en Azure AI con la configuración especificada
                agent = client.agents.create_agent(
                    # Especificar el modelo de IA a usar (ej: gpt-4, gpt-35-turbo)
                    model=self.model,
                    # Asignar un nombre descriptivo al agente para identificarlo fácilmente
                    name="production-assistant",
                    # Definir las instrucciones del sistema que guiarán el comportamiento del agente
                    # Estas instrucciones determinan la personalidad y estilo de respuesta
                    instructions="Eres un asistente útil y profesional. Proporciona respuestas claras y concisas."
                )
                # Actualizar el atributo agent_id con el ID del agente recién creado
                # Este ID se usará para todas las interacciones futuras
                self.agent_id = agent.id
                # Mostrar confirmación de que el agente fue creado exitosamente
                print(f"✅ Nuevo agente creado: {agent.id}")
                # Advertir al usuario que debe actualizar el archivo .env con el nuevo ID
                # Esto evitará crear un nuevo agente en cada ejecución
                print(f"⚠️  Actualiza tu .env con: AZURE_AGENT_ID={agent.id}")
        except Exception as e:
            # Si ocurre un error durante la creación del agente, mostrarlo
            print(f"❌ Error creando agente: {e}")
            # Re-lanzar la excepción para que el programa no continúe sin un agente válido
            raise
    
    def create_session(self, user_id: str, persistent: bool = False) -> Optional[str]:
        """
        Crea o recupera una sesión de chat para un usuario

        Args:
            user_id: Identificador del usuario
            persistent: Si True, mantiene el hilo entre sesiones

        Returns:
            ID del hilo creado o recuperado
        """
        try:
            # Verificar si se solicita persistencia Y si ya existe un hilo para este usuario
            if persistent and user_id in self.user_threads:
                # Recuperar el thread_id del diccionario de hilos de usuario
                thread_id = self.user_threads[user_id]
                # Informar que se está reutilizando un hilo existente
                print(f"📂 Recuperando hilo existente para {user_id}: {thread_id}")
                # Retornar el ID del hilo existente en lugar de crear uno nuevo
                return thread_id

            # Si no hay hilo existente o no es persistente, crear uno nuevo
            # Obtener una instancia del cliente
            client = self._get_client()
            # Usar context manager para gestión segura de la conexión
            with client:
                # Crear un nuevo hilo (thread) de conversación en Azure
                # Un hilo mantiene el historial de mensajes entre el usuario y el asistente
                thread = client.agents.create_thread()
                # Extraer el ID único del hilo creado
                thread_id = thread.id

            # Si se solicita persistencia, guardar el hilo en el diccionario
            # Esto permite recuperarlo en futuras sesiones del mismo usuario
            if persistent:
                # Asociar el thread_id con el user_id en el diccionario
                # En producción, esto se guardaría en una base de datos
                self.user_threads[user_id] = thread_id

            # Informar que se creó un nuevo hilo para el usuario
            print(f"🆕 Nuevo hilo creado para {user_id}: {thread_id}")
            # Retornar el ID del hilo recién creado
            return thread_id

        except Exception as e:
            # Si ocurre un error durante la creación de la sesión, mostrarlo
            print(f"❌ Error creando sesión: {e}")
            # Retornar None para indicar que la operación falló
            return None
    
    def send_message(self, thread_id: str, user_message: str) -> Optional[str]:
        """
        Envía un mensaje al asistente y obtiene la respuesta

        Args:
            thread_id: ID del hilo de conversación
            user_message: Mensaje del usuario

        Returns:
            Respuesta del asistente o None si hay error
        """
        try:
            # Obtener una instancia del cliente de Azure AI
            client = self._get_client()
            # Usar context manager para gestión segura de recursos
            with client:
                # Crear un nuevo mensaje en el hilo de conversación
                # Este mensaje representa lo que el usuario escribió
                message = client.agents.create_message(
                    # Especificar en qué hilo se agrega el mensaje
                    thread_id=thread_id,
                    # Establecer el rol como "user" (otros roles: "assistant", "system")
                    role="user",
                    # El contenido textual del mensaje del usuario
                    content=user_message
                )
                # Mostrar confirmación con los primeros 8 caracteres del ID del mensaje
                print(f"💬 Mensaje enviado: {message.id[:8]}...")

                # Crear una "ejecución" (run) del asistente
                # Esto le indica a Azure que procese los mensajes del hilo con el agente
                run = client.agents.create_run(
                    # Especificar el hilo que contiene los mensajes a procesar
                    thread_id=thread_id,
                    # Especificar qué agente/asistente procesará los mensajes
                    agent_id=self.agent_id
                )

                # Esperar a que el asistente termine de procesar
                # Mostrar indicador de progreso
                print("⏳ Procesando...", end="")
                # Continuar en bucle mientras el estado sea queued, in_progress o requires_action
                # Estos estados indican que el asistente aún está trabajando
                while run.status in ["queued", "in_progress", "requires_action"]:
                    # Esperar 1 segundo antes de verificar el estado nuevamente
                    # Esto evita hacer demasiadas llamadas a la API
                    time.sleep(1)
                    # Imprimir un punto como indicador de progreso
                    # flush=True asegura que se muestre inmediatamente sin buffer
                    print(".", end="", flush=True)
                    # Obtener el estado actualizado de la ejecución
                    run = client.agents.get_run(
                        thread_id=thread_id,
                        run_id=run.id
                    )
                # Cuando el bucle termina, imprimir marca de completado
                print(" ✅")

                # Obtener todos los mensajes del hilo
                # Esto incluye tanto los mensajes del usuario como las respuestas del asistente
                messages = client.agents.list_messages(thread_id=thread_id)

                # Extraer el mensaje más reciente que es la respuesta del asistente
                # data[0] es el mensaje más reciente
                # content[0] es el primer bloque de contenido
                # text.value es el texto real de la respuesta
                assistant_response = messages.data[0].content[0].text.value
                # Retornar la respuesta del asistente al llamador
                return assistant_response

        except Exception as e:
            # Si ocurre un error en cualquier parte del proceso, mostrarlo
            print(f"❌ Error enviando mensaje: {e}")
            # Retornar None para indicar que hubo un fallo
            return None
    
    def cleanup_thread(self, thread_id: str, user_id: Optional[str] = None):
        """
        Elimina un hilo específico

        Args:
            thread_id: ID del hilo a eliminar
            user_id: ID del usuario (opcional, para limpiar del diccionario)
        """
        try:
            # Obtener una instancia del cliente de Azure AI
            client = self._get_client()
            # Usar context manager para gestión segura de recursos
            with client:
                # Eliminar el hilo de conversación del servicio de Azure
                # Esto borra permanentemente el historial de mensajes
                client.agents.delete_thread(thread_id=thread_id)
                # Confirmar que el hilo fue eliminado exitosamente
                print(f"🗑️ Hilo eliminado: {thread_id}")

            # Si se proporcionó un user_id, limpiar también del diccionario local
            # Verificar que el user_id exista en el diccionario antes de intentar eliminarlo
            if user_id and user_id in self.user_threads:
                # Eliminar la entrada del diccionario para liberar memoria
                del self.user_threads[user_id]

        except Exception as e:
            # Si ocurre un error al eliminar (ej: hilo no existe, problemas de red)
            # Mostrar advertencia pero no detener la ejecución
            print(f"⚠️ Error eliminando hilo: {e}")

    def list_all_threads(self):
        """Lista todos los hilos existentes en el proyecto"""
        try:
            # Obtener una instancia del cliente de Azure AI
            client = self._get_client()
            # Usar context manager para gestión segura de recursos
            with client:
                # Nota: Esta funcionalidad puede no estar disponible en todas las versiones
                # del SDK. Si no funciona, puedes comentar esta función.
                # Obtener la lista de todos los hilos del proyecto
                threads = client.agents.list_threads()
                # Mostrar encabezado de la lista
                print(f"\n📋 Hilos existentes:")
                # Iterar sobre cada hilo en la lista
                for thread in threads:
                    # Mostrar el ID del hilo y su fecha de creación
                    print(f"   - {thread.id} (Creado: {thread.created_at})")
                # Retornar la lista completa de hilos
                return threads
        except Exception as e:
            # Si la funcionalidad no está disponible o hay un error
            # Mostrar advertencia y retornar lista vacía
            print(f"⚠️ No se pudieron listar los hilos: {e}")
            return []

    def get_stats(self) -> Dict:
        """Obtiene estadísticas del uso actual"""
        # Retornar un diccionario con estadísticas del sistema
        return {
            # ID del agente que se está utilizando
            "agent_id": self.agent_id,
            # Número de hilos activos almacenados en memoria
            "active_threads": len(self.user_threads),
            # Lista de IDs de usuarios que tienen hilos activos
            "users": list(self.user_threads.keys()),
            # Estado de la configuración de limpieza automática
            "auto_cleanup": self.auto_cleanup,
            # Número de días configurado para retención de hilos
            "retention_days": self.retention_days
        }


def demo_conversacion_temporal():
    """Demo: Conversación temporal (se elimina al finalizar)"""
    # Imprimir separador visual para identificar la sección
    print("\n" + "="*60)
    # Mostrar título de la demostración
    print("DEMO 1: Conversación Temporal (sin persistencia)")
    print("="*60)

    # Crear una instancia del asistente de producción
    assistant = ProductionAssistant()
    # Definir un ID de usuario para esta demostración
    user_id = "demo_user_temp"
    # Inicializar variable para almacenar el ID del hilo
    thread_id = None

    try:
        # Crear una sesión temporal (persistent=False significa que no se guardará)
        # La sesión se creará pero no se almacenará en el diccionario de usuarios
        thread_id = assistant.create_session(user_id, persistent=False)

        # Verificar que el hilo se creó exitosamente antes de continuar
        if thread_id:
            # Simular una conversación con el asistente
            # Mostrar el ID del usuario que está conversando
            print(f"\n👤 Usuario: {user_id}")

            # Primera interacción: Saludo inicial
            pregunta1 = "Hola, ¿cómo estás? Soy un usuario de prueba."
            # Mostrar la pregunta que se va a enviar
            print(f"\n📝 Pregunta: {pregunta1}")
            # Enviar el mensaje al asistente y recibir la respuesta
            response = assistant.send_message(thread_id, pregunta1)
            # Si se recibió una respuesta válida, mostrarla
            if response:
                print(f"🤖 Asistente: {response}\n")

            # Segunda interacción: Consulta sobre Azure AI
            pregunta2 = "¿Puedes explicarme qué es Azure AI?"
            # Mostrar la segunda pregunta
            print(f"\n📝 Pregunta: {pregunta2}")
            # Enviar la segunda pregunta y obtener respuesta
            response = assistant.send_message(thread_id, pregunta2)
            # Mostrar la respuesta si se recibió correctamente
            if response:
                print(f"🤖 Asistente: {response}\n")

    finally:
        # El bloque finally garantiza que esta limpieza se ejecute incluso si hay errores
        # Verificar si hay un hilo creado y si la limpieza automática está habilitada
        if thread_id and assistant.auto_cleanup:
            # Eliminar el hilo temporal del servicio de Azure
            assistant.cleanup_thread(thread_id, user_id)
            # Confirmar que la limpieza se completó
            print("✅ Sesión temporal limpiada automáticamente")


def demo_conversacion_persistente():
    """Demo: Conversación persistente (mantiene el hilo)"""
    # Imprimir separador visual
    print("\n" + "="*60)
    # Mostrar título de la demostración 2
    print("DEMO 2: Conversación Persistente (con memoria)")
    print("="*60)

    # Crear una instancia del asistente de producción
    assistant = ProductionAssistant()
    # Definir un ID de usuario para esta demostración
    user_id = "usuario_123"

    # Simular la primera sesión del usuario
    print("\n📍 Primera sesión del usuario:")
    # Crear sesión con persistent=True para que se guarde en el diccionario
    # Esta sesión se podrá recuperar más tarde con el mismo user_id
    thread_id = assistant.create_session(user_id, persistent=True)

    # Verificar que la sesión se creó correctamente
    if thread_id:
        # Primera pregunta: el usuario se presenta
        pregunta1 = "¿Qué tipo de membrana es Sikalastic-560 y para qué se utiliza?"
        # Mostrar la pregunta que se enviará
        print(f"\n📝 Pregunta: {pregunta1}")
        # Enviar el mensaje al asistente
        response = assistant.send_message(thread_id, pregunta1)
        # Mostrar la respuesta del asistente si se recibió
        if response:
            print(f"🤖 Asistente: {response}\n")

    # Simular que el usuario cierra la aplicación y vuelve más tarde
    print("\n📍 El usuario vuelve (misma sesión):")
    # Al llamar create_session con persistent=True y el mismo user_id,
    # se recuperará el hilo existente en lugar de crear uno nuevo
    thread_id = assistant.create_session(user_id, persistent=True)  # Recupera el mismo hilo

    # Verificar que se recuperó el hilo correctamente
    if thread_id:
        # Segunda pregunta: verificar si el asistente recuerda la información previa
        # Esto demostrará que el historial se mantiene en el hilo persistente
        pregunta2 = "¿como se llama la membrana?"
        # Mostrar la pregunta
        print(f"\n📝 Pregunta: {pregunta2}")
        # Enviar la pregunta al asistente
        response = assistant.send_message(thread_id, pregunta2)
        # Mostrar la respuesta (debería recordar que se llama Juan y es desarrollador)
        if response:
            print(f"🤖 Asistente: {response}\n")

    # Obtener y mostrar estadísticas del sistema
    stats = assistant.get_stats()
    # Mostrar encabezado de estadísticas
    print("\n📊 Estadísticas:")
    # Formatear las estadísticas como JSON con indentación de 2 espacios
    print(json.dumps(stats, indent=2))

    # Preguntar al usuario si desea eliminar el hilo persistente
    # Esto es opcional ya que los hilos persistentes normalmente se mantienen
    if thread_id and input("\n¿Deseas limpiar este hilo persistente? (s/n): ").lower() == 's':
        # Si el usuario confirma, eliminar el hilo
        assistant.cleanup_thread(thread_id, user_id)


def main():
    """Función principal con menú interactivo"""
    # Mostrar banner de bienvenida centrado con caracteres '='
    print("\n" + "🚀 SISTEMA DE ASISTENTE EN PRODUCCIÓN 🚀".center(60, "="))
    # Mostrar descripción del demo
    print("\nEste demo muestra cómo usar un agente reutilizable en producción")
    # Mostrar el ID del agente configurado o "No configurado" si no existe
    print("Usando el agente: " + os.getenv("AZURE_AGENT_ID", "No configurado"))

    # Bucle infinito para el menú interactivo
    # El bucle solo terminará cuando el usuario seleccione la opción de salir
    while True:
        # Mostrar separador visual del menú
        print("\n" + "="*60)
        # Título del menú
        print("MENÚ PRINCIPAL")
        print("="*60)
        # Opción 1: Ejecutar demo de conversación temporal
        print("1. Demo conversación temporal (se elimina al finalizar)")
        # Opción 2: Ejecutar demo de conversación persistente
        print("2. Demo conversación persistente (mantiene historial)")
        # Opción 3: Modo interactivo personalizado
        print("3. Conversación interactiva personalizada")
        # Opción 4: Mostrar configuración del sistema
        print("4. Ver configuración actual")
        # Opción 5: Salir del programa
        print("5. Salir")

        # Solicitar al usuario que seleccione una opción
        opcion = input("\nSelecciona una opción (1-5): ")

        # Evaluar la opción seleccionada
        # Opción 1: Ejecutar demostración de conversación temporal
        if opcion == "1":
            demo_conversacion_temporal()

        # Opción 2: Ejecutar demostración de conversación persistente
        elif opcion == "2":
            demo_conversacion_persistente()
        
        # Opción 3: Modo de conversación interactiva personalizada
        elif opcion == "3":
            # Mostrar separador visual
            print("\n" + "="*60)
            # Título de la sección de conversación interactiva
            print("CONVERSACIÓN INTERACTIVA")
            print("="*60)

            # Crear una nueva instancia del asistente
            assistant = ProductionAssistant()
            # Solicitar al usuario que ingrese su ID de usuario
            user_id = input("Ingresa tu ID de usuario: ")
            # Preguntar si desea mantener el historial (conversación persistente)
            # La respuesta 's' se convierte en True, cualquier otra en False
            persistente = input("¿Mantener historial? (s/n): ").lower() == 's'

            # Crear o recuperar una sesión según la preferencia de persistencia
            thread_id = assistant.create_session(user_id, persistent=persistente)

            # Verificar que la sesión se creó exitosamente
            if thread_id:
                # Informar que la conversación está lista
                print("\n💬 Conversación iniciada (escribe 'salir' para terminar)")
                # Mostrar separador visual
                print("-" * 40)

                # Bucle infinito para la conversación interactiva
                # Solo termina cuando el usuario escribe 'salir'
                while True:
                    # Solicitar mensaje del usuario
                    mensaje = input("\n👤 Tú: ")
                    # Verificar si el usuario quiere terminar la conversación
                    if mensaje.lower() == 'salir':
                        # Salir del bucle de conversación
                        break

                    # Enviar el mensaje al asistente y obtener la respuesta
                    respuesta = assistant.send_message(thread_id, mensaje)
                    # Si se recibió una respuesta válida, mostrarla
                    if respuesta:
                        print(f"\n🤖 Asistente: {respuesta}")

                # Al finalizar la conversación, determinar si limpiar el hilo
                # Solo limpiar si NO es persistente Y la limpieza automática está habilitada
                if not persistente and assistant.auto_cleanup:
                    # Eliminar el hilo temporal
                    assistant.cleanup_thread(thread_id, user_id)
                    # Confirmar que se eliminó
                    print("\n✅ Conversación temporal eliminada")
                else:
                    # Si es persistente, informar que se guardó y mostrar el ID del hilo
                    # El usuario puede usar este ID para referencia futura
                    print(f"\n💾 Conversación guardada. Thread ID: {thread_id}")
        
        # Opción 4: Mostrar la configuración actual del sistema
        elif opcion == "4":
            # Mostrar separador visual
            print("\n" + "="*60)
            # Título de la sección de configuración
            print("CONFIGURACIÓN ACTUAL")
            print("="*60)
            # Mostrar la cadena de conexión (solo primeros 50 caracteres por seguridad)
            # Se trunca para evitar exponer toda la cadena de conexión en pantalla
            print(f"PROJECT_CONNECTION: {os.getenv('PROJECT_CONNECTION_STRING')[:50]}...")
            # Mostrar el nombre del modelo de despliegue configurado
            print(f"MODEL_DEPLOYMENT_NAME: {os.getenv('MODEL_DEPLOYMENT_NAME')}")
            # Mostrar el ID del agente de Azure configurado
            print(f"AZURE_AGENT_ID: {os.getenv('AZURE_AGENT_ID')}")
            # Mostrar el número de días de retención de hilos configurado
            print(f"THREAD_RETENTION_DAYS: {os.getenv('THREAD_RETENTION_DAYS')}")
            # Mostrar el límite máximo de hilos por usuario
            print(f"MAX_THREADS_PER_USER: {os.getenv('MAX_THREADS_PER_USER')}")
            # Mostrar si la limpieza automática está habilitada o deshabilitada
            print(f"AUTO_CLEANUP_ENABLED: {os.getenv('AUTO_CLEANUP_ENABLED')}")

        # Opción 5: Salir del programa
        elif opcion == "5":
            # Mostrar mensaje de despedida
            print("\n👋 ¡Hasta luego!")
            # Romper el bucle while True para terminar el programa
            break

        # Si el usuario ingresa una opción que no está en el menú (no es 1-5)
        else:
            # Mostrar advertencia de opción inválida
            print("⚠️ Opción no válida")


# Verificar si este script se está ejecutando directamente (no importado como módulo)
# __name__ es "__main__" solo cuando el script se ejecuta directamente
if __name__ == "__main__":
    # Llamar a la función main para iniciar el programa
    # Esto ejecuta el menú interactivo principal
    main()