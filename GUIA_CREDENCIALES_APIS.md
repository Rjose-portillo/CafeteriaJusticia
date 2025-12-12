# 🔐 GUÍA DE CREDENCIALES Y APIS - JUSTICIA Y CAFÉ V2
## Inyección Segura de Credenciales en WSL 2 + Arch Linux

### 📋 RESUMEN DE CREDENCIALES REQUERIDAS

| Servicio | Credencial | Uso Principal | Archivo/Ubicación |
|----------|------------|---------------|-------------------|
| **Google Gemini AI** | API Key | IA conversacional | `.env` + Google AI Studio |
| **Google Cloud Platform** | Service Account JSON | Firestore + APIs | `/home/user/Cafeteria/justicia-cafe-key.json` |
| **WhatsApp Business** | Access Token | Notificaciones | `.env` (opcional) |
| **OpenAI** | API Key | Whisper (voz) | `.env` (opcional) |
| **Weather API** | API Key | Sugerencias contextuales | `.env` (opcional) |

---

## 🔑 CREDENCIAL 1: GOOGLE GEMINI AI

### 1.1 Obtener API Key de Gemini
```bash
# 1. Ir a Google AI Studio
# https://aistudio.google.com/app/apikey

# 2. Crear nueva API key
# Hacer clic en "Create API Key"

# 3. Copiar la API key
# Formato: AIzaSyBxxxxxxxxxxxxxxxxxxxxxxxxx
```

### 1.2 Configurar en .env
```fish
# Editar archivo .env
nano .env

# Agregar línea:
GEMINI_API_KEY=AIzaSyBxxxxxxxxxxxxxxxxxxxxxxxxx
```

### 1.3 Verificar Configuración
```fish
# Test rápido de conexión
python -c "
import os
from dotenv import load_dotenv
load_dotenv()
print('GEMINI_API_KEY:', os.getenv('GEMINI_API_KEY')[:10] + '...' if os.getenv('GEMINI_API_KEY') else 'No configurada')
"
```

---

## ☁️ CREDENCIAL 2: GOOGLE CLOUD PLATFORM

### 2.1 Crear Proyecto en Google Cloud Console
```bash
# 1. Ir a Google Cloud Console
# https://console.cloud.google.com/

# 2. Crear nuevo proyecto
# Project Name: justicia-cafe-prod (o el que prefieras)
# Organization: tu organización (opcional)

# 3. Anotar el Project ID
# Ejemplo: justicia-cafe-prod-123456
```

### 2.2 Habilitar APIs Necesarias
```bash
# Desde Google Cloud Console:
# 1. Ir a "APIs & Services" > "Library"

# 2. Habilitar estas APIs:
# ✅ Cloud Firestore API
# ✅ Generative AI API  
# ✅ Cloud Build API (opcional, para deployments)
# ✅ Cloud Storage API (opcional, para backups)

# O desde terminal:
gcloud services enable firestore.googleapis.com
gcloud services enable generative.googleapis.com
```

### 2.3 Crear Service Account
```bash
# Desde Google Cloud Console:
# 1. Ir a "IAM & Admin" > "Service Accounts"

# 2. Crear Service Account
# Name: justicia-cafe-sa
# Description: Service account for Justicia Cafe system

# 3. Asignar roles:
# ✅ Cloud Datastore User
# ✅ Firebase Admin
# ✅ Service Account User (opcional)
```

### 2.4 Crear y Descargar JSON Key
```bash
# Desde Google Cloud Console:
# 1. Ir al Service Account creado
# 2. Pestaña "Keys" > "Add Key" > "Create new key"
# 3. Seleccionar "JSON" format
# 4. Descargar archivo

# O desde terminal:
gcloud iam service-accounts keys create justicia-cafe-key.json \
    --iam-account=justicia-cafe-sa@TU_PROJECT_ID.iam.gserviceaccount.com
```

### 2.5 Configurar en WSL 2 (CRÍTICO)
```fish
# 1. Mover el archivo JSON al directorio del proyecto
mv ~/Downloads/justicia-cafe-key.json ~/Cafeteria/

# 2. Verificar ubicación correcta
ls -la ~/Cafeteria/justicia-cafe-key.json

# 3. Configurar permisos seguros
chmod 600 ~/Cafeteria/justicia-cafe-key.json

# 4. Verificar que el archivo es válido
cat ~/Cafeteria/justicia-cafe-key.json | head -5
# Debe mostrar JSON válido con "type": "service_account"
```

