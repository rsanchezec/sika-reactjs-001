# Guía de Despliegue a Azure Cloud ☁️

Documentación completa para desplegar SIKA AI Assistant en Azure utilizando servicios cloud nativos.

---

## 📑 Tabla de Contenidos

1. [Opción Recomendada: Azure Container Apps](#-opción-recomendada-azure-container-apps)
2. [Arquitectura Propuesta](#-arquitectura-propuesta)
3. [Configuración de Dockerfiles](#-configuración-de-dockerfiles)
4. [Pasos de Implementación](#-pasos-de-implementación)
5. [Alternativas de Despliegue](#-alternativas-de-despliegue)
6. [Estimación de Costos](#-estimación-de-costos)
7. [Configuración de Variables de Entorno](#-configuración-de-variables-de-entorno)
8. [Monitoreo y Troubleshooting](#-monitoreo-y-troubleshooting)

---

## 🏆 Opción Recomendada: Azure Container Apps

### ✅ Por qué Azure Container Apps es la mejor opción

1. **Soporte nativo para WebSockets** de larga duración
2. **Auto-scaling** basado en tráfico (HTTP y WebSocket)
3. **Serverless** - Solo pagas por uso real
4. **Múltiples contenedores** - Un container por servicio
5. **Integración directa** con Azure AI (ya estás en el ecosistema)
6. **HTTPS automático** con certificados gestionados
7. **Escala a cero** cuando no hay usuarios activos
8. **Más económico** que App Service para aplicaciones con WebSockets
9. **Zero-downtime deployments** - Actualizaciones sin interrupciones
10. **Logs y monitoreo integrados** con Azure Monitor

### ⚡ Casos de Uso Ideales

- ✅ Aplicaciones con WebSockets persistentes (como SIKA)
- ✅ Arquitecturas de microservicios
- ✅ Cargas de trabajo variables/intermitentes
- ✅ Aplicaciones que necesitan escalar rápidamente
- ✅ Equipos que ya usan contenedores Docker

---

## 🏗️ Arquitectura Propuesta

### Diagrama de Arquitectura Cloud

```
┌─────────────────────────────────────────────────────────────────┐
│                   Azure Container Apps Environment              │
│                                                                  │
│  ┌────────────────────┐  ┌────────────────────┐                │
│  │   Frontend         │  │  Backend Texto     │                │
│  │   Container App    │  │  Container App     │                │
│  │   ┌──────────┐     │  │  ┌──────────┐      │                │
│  │   │  React   │     │  │  │ FastAPI  │      │                │
│  │   │  + Vite  │     │  │  │   +      │      │                │
│  │   │  + Nginx │     │  │  │WebSocket │      │                │
│  │   └──────────┘     │  │  └──────────┘      │                │
│  │   Port: 80         │  │  Port: 8000        │                │
│  │   Ingress: External│  │  Ingress: External │                │
│  └────────────────────┘  └────────────────────┘                │
│                                                                  │
│         ┌────────────────────┐                                  │
│         │  Backend Voz       │                                  │
│         │  Container App     │                                  │
│         │  ┌──────────┐      │                                  │
│         │  │ FastAPI  │      │                                  │
│         │  │   +      │      │                                  │
│         │  │WebSocket │      │                                  │
│         │  │+ Voice   │      │                                  │
│         │  └──────────┘      │                                  │
│         │  Port: 8001        │                                  │
│         │  Ingress: External │                                  │
│         └────────────────────┘                                  │
│                                                                  │
└──────────────────────┬──────────────────────────────────────────┘
                       │
         ┌─────────────┴─────────────┐
         │                           │
         ▼                           ▼
┌──────────────────┐        ┌──────────────────┐
│   Azure AI       │        │ Azure Voice Live │
│   Agent Service  │        │ API              │
│                  │        │                  │
│ AZURE_AGENT_ID ──┼────────┤ SAME AGENT_ID    │
│ (Shared Context) │        │ (Coherencia)     │
└──────────────────┘        └──────────────────┘
         │
         ▼
┌──────────────────┐
│ Azure Container  │
│ Registry (ACR)   │
│ - Docker Images  │
└──────────────────┘
```

### Componentes de la Arquitectura

| Componente | Servicio Azure | Propósito | Escalado |
|------------|----------------|-----------|----------|
| Frontend | Container App | Servir React SPA | 1-10 réplicas |
| Backend Texto | Container App | WebSocket + Azure AI | 1-15 réplicas |
| Backend Voz | Container App | WebSocket + Voice Live | 1-15 réplicas |
| Container Registry | ACR (Azure Container Registry) | Almacenar imágenes Docker | N/A |
| Secrets | Container Apps Secrets | Variables de entorno sensibles | N/A |

---

## 🐳 Configuración de Dockerfiles

### 1. Frontend Dockerfile

**Ubicación:** `frontend/Dockerfile`

```dockerfile
# ===== BUILD STAGE =====
FROM node:18-alpine AS build

# Establecer directorio de trabajo
WORKDIR /app

# Copiar archivos de dependencias
COPY package*.json ./

# Instalar dependencias
RUN npm ci --only=production

# Copiar código fuente
COPY . .

# Copiar archivo de producción como .env
# Vite leerá automáticamente .env.production durante npm run build
COPY .env.production .env.production

# Build de producción
# Vite incluirá las variables VITE_* en el bundle
RUN npm run build

# ===== PRODUCTION STAGE =====
FROM nginx:alpine

# Copiar build de React
COPY --from=build /app/dist /usr/share/nginx/html

# Copiar configuración de Nginx
COPY nginx.conf /etc/nginx/conf.d/default.conf

# Exponer puerto
EXPOSE 80

# Healthcheck
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
  CMD wget --quiet --tries=1 --spider http://localhost/ || exit 1

# Comando de inicio
CMD ["nginx", "-g", "daemon off;"]
```

### 2. Backend Texto Dockerfile

**Ubicación:** `backend/Dockerfile.text`

```dockerfile
# Usar Python 3.11 slim para imagen más ligera
FROM python:3.11-slim

# Metadata
LABEL maintainer="SIKA Team"
LABEL description="SIKA AI Assistant - Backend Texto (WebSocket + Azure AI)"

# Establecer directorio de trabajo
WORKDIR /app

# Instalar dependencias del sistema
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copiar requirements
COPY requirements.txt .

# Instalar dependencias de Python
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Copiar código fuente
COPY assistant_websocket.py .
COPY call_agent.py .

# Crear usuario no-root para seguridad
RUN useradd -m -u 1000 appuser && chown -R appuser:appuser /app
USER appuser

# Exponer puerto
EXPOSE 8000

# Healthcheck
HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')" || exit 1

# Comando de inicio
CMD ["uvicorn", "assistant_websocket:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
```

### 3. Backend Voz Dockerfile

**Ubicación:** `backend/Dockerfile.voice`

```dockerfile
# Usar Python 3.11 slim
FROM python:3.11-slim

# Metadata
LABEL maintainer="SIKA Team"
LABEL description="SIKA AI Assistant - Backend Voz (WebSocket + Azure Voice Live)"

# Establecer directorio de trabajo
WORKDIR /app

# Instalar dependencias del sistema
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copiar requirements
COPY requirements.txt .

# Instalar dependencias de Python
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Copiar código fuente
COPY voice_websocket.py .
COPY voice_manager.py .

# Crear usuario no-root
RUN useradd -m -u 1000 appuser && chown -R appuser:appuser /app
USER appuser

# Exponer puerto
EXPOSE 8001

# Healthcheck
HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8001/health')" || exit 1

# Comando de inicio
CMD ["uvicorn", "voice_websocket:app", "--host", "0.0.0.0", "--port", "8001", "--workers", "1"]
```

### 4. Nginx Configuration

**Ubicación:** `frontend/nginx.conf`

```nginx
server {
    listen 80;
    server_name _;
    root /usr/share/nginx/html;
    index index.html;

    # Compresión GZIP
    gzip on;
    gzip_vary on;
    gzip_min_length 1024;
    gzip_types text/plain text/css text/xml text/javascript
               application/x-javascript application/xml+rss
               application/javascript application/json;

    # SPA fallback - todas las rutas van a index.html
    location / {
        try_files $uri $uri/ /index.html;
        add_header Cache-Control "no-cache, no-store, must-revalidate";
    }

    # Cache para assets estáticos
    location ~* \.(js|css|png|jpg|jpeg|gif|ico|svg|woff|woff2|ttf|eot)$ {
        expires 1y;
        add_header Cache-Control "public, immutable";
    }

    # Proxy para WebSocket de texto
    location /ws/chat {
        # URL del backend texto en Container Apps
        proxy_pass http://backend-text:8000;

        # Headers para WebSocket
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "Upgrade";
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;

        # Timeouts para WebSocket persistente
        proxy_connect_timeout 7d;
        proxy_send_timeout 7d;
        proxy_read_timeout 7d;
    }

    # Proxy para WebSocket de voz
    location /ws/voice {
        # URL del backend voz en Container Apps
        proxy_pass http://backend-voice:8001;

        # Headers para WebSocket
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "Upgrade";
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;

        # Timeouts para WebSocket persistente
        proxy_connect_timeout 7d;
        proxy_send_timeout 7d;
        proxy_read_timeout 7d;
    }

    # Healthcheck endpoint
    location /health {
        access_log off;
        return 200 "healthy\n";
        add_header Content-Type text/plain;
    }
}
```

### 5. Docker Compose (para pruebas locales)

**Ubicación:** `docker-compose.yml`

```yaml
version: '3.8'

services:
  backend-text:
    build:
      context: ./backend
      dockerfile: Dockerfile.text
    ports:
      - "8000:8000"
    environment:
      - PROJECT_CONNECTION_STRING=${PROJECT_CONNECTION_STRING}
      - AZURE_AGENT_ID=${AZURE_AGENT_ID}
      - MODEL_DEPLOYMENT_NAME=${MODEL_DEPLOYMENT_NAME}
      - THREAD_RETENTION_DAYS=${THREAD_RETENTION_DAYS:-30}
      - MAX_THREADS_PER_USER=${MAX_THREADS_PER_USER:-5}
      - AUTO_CLEANUP_ENABLED=${AUTO_CLEANUP_ENABLED:-true}
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 30s
      timeout: 3s
      retries: 3
    networks:
      - sika-network

  backend-voice:
    build:
      context: ./backend
      dockerfile: Dockerfile.voice
    ports:
      - "8001:8001"
    environment:
      - AZURE_AGENT_ID=${AZURE_AGENT_ID}
      - AZURE_VOICELIVE_ENDPOINT=${AZURE_VOICELIVE_ENDPOINT}
      - AI_FOUNDRY_AGENT_CONNECTION_STRING=${AI_FOUNDRY_AGENT_CONNECTION_STRING}
      - AZURE_VOICELIVE_API_VERSION=${AZURE_VOICELIVE_API_VERSION:-2025-10-01}
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8001/health"]
      interval: 30s
      timeout: 3s
      retries: 3
    networks:
      - sika-network

  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile
    ports:
      - "80:80"
    depends_on:
      - backend-text
      - backend-voice
    healthcheck:
      test: ["CMD", "wget", "--quiet", "--tries=1", "--spider", "http://localhost/"]
      interval: 30s
      timeout: 3s
      retries: 3
    networks:
      - sika-network

networks:
  sika-network:
    driver: bridge
```

---

## 🔐 Autenticación en Azure

### Opción 1: Service Principal (RECOMENDADO para Producción)

Un **Service Principal** es una identidad de aplicación en Microsoft Entra ID (Azure AD) que permite autenticación automatizada sin intervención humana.

#### ✅ Por qué usar Service Principal

| Característica | `az login` | Service Principal |
|----------------|-----------|-------------------|
| **Producción** | ❌ No apto | ✅ Ideal |
| **CI/CD** | ❌ No funciona | ✅ Funciona |
| **Contenedores** | ❌ No funciona | ✅ Funciona |
| **Seguridad** | ⚠️ Cuenta personal | ✅ Credenciales rotables |
| **Auditoría** | ⚠️ Usuario individual | ✅ Identidad de aplicación |
| **Automatización** | ❌ Requiere interacción | ✅ Totalmente automatizado |

#### Crear Service Principal

```bash
# Crear Service Principal para SIKA
az ad sp create-for-rbac \
  --name "sika-prod-sp" \
  --role "Contributor" \
  --scopes /subscriptions/YOUR_SUBSCRIPTION_ID/resourceGroups/sika-prod-rg

# Output (GUARDAR ESTOS VALORES):
{
  "appId": "xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx",          # ← AZURE_CLIENT_ID
  "displayName": "sika-prod-sp",
  "password": "xxxxx~xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx",  # ← AZURE_CLIENT_SECRET
  "tenant": "xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx"          # ← AZURE_TENANT_ID
}
```

#### Asignar Permisos Necesarios

```bash
# Variables del Service Principal (reemplazar con tus valores)
CLIENT_ID="xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx"
SUBSCRIPTION_ID="xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx"

# Rol para Azure AI Services
az role assignment create \
  --assignee $CLIENT_ID \
  --role "Cognitive Services User" \
  --scope /subscriptions/$SUBSCRIPTION_ID/resourceGroups/sika-hub-projects

# Rol para Azure AI Developer
az role assignment create \
  --assignee $CLIENT_ID \
  --role "Azure AI Developer" \
  --scope /subscriptions/$SUBSCRIPTION_ID/resourceGroups/sika-hub-projects

# Verificar roles asignados
az role assignment list --assignee $CLIENT_ID --output table
```

#### Configurar Variables de Entorno

**`backend/.env`** - Agregar credenciales del Service Principal:
```bash
# ===== AZURE AUTHENTICATION (Service Principal) =====
AZURE_TENANT_ID=xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
AZURE_CLIENT_ID=xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
AZURE_CLIENT_SECRET=xxxxx~xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx

# ===== AZURE AI AGENT =====
PROJECT_CONNECTION_STRING="eastus.api.azureml.ms;YOUR_PROJECT_ID;YOUR_HUB;YOUR_PROJECT_NAME"
AZURE_AGENT_ID="asst_XXXXXXXXXXXXXXXXXXXX"
MODEL_DEPLOYMENT_NAME="gpt-4o"

# ... resto de variables
```

#### Cómo Funciona

El código de SIKA ya usa `DefaultAzureCredential()` que automáticamente detecta:

```python
# call_agent.py - línea 84
def _get_client(self):
    return AIProjectClient.from_connection_string(
        credential=DefaultAzureCredential(),  # ← Busca credenciales automáticamente
        conn_str=self.connection_string
    )
```

**Orden de búsqueda de `DefaultAzureCredential()`:**
1. **Variables de entorno** (Service Principal) ⭐ ← Esto usarás
2. Managed Identity (Azure resources)
3. Azure CLI (`az login`)
4. Visual Studio Code
5. Azure PowerShell

### Opción 2: az login (Solo Desarrollo Local)

```bash
# Login interactivo (solo para pruebas locales)
az login

# Seleccionar suscripción
az account set --subscription "YOUR_SUBSCRIPTION_NAME"
```

**⚠️ NO usar `az login` en producción o CI/CD**

---

## 🚀 Pasos de Implementación

### Prerrequisitos

**IMPORTANTE:** Estas herramientas se instalan en **TU MÁQUINA LOCAL**, NO en los contenedores Docker. Son herramientas de administración y despliegue.

1. **Azure CLI** instalado en tu máquina local
   ```bash
   # Windows
   winget install -e --id Microsoft.AzureCLI

   # macOS
   brew install azure-cli

   # Linux
   curl -sL https://aka.ms/InstallAzureCLI | sudo bash

   # Verificar instalación
   az --version

   # Login a Azure (solo para setup inicial)
   az login
   ```

2. **Docker** instalado localmente (para pruebas y build)
   ```bash
   # Descargar de: https://www.docker.com/products/docker-desktop/

   # Verificar instalación
   docker --version
   ```

3. **Service Principal** configurado (ver sección anterior)

4. **Credenciales de Azure AI** configuradas

**Nota:** Los contenedores Docker solo contienen tu aplicación (React, FastAPI). Azure CLI y Docker son herramientas que usas para crear y desplegar esos contenedores, no se incluyen dentro de ellos.

### Paso 1: Configurar Variables

```bash
# Variables de configuración
RESOURCE_GROUP="sika-prod-rg"
LOCATION="eastus"  # o "westeurope", "southcentralus", etc.
CONTAINERAPPS_ENVIRONMENT="sika-prod-env"
ACR_NAME="sikaacr$(openssl rand -hex 3)"  # Nombre único

# Mostrar configuración
echo "Resource Group: $RESOURCE_GROUP"
echo "Location: $LOCATION"
echo "Environment: $CONTAINERAPPS_ENVIRONMENT"
echo "ACR Name: $ACR_NAME"
```

### Paso 2: Crear Resource Group

```bash
# Crear grupo de recursos
az group create \
  --name $RESOURCE_GROUP \
  --location $LOCATION

# Verificar creación
az group show --name $RESOURCE_GROUP --output table
```

### Paso 3: Crear Container Apps Environment

```bash
# Crear environment para Container Apps
az containerapp env create \
  --name $CONTAINERAPPS_ENVIRONMENT \
  --resource-group $RESOURCE_GROUP \
  --location $LOCATION

# Verificar creación
az containerapp env show \
  --name $CONTAINERAPPS_ENVIRONMENT \
  --resource-group $RESOURCE_GROUP \
  --output table
```

### Paso 4: Crear Azure Container Registry

```bash
# Crear Container Registry
az acr create \
  --resource-group $RESOURCE_GROUP \
  --name $ACR_NAME \
  --sku Basic \
  --admin-enabled true

# Obtener credenciales de ACR
ACR_USERNAME=$(az acr credential show --name $ACR_NAME --query username --output tsv)
ACR_PASSWORD=$(az acr credential show --name $ACR_NAME --query passwords[0].value --output tsv)

echo "ACR Username: $ACR_USERNAME"
echo "ACR Password: $ACR_PASSWORD"
```

### Paso 5: Build y Push de Imágenes Docker

```bash
# Build y push Frontend
az acr build \
  --registry $ACR_NAME \
  --image sika-frontend:latest \
  --file frontend/Dockerfile \
  ./frontend

# Build y push Backend Texto
az acr build \
  --registry $ACR_NAME \
  --image sika-backend-text:latest \
  --file backend/Dockerfile.text \
  ./backend

# Build y push Backend Voz
az acr build \
  --registry $ACR_NAME \
  --image sika-backend-voice:latest \
  --file backend/Dockerfile.voice \
  ./backend

# Listar imágenes
az acr repository list --name $ACR_NAME --output table
```

### Paso 6: Crear Container App - Backend Texto

```bash
# Variables del Service Principal (reemplazar con tus valores reales)
TENANT_ID="xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx"
CLIENT_ID="xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx"
CLIENT_SECRET="xxxxx~xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"

# Crear Container App con Service Principal
az containerapp create \
  --name backend-text \
  --resource-group $RESOURCE_GROUP \
  --environment $CONTAINERAPPS_ENVIRONMENT \
  --image $ACR_NAME.azurecr.io/sika-backend-text:latest \
  --target-port 8000 \
  --ingress external \
  --min-replicas 1 \
  --max-replicas 10 \
  --cpu 0.5 \
  --memory 1.0Gi \
  --registry-server $ACR_NAME.azurecr.io \
  --registry-username $ACR_USERNAME \
  --registry-password $ACR_PASSWORD \
  --secrets \
    tenant-id="$TENANT_ID" \
    client-id="$CLIENT_ID" \
    client-secret="$CLIENT_SECRET" \
    project-conn="YOUR_PROJECT_CONNECTION_STRING" \
    agent-id="YOUR_AZURE_AGENT_ID" \
  --env-vars \
    AZURE_TENANT_ID=secretref:tenant-id \
    AZURE_CLIENT_ID=secretref:client-id \
    AZURE_CLIENT_SECRET=secretref:client-secret \
    PROJECT_CONNECTION_STRING=secretref:project-conn \
    AZURE_AGENT_ID=secretref:agent-id \
    MODEL_DEPLOYMENT_NAME="gpt-4o" \
    THREAD_RETENTION_DAYS="30" \
    MAX_THREADS_PER_USER="5" \
    AUTO_CLEANUP_ENABLED="true"

# Obtener URL del backend texto
BACKEND_TEXT_URL=$(az containerapp show \
  --name backend-text \
  --resource-group $RESOURCE_GROUP \
  --query properties.configuration.ingress.fqdn \
  --output tsv)

echo "Backend Texto URL: https://$BACKEND_TEXT_URL"
```

### Paso 7: Crear Container App - Backend Voz

```bash
# Usar las mismas variables del Service Principal
az containerapp create \
  --name backend-voice \
  --resource-group $RESOURCE_GROUP \
  --environment $CONTAINERAPPS_ENVIRONMENT \
  --image $ACR_NAME.azurecr.io/sika-backend-voice:latest \
  --target-port 8001 \
  --ingress external \
  --min-replicas 1 \
  --max-replicas 15 \
  --cpu 0.5 \
  --memory 1.0Gi \
  --registry-server $ACR_NAME.azurecr.io \
  --registry-username $ACR_USERNAME \
  --registry-password $ACR_PASSWORD \
  --secrets \
    tenant-id="$TENANT_ID" \
    client-id="$CLIENT_ID" \
    client-secret="$CLIENT_SECRET" \
    agent-id="YOUR_AZURE_AGENT_ID" \
    voicelive-endpoint="https://YOUR-ENDPOINT.cognitiveservices.azure.com/" \
    agent-conn="YOUR_AGENT_CONNECTION_STRING" \
  --env-vars \
    AZURE_TENANT_ID=secretref:tenant-id \
    AZURE_CLIENT_ID=secretref:client-id \
    AZURE_CLIENT_SECRET=secretref:client-secret \
    AZURE_AGENT_ID=secretref:agent-id \
    AZURE_VOICELIVE_ENDPOINT=secretref:voicelive-endpoint \
    AI_FOUNDRY_AGENT_CONNECTION_STRING=secretref:agent-conn \
    AZURE_VOICELIVE_API_VERSION="2025-10-01"

# Obtener URL del backend voz
BACKEND_VOICE_URL=$(az containerapp show \
  --name backend-voice \
  --resource-group $RESOURCE_GROUP \
  --query properties.configuration.ingress.fqdn \
  --output tsv)

echo "Backend Voz URL: https://$BACKEND_VOICE_URL"
```

### Paso 8: Configurar URLs Dinámicas del Frontend

Después de desplegar los backends, necesitas actualizar las URLs en el frontend.

#### 8.1. Obtener URLs de los Backends

```bash
# Obtener URL del backend texto
BACKEND_TEXT_URL=$(az containerapp show \
  --name backend-text \
  --resource-group $RESOURCE_GROUP \
  --query properties.configuration.ingress.fqdn \
  --output tsv)

# Obtener URL del backend voz
BACKEND_VOICE_URL=$(az containerapp show \
  --name backend-voice \
  --resource-group $RESOURCE_GROUP \
  --query properties.configuration.ingress.fqdn \
  --output tsv)

# Mostrar URLs
echo "📍 URL Backend Texto: https://$BACKEND_TEXT_URL"
echo "📍 URL Backend Voz: https://$BACKEND_VOICE_URL"
```

#### 8.2. Actualizar archivo de producción

**Editar `frontend/.env.production`** con las URLs reales:

```bash
# ===== PRODUCCIÓN - AZURE CLOUD =====
# URLs reales obtenidas de Azure Container Apps

# Backend de Texto (WebSocket seguro con wss://)
VITE_WS_TEXT_URL=wss://backend-text.YOUR-REGION.azurecontainerapps.io/ws/chat

# Backend de Voz (WebSocket seguro con wss://)
VITE_WS_VOICE_URL=wss://backend-voice.YOUR-REGION.azurecontainerapps.io/ws/voice
```

**Ejemplo con URLs reales:**
```bash
# Si tus Container Apps están en eastus, las URLs serían:
VITE_WS_TEXT_URL=wss://backend-text.eastus.azurecontainerapps.io/ws/chat
VITE_WS_VOICE_URL=wss://backend-voice.eastus.azurecontainerapps.io/ws/voice
```

**⚠️ IMPORTANTE:**
- Usar **`wss://`** (WebSocket Secure) en producción, NO `ws://`
- Azure Container Apps proporciona SSL/TLS automáticamente
- Las URLs siguen el formato: `NOMBRE.REGION.azurecontainerapps.io`

### Paso 9: Crear Container App - Frontend

```bash
# Rebuild frontend con URLs de producción
az acr build \
  --registry $ACR_NAME \
  --image sika-frontend:latest \
  --file frontend/Dockerfile \
  ./frontend

# Crear Container App para Frontend
az containerapp create \
  --name frontend \
  --resource-group $RESOURCE_GROUP \
  --environment $CONTAINERAPPS_ENVIRONMENT \
  --image $ACR_NAME.azurecr.io/sika-frontend:latest \
  --target-port 80 \
  --ingress external \
  --min-replicas 1 \
  --max-replicas 5 \
  --cpu 0.25 \
  --memory 0.5Gi \
  --registry-server $ACR_NAME.azurecr.io \
  --registry-username $ACR_USERNAME \
  --registry-password $ACR_PASSWORD

# Obtener URL del frontend
FRONTEND_URL=$(az containerapp show \
  --name frontend \
  --resource-group $RESOURCE_GROUP \
  --query properties.configuration.ingress.fqdn \
  --output tsv)

echo "🎉 SIKA AI Assistant desplegado exitosamente!"
echo "Frontend URL: https://$FRONTEND_URL"
```

### Paso 10: Verificar Despliegue

```bash
# Verificar estado de todos los Container Apps
az containerapp list \
  --resource-group $RESOURCE_GROUP \
  --output table

# Verificar logs del backend texto
az containerapp logs show \
  --name backend-text \
  --resource-group $RESOURCE_GROUP \
  --tail 50

# Verificar logs del backend voz
az containerapp logs show \
  --name backend-voice \
  --resource-group $RESOURCE_GROUP \
  --tail 50

# Health check
curl https://$BACKEND_TEXT_URL/health
curl https://$BACKEND_VOICE_URL/health
curl https://$FRONTEND_URL/health
```

---

## 🔄 Alternativas de Despliegue

### Opción 2: Azure Static Web Apps + Container Apps

**Arquitectura:**
```
┌─────────────────────────────┐
│  Azure Static Web Apps      │  ← Frontend (CDN global)
│  - React Build              │
│  - GitHub Actions CI/CD     │
│  - SSL automático           │
└──────────────┬──────────────┘
               │
       ┌───────┴────────┐
       ▼                ▼
┌──────────────┐  ┌──────────────┐
│ Container App│  │ Container App│
│ (Texto)      │  │ (Voz)        │
└──────────────┘  └──────────────┘
```

**Ventajas:**
- ✅ CDN global para frontend (ultra rápido)
- ✅ CI/CD integrado con GitHub
- ✅ SSL gratuito
- ✅ Costos más bajos para frontend

**Pasos:**
1. Crear Static Web App desde GitHub
2. Configurar build de React
3. Backends siguen en Container Apps
4. Configurar CORS en backends

### Opción 3: Azure App Service (Plan B1 o superior)

**Cuándo usarla:**
- Quieres simplicidad sobre flexibilidad
- Tienes experiencia previa con App Service
- No necesitas escalar a cero

**Ventajas:**
- ⭐ Configuración más simple
- ⭐ Ideal para monolitos
- ⭐ Debugging integrado

**Desventajas:**
- ❌ No escala a cero (siempre corriendo)
- ❌ Más costoso (~$55/mes mínimo)
- ❌ Menos flexible para microservicios

### Opción 4: Azure Kubernetes Service (AKS)

**Cuándo usarla:**
- Equipos con experiencia en Kubernetes
- Necesitas control total sobre orquestación
- Aplicación muy grande con muchos servicios

**NO recomendado** para SIKA porque:
- ❌ Complejidad innecesaria
- ❌ Costo más alto
- ❌ Requiere expertise en K8s

---

## 💰 Estimación de Costos

### Azure Container Apps (Recomendado)

| Componente | Especificaciones | Costo Estimado/Mes |
|------------|------------------|---------------------|
| **Frontend** | 0.25 vCPU, 0.5GB RAM, 1-5 réplicas | ~$10-15 |
| **Backend Texto** | 0.5 vCPU, 1GB RAM, 1-10 réplicas | ~$15-25 |
| **Backend Voz** | 0.5 vCPU, 1GB RAM, 1-15 réplicas | ~$15-30 |
| **Container Registry** | Basic SKU | $5 |
| **Egress** | Transferencia de datos | ~$5-10 |
| **Total** | | **~$50-85/mes** |

**Notas sobre costos:**
- Los costos varían según el uso real (escala automática)
- En horas de bajo tráfico, escala a réplicas mínimas
- Puedes reducir costos configurando min-replicas=0 (escala a cero)

### Comparación con Alternativas

| Servicio | Configuración | Costo/Mes |
|----------|---------------|-----------|
| **Container Apps** | 3 apps, auto-scale | $50-85 |
| **Static Web Apps + Container Apps** | Frontend CDN + 2 backends | $45-70 |
| **App Service** | Plan B1 (shared) | $55+ |
| **App Service** | Plan S1 (dedicado) | $70+ |
| **AKS** | 2 nodos B2s | $150+ |

### Optimización de Costos

**Estrategias para reducir costos:**

1. **Escala a cero** en entornos de desarrollo:
   ```bash
   az containerapp update \
     --name backend-text \
     --resource-group $RESOURCE_GROUP \
     --min-replicas 0
   ```

2. **Usar Reserved Instances** para producción estable

3. **Configurar autoscaling agresivo**:
   ```bash
   az containerapp update \
     --name backend-text \
     --resource-group $RESOURCE_GROUP \
     --scale-rule-name http-scaling \
     --scale-rule-http-concurrency 10
   ```

4. **Monitorear y ajustar** recursos basados en métricas reales

---

## 🔐 Configuración de Variables de Entorno

### Secrets Management

**Crear secrets en Container Apps:**

```bash
# Actualizar secrets del backend texto
az containerapp secret set \
  --name backend-text \
  --resource-group $RESOURCE_GROUP \
  --secrets \
    project-conn="YOUR_NEW_CONNECTION_STRING" \
    agent-id="YOUR_NEW_AGENT_ID"

# Listar secrets
az containerapp secret list \
  --name backend-text \
  --resource-group $RESOURCE_GROUP
```

### Variables de Entorno Requeridas

#### Backend Texto

```bash
# REQUERIDAS
PROJECT_CONNECTION_STRING=secretref:project-conn
AZURE_AGENT_ID=secretref:agent-id
MODEL_DEPLOYMENT_NAME=gpt-4

# OPCIONALES
THREAD_RETENTION_DAYS=30
MAX_THREADS_PER_USER=5
AUTO_CLEANUP_ENABLED=true
```

#### Backend Voz

```bash
# REQUERIDAS
AZURE_AGENT_ID=secretref:agent-id
AZURE_VOICELIVE_ENDPOINT=secretref:voicelive-endpoint
AI_FOUNDRY_AGENT_CONNECTION_STRING=secretref:agent-conn

# OPCIONALES
AZURE_VOICELIVE_API_VERSION=2025-10-01
```

#### Frontend

```bash
# Archivo: frontend/.env.production
VITE_WS_TEXT_URL=wss://backend-text-xxx.azurecontainerapps.io/ws/chat
VITE_WS_VOICE_URL=wss://backend-voice-xxx.azurecontainerapps.io/ws/voice
```

### Actualizar Frontend con URLs Dinámicas

**Modificar:** `frontend/src/components/ChatInterface.jsx`

```javascript
// Determinar URLs basadas en el entorno
const WS_TEXT_URL = import.meta.env.VITE_WS_TEXT_URL || 'ws://localhost:8000/ws/chat'
const WS_VOICE_URL = import.meta.env.VITE_WS_VOICE_URL || 'ws://localhost:8001/ws/voice'

// Usar en las conexiones
const connectWebSocket = () => {
  ws.current = new WebSocket(WS_TEXT_URL)  // ← Usar variable
  // ...
}

const connectVoiceWebSocket = () => {
  voiceWs.current = new WebSocket(WS_VOICE_URL)  // ← Usar variable
  // ...
}
```

---

## 📊 Monitoreo y Troubleshooting

### Configurar Application Insights

```bash
# Crear workspace de Log Analytics
LOG_ANALYTICS_WORKSPACE="sika-logs"

az monitor log-analytics workspace create \
  --resource-group $RESOURCE_GROUP \
  --workspace-name $LOG_ANALYTICS_WORKSPACE

# Obtener ID del workspace
WORKSPACE_ID=$(az monitor log-analytics workspace show \
  --resource-group $RESOURCE_GROUP \
  --workspace-name $LOG_ANALYTICS_WORKSPACE \
  --query customerId \
  --output tsv)

# Obtener key del workspace
WORKSPACE_KEY=$(az monitor log-analytics workspace get-shared-keys \
  --resource-group $RESOURCE_GROUP \
  --workspace-name $LOG_ANALYTICS_WORKSPACE \
  --query primarySharedKey \
  --output tsv)

# Configurar Container Apps para usar Log Analytics
az containerapp env update \
  --name $CONTAINERAPPS_ENVIRONMENT \
  --resource-group $RESOURCE_GROUP \
  --logs-workspace-id $WORKSPACE_ID \
  --logs-workspace-key $WORKSPACE_KEY
```

### Ver Logs en Tiempo Real

```bash
# Logs del backend texto
az containerapp logs show \
  --name backend-text \
  --resource-group $RESOURCE_GROUP \
  --follow \
  --tail 100

# Logs del backend voz
az containerapp logs show \
  --name backend-voice \
  --resource-group $RESOURCE_GROUP \
  --follow \
  --tail 100

# Logs del frontend
az containerapp logs show \
  --name frontend \
  --resource-group $RESOURCE_GROUP \
  --follow \
  --tail 100
```

### Consultas Útiles de Log Analytics

```kusto
// Errores en backend texto (últimas 24 horas)
ContainerAppConsoleLogs_CL
| where ContainerAppName_s == "backend-text"
| where Log_s contains "ERROR" or Log_s contains "Exception"
| where TimeGenerated > ago(24h)
| order by TimeGenerated desc

// Conexiones WebSocket activas
ContainerAppConsoleLogs_CL
| where ContainerAppName_s in ("backend-text", "backend-voice")
| where Log_s contains "Connected" or Log_s contains "Disconnected"
| summarize Connections=count() by bin(TimeGenerated, 5m)
| render timechart

// Uso de CPU por Container App
ContainerAppSystemLogs_CL
| summarize avg(CpuUsage_d) by ContainerAppName_s, bin(TimeGenerated, 5m)
| render timechart
```

### Métricas Clave a Monitorear

1. **Réplicas activas**: Número de instancias corriendo
2. **Uso de CPU/Memoria**: Identificar cuellos de botella
3. **Latencia de respuesta**: Tiempo de respuesta del API
4. **Errores HTTP**: Tasa de errores 4xx/5xx
5. **Conexiones WebSocket**: Número de conexiones activas

### Alertas Recomendadas

```bash
# Alerta: Alto uso de CPU (>80%)
az monitor metrics alert create \
  --name high-cpu-alert \
  --resource-group $RESOURCE_GROUP \
  --scopes "/subscriptions/YOUR_SUBSCRIPTION_ID/resourceGroups/$RESOURCE_GROUP/providers/Microsoft.App/containerApps/backend-text" \
  --condition "avg Percentage CPU > 80" \
  --window-size 5m \
  --evaluation-frequency 1m

# Alerta: Tasa de errores alta (>10%)
az monitor metrics alert create \
  --name high-error-rate \
  --resource-group $RESOURCE_GROUP \
  --scopes "/subscriptions/YOUR_SUBSCRIPTION_ID/resourceGroups/$RESOURCE_GROUP/providers/Microsoft.App/containerApps/backend-text" \
  --condition "avg Http Server Errors > 10" \
  --window-size 5m \
  --evaluation-frequency 1m
```

### Troubleshooting Common Issues

#### 1. Container no inicia

```bash
# Ver eventos del container
az containerapp revision list \
  --name backend-text \
  --resource-group $RESOURCE_GROUP \
  --output table

# Ver logs de la última revisión
az containerapp logs show \
  --name backend-text \
  --resource-group $RESOURCE_GROUP \
  --tail 200
```

**Posibles causas:**
- Secrets no configurados correctamente
- Puerto incorrecto en Dockerfile
- Imagen Docker corrupta

#### 2. WebSocket no conecta

**Verificar:**
```bash
# Test de WebSocket con wscat
npm install -g wscat
wscat -c wss://backend-text-xxx.azurecontainerapps.io/ws/chat
```

**Posibles causas:**
- CORS mal configurado
- Ingress no configurado como external
- Timeout de proxy muy corto

#### 3. Alta latencia

```bash
# Ver métricas de latencia
az monitor metrics list \
  --resource "/subscriptions/YOUR_SUB/resourceGroups/$RESOURCE_GROUP/providers/Microsoft.App/containerApps/backend-text" \
  --metric "ResponseTime" \
  --interval PT1M
```

**Optimizaciones:**
- Aumentar réplicas mínimas
- Incrementar CPU/memoria
- Optimizar queries a Azure AI

---

## 🚀 CI/CD con GitHub Actions

### Workflow para Deploy Automático

**Ubicación:** `.github/workflows/deploy-azure.yml`

```yaml
name: Deploy to Azure Container Apps

on:
  push:
    branches: [ main, production ]
  workflow_dispatch:

env:
  AZURE_RESOURCE_GROUP: sika-prod-rg
  ACR_NAME: sikaacr

jobs:
  build-and-deploy:
    runs-on: ubuntu-latest

    steps:
    - name: Checkout code
      uses: actions/checkout@v3

    - name: Login to Azure
      uses: azure/login@v1
      with:
        creds: ${{ secrets.AZURE_CREDENTIALS }}

    - name: Login to ACR
      run: |
        az acr login --name ${{ env.ACR_NAME }}

    - name: Build and Push Frontend
      run: |
        az acr build \
          --registry ${{ env.ACR_NAME }} \
          --image sika-frontend:${{ github.sha }} \
          --image sika-frontend:latest \
          --file frontend/Dockerfile \
          ./frontend

    - name: Build and Push Backend Text
      run: |
        az acr build \
          --registry ${{ env.ACR_NAME }} \
          --image sika-backend-text:${{ github.sha }} \
          --image sika-backend-text:latest \
          --file backend/Dockerfile.text \
          ./backend

    - name: Build and Push Backend Voice
      run: |
        az acr build \
          --registry ${{ env.ACR_NAME }} \
          --image sika-backend-voice:${{ github.sha }} \
          --image sika-backend-voice:latest \
          --file backend/Dockerfile.voice \
          ./backend

    - name: Deploy Frontend
      run: |
        az containerapp update \
          --name frontend \
          --resource-group ${{ env.AZURE_RESOURCE_GROUP }} \
          --image ${{ env.ACR_NAME }}.azurecr.io/sika-frontend:${{ github.sha }}

    - name: Deploy Backend Text
      run: |
        az containerapp update \
          --name backend-text \
          --resource-group ${{ env.AZURE_RESOURCE_GROUP }} \
          --image ${{ env.ACR_NAME }}.azurecr.io/sika-backend-text:${{ github.sha }}

    - name: Deploy Backend Voice
      run: |
        az containerapp update \
          --name backend-voice \
          --resource-group ${{ env.AZURE_RESOURCE_GROUP }} \
          --image ${{ env.ACR_NAME }}.azurecr.io/sika-backend-voice:${{ github.sha }}

    - name: Verify Deployment
      run: |
        az containerapp list \
          --resource-group ${{ env.AZURE_RESOURCE_GROUP }} \
          --output table
```

### Configurar GitHub Secrets

```bash
# Crear Service Principal
az ad sp create-for-rbac \
  --name "sika-github-actions" \
  --role contributor \
  --scopes /subscriptions/YOUR_SUBSCRIPTION_ID/resourceGroups/$RESOURCE_GROUP \
  --sdk-auth

# Output será JSON - agregar como secret AZURE_CREDENTIALS en GitHub
```

---

## 📋 Checklist de Producción

### Antes del Despliegue

- [ ] Todas las credenciales de Azure AI están configuradas
- [ ] Variables de entorno definidas en secrets
- [ ] Dockerfiles probados localmente
- [ ] docker-compose.yml funciona correctamente
- [ ] Frontend actualizado con URLs de producción
- [ ] Tests pasando exitosamente

### Durante el Despliegue

- [ ] Resource Group creado
- [ ] Container Apps Environment creado
- [ ] Azure Container Registry creado
- [ ] Imágenes Docker buildeadas y pusheadas
- [ ] Container Apps creados para los 3 servicios
- [ ] Secrets configurados en cada Container App
- [ ] Ingress configurado como external
- [ ] SSL/TLS configurado automáticamente

### Después del Despliegue

- [ ] Health checks responden correctamente
- [ ] Frontend carga sin errores
- [ ] Conexión WebSocket texto funciona
- [ ] Conexión WebSocket voz funciona
- [ ] Azure AI responde a consultas
- [ ] Azure Voice Live funciona
- [ ] Logs visibles en Log Analytics
- [ ] Alertas configuradas
- [ ] Documentación actualizada con URLs de producción

---

## 🔗 Referencias y Recursos

### Documentación Oficial

- [Azure Container Apps Documentation](https://learn.microsoft.com/en-us/azure/container-apps/)
- [Azure AI Services](https://learn.microsoft.com/en-us/azure/ai-services/)
- [Docker Documentation](https://docs.docker.com/)
- [FastAPI Deployment](https://fastapi.tiangolo.com/deployment/)

### Tutoriales Útiles

- [Deploy FastAPI to Azure Container Apps](https://learn.microsoft.com/en-us/azure/container-apps/quickstart-code-to-cloud)
- [WebSocket Support in Container Apps](https://learn.microsoft.com/en-us/azure/container-apps/websockets)
- [Container Apps Scaling](https://learn.microsoft.com/en-us/azure/container-apps/scale-app)

### Herramientas Recomendadas

- [Azure CLI](https://learn.microsoft.com/en-us/cli/azure/install-azure-cli)
- [Docker Desktop](https://www.docker.com/products/docker-desktop/)
- [Postman](https://www.postman.com/) - Testing de APIs
- [wscat](https://github.com/websockets/wscat) - Testing de WebSockets

---

## 📞 Soporte

Para problemas específicos de despliegue:

1. Revisar logs en Azure Portal
2. Consultar [Azure Container Apps FAQ](https://learn.microsoft.com/en-us/azure/container-apps/faq)
3. Abrir issue en el repositorio del proyecto
4. Contactar soporte de Azure si es problema de infraestructura

---

**Última actualización:** 2025-01-02
**Versión:** 1.0.0
