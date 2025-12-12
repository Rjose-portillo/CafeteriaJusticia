# ⚖️☕ Justicia y Café V2

**Ecosystem de cafetería automatizada con IA operativa**

Sistema completo de automatización para cafeterías que combina:
- 🤖 IA conversacional (Google Gemini)
- 📦 Gestión de inventarios con BOM y CPP
- 💰 Análisis financiero con 5 KPIs críticos
- 🧾 Facturación electrónica SAT (CFDI 4.0)
- 📱 Integración WhatsApp Cloud API
- 🎤 Pedidos por voz (Whisper)
- 🌡️ Sugerencias contextuales (clima + hora)

---

## 📋 Tabla de Contenidos

1. [Arquitectura](#arquitectura)
2. [Prerequisitos](#prerequisitos)
3. [Configuración de Google Cloud](#configuración-de-google-cloud)
4. [Instalación](#instalación)
5. [Configuración de Variables de Entorno](#configuración-de-variables-de-entorno)
6. [Seeding de Datos](#seeding-de-datos)
7. [Ejecución](#ejecución)
8. [Endpoints API](#endpoints-api)
9. [Integración WhatsApp](#integración-whatsapp)
10. [Comandos de Validación](#comandos-de-validación)
11. [Troubleshooting](#troubleshooting)

---

## 🏗️ Arquitectura

```
┌─────────────────┐     ┌─────────────────┐     ┌──────────────────┐
│  React PWA      │────▶│  FastAPI        │────▶│  Google Gemini   │
│  (Cliente)      │     │  (Backend)      │     │  (IA)            │
└─────────────────┘     └─────────────────┘     └──────────────────┘
         │                       │                        │
         │                       │                        │
         └───────────────────────┼────────────────────────┘
                                 │
                    ┌────────────┴────────────┐
                    │                          │
           ┌────────▼────────┐      ┌─────────▼────────┐
           │  Firestore      │      │  External APIs   │
           │  (Database)     │      │  - WhatsApp      │
           └─────────────────┘      │  - OpenWeather   │
                                    │  - Whisper       │
                                    └──────────────────┘
```

### Stack Tecnológico

**Backend:**
- FastAPI (Python 3.10+)
- Google Gemini 2.0 Flash
- Google Firestore
- Pydantic (validación)

**Frontend (Fase 2):**
- React + Vite
- TailwindCSS
- PWA (Progressive Web App)

**Integraciones:**
- WhatsApp Cloud API (Meta)
- OpenAI Whisper (voz)
- OpenWeatherMap (clima)
- Stripe/Conekta (pagos)

---

## 📦 Prerequisitos

### Software Requerido

- **Python 3.10+**
- **Node.js 18+** (para frontend)
- **Git**
- **Cuenta Google Cloud** (con facturación habilitada)

### Cuentas y API Keys Necesarias

1. ✅ **Google Cloud Project** (Firestore + Gemini)
2. ✅ **WhatsApp Business Account** (Meta)
3. ⚠️ **OpenAI Account** (Whisper - opcional)
4. ⚠️ **OpenWeatherMap** (opcional)
5. ⚠️ **Stripe o Conekta** (pagos - opcional)

---

## ☁️ Configuración de Google Cloud

### Paso 1: Crear Proyecto

1. Ve a [Google Cloud Console](https://console.cloud.google.com/)
2. Click en **"Select a project"** → **"New Project"**
3. Nombre: `justicia-cafe-prod` (o el que prefieras)
4. Click **"Create"**

### Paso 2: Habilitar APIs

En la consola, habilita estas APIs:

```bash
# Cloud Firestore API
https://console.cloud.google.com/apis/library/firestore.googleapis.com

# Generative AI API (Gemini)
https://console.cloud.google.com/apis/library/generativelanguage.googleapis.com

# Cloud Storage (para archivos)
https://console.cloud.google.com/apis/library/storage.googleapis.com
```

### Paso 3: Crear Service Account

1. Ve a **IAM & Admin > Service Accounts**
2. Click **"Create Service Account"**
3. Nombre: `justicia-cafe-backend`
4. Roles necesarios:
   - **Cloud Datastore User**
   - **Firebase Admin**
5. Click **"Create and Continue"**
6. Click **"Done"**

### Paso 4: Generar Clave JSON

1. Click en la Service Account recién creada
2. Tab **"Keys"**
3. **"Add Key"** → **"Create new key"** → **JSON**
4. Se descargará automáticamente (e.g., `justicia-cafe-backend-xxxxx.json`)
5. **⚠️ GUARDAR EN LUGAR SEGURO** (no commitear a git)

### Paso 5: Crear Base de Datos Firestore

1. Ve a **Firestore Database**
2. Click **"Create Database"**
3. Modo: **Native Mode** (recomendado)
4. Location: **nam5 (us-central)** (o más cercano a México)
5. Click **"Create Database"**

### Paso 6: Obtener Gemini API Key

1. Ve a [Google AI Studio](https://makersuite.google.com/app/apikey)
2. Click **"Create API Key"**
3. Selecciona tu proyecto
4. Copiar la API Key (formato: `AIza...`)

---

## 🚀 Instalación

### Opción 1: Instalación Manual

```bash
# 1. Clonar repositorio
git clone <repo-url>
cd justicia-cafe

# 2. Instalar dependencias Python
pip install -r requirements.txt

# 3. Configurar Service Account (WSL/Linux)
export GOOGLE_APPLICATION_CREDENTIALS="/path/to/your-service-account-key.json"

# En Windows, usa:
# set GOOGLE_APPLICATION_CREDENTIALS=C:\path\to\your-service-account-key.json

# 4. Copiar plantilla de configuración
cp .env.example .env

# 5. Editar .env con tus valores (ver sección siguiente)
nano .env  # o tu editor favorito
```

### Opción 2: Script Automático (WSL/Linux)

```bash
chmod +x start_all.sh
./start_all.sh
```

---

## ⚙️ Configuración de Variables de Entorno

Edita el archivo `.env` con tus valores:

### Mínimo Funcional (Core)

```env
# REQUERIDO
GEMINI_API_KEY=AIza...  # De Google AI Studio
GOOGLE_CLOUD_PROJECT=justicia-cafe-prod  # Tu proyecto GCP

# El service account ya está configurado en GOOGLE_APPLICATION_CREDENTIALS
```

### Configuración Completa (Producción)

```env
# ============================================
# CORE
# ============================================
GEMINI_API_KEY=AIza...
GOOGLE_CLOUD_PROJECT=justicia-cafe-prod
GEMINI_MODEL=gemini-2.0-flash
ENV=local

# ============================================
# WHATSAPP (Meta Business Platform)
# ============================================
WHATSAPP_ACCESS_TOKEN=EAAxxxx  # De Meta Developer Console
WHATSAPP_PHONE_NUMBER_ID=1234567890  # Tu número de negocio
WHATSAPP_BUSINESS_ACCOUNT_ID=1234567890
WHATSAPP_WEBHOOK_TOKEN=tu_token_seguro_aqui
ALERT_PHONE_NUMBERS=+5215512345678  # Tu número para alertas

# ============================================
# VOICE (OpenAI Whisper)
# ============================================
OPENAI_API_KEY=sk-...  # De platform.openai.com

# ============================================
# WEATHER (OpenWeatherMap)
# ============================================
OPENWEATHER_API_KEY=abc123...  # De openweathermap.org

# ============================================
# PAYMENTS (México)
# ============================================
STRIPE_SECRET_KEY=sk_test_...
CONEKTA_PRIVATE_KEY=key_...

# ============================================
# FACTURACIÓN SAT
# ============================================
EMISOR_RFC=XAXX010101000  # Tu RFC
EMISOR_NOMBRE=JUSTICIA Y CAFE SC
EMISOR_REGIMEN=612  # Tu régimen fiscal
FACTURAMA_USERNAME=tu_usuario
FACTURAMA_PASSWORD=tu_password
```

---

## 🌱 Seeding de Datos

Poblar la base de datos con datos de ejemplo:

```bash
# Seeding avanzado (incluye insumos, recetas, productos, pedidos históricos)
python seed_advanced.py
```

Esto creará:
- ✅ 6 insumos base (café, leche, vasos, etc.)
- ✅ 2 recetas completas (Latte, Bagel)
- ✅ 2 productos del menú
- ✅ 5 pedidos históricos (para analytics)

**Verificación:**
Ve a [Firestore Console](https://console.cloud.google.com/firestore) y verifica las colecciones:
- `insumos`
- `recetas`
- `productos_menu`
- `pedidos`

---

## 🎮 Ejecución

### Backend (FastAPI)

```bash
# Opción 1: Uvicorn directo
cd /home/user/webapp
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Opción 2: Script start_all.sh (inicia todo automáticamente)
./start_all.sh
```

El servidor estará disponible en: **http://localhost:8000**

### Documentación API Interactiva

- **Swagger UI:** http://localhost:8000/docs
- **ReDoc:** http://localhost:8000/redoc

### Frontend (Streamlit Legacy - Fase 1)

```bash
# Terminal separada
streamlit run cliente.py --server.port 8501
```

### Frontend (React PWA - Fase 2)

```bash
cd frontend-pwa
npm install
npm run dev
```

---

## 📡 Endpoints API

### Core

```bash
# Health check
GET /health

# Chat con IA
POST /chat
{
  "mensaje": "Quiero un latte",
  "telefono": "+5215512345678"
}
```

### Inventario

```bash
# Explotar receta (deducir inventario)
POST /inventory/explotar-receta
{
  "receta_id": "REC-LATTE-G",
  "cantidad": 2,
  "pedido_id": "PED-001",
  "dry_run": false
}

# Alertas de stock
GET /inventory/alertas-stock

# Registrar compra
POST /inventory/compra
{
  "insumo_id": "INS-CAFE-001",
  "cantidad": 1000,
  "costo_unitario": 0.48,
  "factura": "FAC-2024-001"
}

# Valor total del inventario
GET /inventory/valor-total
```

### Analytics

```bash
# KPIs completos
GET /analytics/kpis?dias=7

# Dashboard resumido (últimas 24h)
GET /analytics/dashboard-summary
```

### QR System

```bash
# Generar QR para mesa
POST /qr/generate
{
  "ubicacion": "Mesa-01"
}

# Listar todos los QR
GET /qr/list

# Analytics de ubicación
GET /qr/analytics/{qr_id}
```

---

## 📱 Integración WhatsApp

### Configuración en Meta

1. **Crear App en Meta:**
   - Ve a https://developers.facebook.com/apps
   - **"Create App"** → **Business**
   - Agregar producto: **WhatsApp**

2. **Configurar Número:**
   - **Add Phone Number**
   - Verificar número de negocio

3. **Webhook:**
   ```
   URL: https://tu-dominio.com/api/webhook/whatsapp
   Verify Token: (el que pusiste en WHATSAPP_WEBHOOK_TOKEN)
   ```

4. **Permisos:**
   - `messages`
   - `messages_status`

### Probar Envío

```bash
curl -X POST http://localhost:8000/alerts/test-whatsapp \
  -H "Content-Type: application/json" \
  -d '{"mensaje": "Prueba desde API"}'
```

---

## ✅ Comandos de Validación

### 1. Validar Explosión de Insumos

```bash
# Dry run (no deducir stock)
curl -X POST http://localhost:8000/inventory/explotar-receta \
  -H "Content-Type: application/json" \
  -d '{
    "receta_id": "REC-LATTE-G",
    "cantidad": 1,
    "dry_run": true
  }'

# Respuesta esperada:
# {
#   "exito": true,
#   "dry_run": true,
#   "costo_total": 16.30,
#   "alertas": []
# }
```

### 2. Validar KPIs

```bash
curl -X GET "http://localhost:8000/analytics/kpis?dias=1"

# Respuesta esperada:
# {
#   "periodo": {...},
#   "kpis": {
#     "costo_primo": {...},
#     "merma": {...},
#     "ticket_promedio_hora": {...},
#     "food_cost_percentage": {...},
#     "rotacion_inventario": {...}
#   }
# }
```

### 3. Validar Alertas de Stock

```bash
curl -X GET http://localhost:8000/inventory/alertas-stock

# Respuesta esperada:
# {
#   "total_alertas": 0,
#   "alertas": []
# }
```

---

## 🔧 Troubleshooting

### Error: "Could not authenticate with Firestore"

**Solución:**
```bash
# Verificar que GOOGLE_APPLICATION_CREDENTIALS está configurado
echo $GOOGLE_APPLICATION_CREDENTIALS

# Debe mostrar la ruta al archivo JSON
# Si no, configurarlo:
export GOOGLE_APPLICATION_CREDENTIALS="/path/to/key.json"
```

### Error: "Permission denied" en Firestore

**Causa:** Service Account sin permisos.

**Solución:**
1. Ve a IAM & Admin
2. Busca tu Service Account
3. Agregar rol: **Cloud Datastore User**

### Error: "Module not found"

**Solución:**
```bash
# Reinstalar dependencias
pip install -r requirements.txt --upgrade
```

### WhatsApp no envía mensajes

**Checklist:**
1. ✅ `WHATSAPP_ACCESS_TOKEN` correcto
2. ✅ Número de destino en formato internacional (+521...)
3. ✅ Número de destino agregado como "Recipient" en Meta Console (modo sandbox)

---

## 📚 Documentación Adicional

- [Arquitectura Detallada](./README_TECNICO.md)
- [Guía de Desarrollo](./INVENTARIO_ARCHIVOS.md)
- [API Reference](http://localhost:8000/docs)

---

## 🤝 Soporte

Para problemas o dudas:
1. Revisar [Troubleshooting](#troubleshooting)
2. Verificar logs: `tail -f logs/app.log`
3. Consultar documentación de Google Cloud

---

## 📄 Licencia

Propietario: Justicia y Café
Todos los derechos reservados.

---

**Versión:** 2.0.0 (MVP Refactorizado + Sistema Financiero)
**Última actualización:** Diciembre 2024