### 2.6 Configurar Variable de Entorno en Fish Shell
```fish
# Agregar al archivo de configuración de Fish
echo 'set -gx GOOGLE_APPLICATION_CREDENTIALS "/home/tu_usuario/Cafeteria/justicia-cafe-key.json"' >> ~/.config/fish/config.fish

# Recargar configuración
source ~/.config/fish/config.fish

# Verificar variable
echo $GOOGLE_APPLICATION_CREDENTIALS

# Test de conexión
python -c "
import os
from google.cloud import firestore
print('GOOGLE_APPLICATION_CREDENTIALS:', os.getenv('GOOGLE_APPLICATION_CREDENTIALS'))
try:
    db = firestore.Client()
    print('✅ Firestore: Conectado exitosamente')
    print('Project ID:', db.project)
except Exception as e:
    print('❌ Firestore Error:', str(e))
"
```

---

## 📱 CREDENCIAL 3: WHATSAPP BUSINESS (OPCIONAL)

### 3.1 Crear WhatsApp Business Account
```bash
# 1. Ir a Meta for Developers
# https://developers.facebook.com/

# 2. Crear nueva app
# App Type: Business
# App Name: Justicia Cafe Notifications

# 3. Agregar producto WhatsApp Business
```

### 3.2 Configurar Webhook (Para recibir mensajes)
```bash
# 1. Ir a WhatsApp > Configuration
# 2. Obtener:
# ✅ WHATSAPP_ACCESS_TOKEN
# ✅ WHATSAPP_PHONE_NUMBER_ID
# ✅ WHATSAPP_BUSINESS_ACCOUNT_ID

# 3. Configurar Webhook URL:
# https://tu-dominio.com/api/webhook/whatsapp
# (O ngrok para desarrollo local)
```

### 3.3 Configurar en .env
```fish
# Agregar al archivo .env:
nano .env

# Agregar líneas:
WHATSAPP_ACCESS_TOKEN=EAAxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
WHATSAPP_PHONE_NUMBER_ID=123456789012345
WHATSAPP_BUSINESS_ACCOUNT_ID=987654321098765
WHATSAPP_WEBHOOK_TOKEN=tu_webhook_verify_token
ALERT_PHONE_NUMBERS=+5215512345678
```

### 3.4 Test de Configuración
```fish
# Test de envío de WhatsApp
curl -X POST http://localhost:8000/alerts/test-whatsapp \
  -H "Content-Type: application/json" \
  -d '{"mensaje": "Test desde Justicia y Café"}'
```

---

## 🎤 CREDENCIAL 4: OPENAI (OPCIONAL - PARA VOZ)

### 4.1 Obtener API Key de OpenAI
```bash
# 1. Ir a OpenAI Platform
# https://platform.openai.com/api-keys

# 2. Crear nueva API key
# Nombre: justicia-cafe-voice

# 3. Copiar API key
# Formato: sk-proj-xxxxxxxxxxxxxxxxxxxxxxxxxxxx
```

### 4.2 Configurar en .env
```fish
# Agregar al archivo .env:
OPENAI_API_KEY=sk-proj-xxxxxxxxxxxxxxxxxxxxxxxxxxxx
```

### 4.3 Test de Configuración
```fish
# Test de transcripción de voz
python -c "
import openai
import os
from dotenv import load_dotenv
load_dotenv()

try:
    client = openai.OpenAI(api_key=os.getenv('OPENAI_API_KEY'))
    print('✅ OpenAI: Configurado correctamente')
except Exception as e:
    print('❌ OpenAI Error:', str(e))
"
```

---

## 🌤️ CREDENCIAL 5: WEATHER API (OPCIONAL - SUGERENCIAS)

### 5.1 Obtener API Key de OpenWeatherMap
```bash
# 1. Ir a OpenWeatherMap
# https://openweathermap.org/api

# 2. Registrarse gratis
# 3. Obtener API key
# Formato: xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
```

### 5.2 Configurar en .env
```fish
# Agregar al archivo .env:
OPENWEATHER_API_KEY=xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
WEATHER_CITY_ID=3520729  # ID de tu ciudad (opcional)
```

---

## 📁 CONFIGURACIÓN FINAL DE ARCHIVOS

### .env Completo (Ejemplo)
```fish
# Mostrar .env final
cat .env

# Debe contener:
# ================================
# API KEYS
# ================================
GEMINI_API_KEY=AIzaSyBxxxxxxxxxxxxxxxxxxxxxxxxx
GOOGLE_CLOUD_PROJECT=justicia-cafe-prod-123456
OPENAI_API_KEY=sk-proj-xxxxxxxxxxxxxxxxxxxxxxxxxxxx
OPENWEATHER_API_KEY=xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx

# ================================
# WHATSAPP BUSINESS (OPCIONAL)
# ================================
WHATSAPP_ACCESS_TOKEN=EAAxxxxxxxxxxxxxxxxxxxxxxxxxxxx
WHATSAPP_PHONE_NUMBER_ID=123456789012345
WHATSAPP_BUSINESS_ACCOUNT_ID=987654321098765
WHATSAPP_WEBHOOK_TOKEN=mi_webhook_token
ALERT_PHONE_NUMBERS=+5215512345678

# ================================
# ENVIRONMENT
# ================================
ENV=local
DEBUG=true

# ================================
# BUSINESS RULES
# ================================
CANCEL_TIME_LIMIT_MINUTES=5
DEFAULT_PREP_BUFFER_MINUTES=5
DEFAULT_COST_PERCENTAGE=0.30

# ================================
# CHAT SETTINGS
# ================================
CHAT_HISTORY_LIMIT=10
MESSAGE_BUFFER_SECONDS=2.0

# ================================
# APP SETTINGS
# ================================
APP_NAME="Justicia y Café"
APP_VERSION="2.0.0"
GEMINI_MODEL="gemini-2.0-flash"
```

### Verificación de Archivos
```fish
# Verificar que todos los archivos están en su lugar
ls -la ~/Cafeteria/
# Debe mostrar:
# .env
# justicia-cafe-key.json
# requirements.txt
# app/
# frontend/

# Verificar permisos del JSON
ls -la ~/Cafeteria/justicia-cafe-key.json
# Debe mostrar: -rw------- (600)
```

---

## 🔒 SEGURIDAD Y MEJORES PRÁCTICAS

### 1. Protección de Archivos Sensibles
```fish
# .env file (solo owner read/write)
chmod 600 .env

# JSON key file (solo owner read/write)  
chmod 600 justicia-cafe-key.json

# Verificar que .gitignore incluye archivos sensibles
cat .gitignore | grep -E "(env|json)"
# Debe mostrar líneas que excluyan .env y *.json
```

### 2. Variables de Entorno vs Archivos
```fish
# ✅ BUENA PRÁCTICA: Usar .env para desarrollo
# ✅ BUENA PRÁCTICA: Usar GOOGLE_APPLICATION_CREDENTIALS para GCP
# ❌ MALA PRÁCTICA: Hardcodear credenciales en código
# ❌ MALA PRÁCTICA: Subir archivos sensibles a Git
```

### 3. Validación de Credenciales
```fish
# Crear script de validación
cat << 'EOF' > validate_credentials.fish
#!/usr/bin/env fish

echo "🔍 Validando credenciales de Justicia y Café V2..."
echo ""

# Verificar .env
if test -f .env
    echo "✅ Archivo .env encontrado"
    set -l gemini_key (grep GEMINI_API_KEY .env | cut -d= -f2)
    if test -n "$gemini_key"
        echo "✅ GEMINI_API_KEY configurada"
    else
        echo "❌ GEMINI_API_KEY faltante"
    end
else
    echo "❌ Archivo .env no encontrado"
end

# Verificar JSON key
if test -f justicia-cafe-key.json
    echo "✅ Service Account JSON encontrado"
    chmod 600 justicia-cafe-key.json
    echo "✅ Permisos del JSON configurados"
else
    echo "❌ Service Account JSON no encontrado"
end

# Verificar variable de entorno
if test -n "$GOOGLE_APPLICATION_CREDENTIALS"
    echo "✅ GOOGLE_APPLICATION_CREDENTIALS configurada: $GOOGLE_APPLICATION_CREDENTIALS"
else
    echo "❌ GOOGLE_APPLICATION_CREDENTIALS no configurada"
end

echo ""
echo "🔗 Test de conectividad..."

# Test Gemini
python -c "
import os, sys
sys.path.append('.')
try:
    import google.generativeai as genai
    from dotenv import load_dotenv
    load_dotenv()
    api_key = os.getenv('GEMINI_API_KEY')
    if api_key:
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel('gemini-2.0-flash')
        response = model.generate_content('Hola')
        print('✅ Gemini: Conectado exitosamente')
    else:
        print('❌ Gemini: API key no encontrada')
except Exception as e:
    print('❌ Gemini Error:', str(e))
"

# Test Firestore
python -c "
import os, sys
sys.path.append('.')
try:
    from google.cloud import firestore
    os.environ['GOOGLE_APPLICATION_CREDENTIALS'] = os.getenv('GOOGLE_APPLICATION_CREDENTIALS', './justicia-cafe-key.json')
    db = firestore.Client()
    print('✅ Firestore: Conectado exitosamente')
    print('📊 Project ID:', db.project)
except Exception as e:
    print('❌ Firestore Error:', str(e))
"

echo ""
echo "🎉 Validación completada"
EOF

chmod +x validate_credentials.fish

# Ejecutar validación
./validate_credentials.fish
```

---

## 🚨 TROUBLESHOOTING DE CREDENCIALES

### Error: "Invalid API Key" (Gemini)
```fish
# Verificar formato de la API key
echo $GEMINI_API_KEY | head -c 10
# Debe empezar con "AIza"

# Regenerar API key desde Google AI Studio
# https://aistudio.google.com/app/apikey
```

### Error: "Could not authenticate with Firestore"
```fish
# Verificar ruta del JSON
echo $GOOGLE_APPLICATION_CREDENTIALS
ls -la $GOOGLE_APPLICATION_CREDENTIALS

# Verificar permisos
chmod 600 $GOOGLE_APPLICATION_CREDENTIALS

# Verificar contenido del JSON
cat $GOOGLE_APPLICATION_CREDENTIALS | jq '.type' 
# Debe devolver: "service_account"
```

### Error: "Permission denied" en WSL
```fish
# Verificar que el archivo está en el filesystem de WSL
# (No en /mnt/c/ que es Windows)

# Mover archivo a directorio WSL
cp /mnt/c/Users/TuUsuario/Downloads/justicia-cafe-key.json ~/Cafeteria/

# Verificar permisos Unix
ls -la ~/Cafeteria/justicia-cafe-key.json
```

### Error: "Module not found" (Google Cloud)
```fish
# Verificar instalación de packages
pip list | grep google-cloud

# Reinstalar si es necesario
pip install --upgrade google-cloud-firestore google-generativeai

# Verificar PYTHONPATH
echo $PYTHONPATH
```

---

## ✅ CHECKLIST DE CREDENCIALES

### Obligatorias
- [ ] **Gemini API Key** obtenida y configurada en `.env`
- [ ] **Google Cloud Project** creado con APIs habilitadas
- [ ] **Service Account JSON** descargado y ubicado en `~/Cafeteria/`
- [ ] **GOOGLE_APPLICATION_CREDENTIALS** configurada en Fish shell
- [ ] **Conexión Firestore** verificada exitosamente

### Opcionales (para funcionalidades avanzadas)
- [ ] **WhatsApp Business** tokens configurados (para alertas)
- [ ] **OpenAI API Key** configurada (para transcripción de voz)
- [ ] **Weather API Key** configurada (para sugerencias contextuales)

### Seguridad
- [ ] **Permisos de archivos** configurados (600 para .env y JSON)
- [ ] **Archivos sensibles** excluidos de Git (.gitignore)
- [ ] **Validación de credenciales** ejecutada exitosamente

---

## 🔄 COMANDOS DE VERIFICACIÓN RÁPIDA

```fish
# Verificar todas las credenciales de una vez
echo "=== VERIFICACIÓN RÁPIDA ==="
echo "1. Gemini API Key:"
echo $GEMINI_API_KEY | cut -c1-15"..."
echo "2. GCP Project:"
echo $GOOGLE_CLOUD_PROJECT
echo "3. Service Account JSON:"
ls -la ~/Cafeteria/justicia-cafe-key.json
echo "4. Variable GOOGLE_APPLICATION_CREDENTIALS:"
echo $GOOGLE_APPLICATION_CREDENTIALS

# Test de conectividad completo
echo ""
echo "=== TESTS DE CONECTIVIDAD ==="
./validate_credentials.fish
```

---

**🎉 ¡CREDENCIALES CONFIGURADAS CORRECTAMENTE!**

Tu sistema Justicia y Café V2 ahora tiene acceso a todas las APIs necesarias para funcionar correctamente.

**🔗 Próximos pasos:**
1. Ejecutar `python seed_advanced.py` para poblar datos
2. Iniciar servicios con `./start_dev.fish all`
3. Verificar funcionamiento en http://localhost:8000/docs

---

*Guía de credenciales para WSL 2 + Arch Linux + Fish Shell*  
*Fecha: 2025-12-11*  
*Versión: 1.0*