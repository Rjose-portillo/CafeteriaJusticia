# 🚀 INICIO RÁPIDO - Justicia y Café V2

## ⚡ Configuración en 5 Minutos

### 1️⃣ Configurar Google Cloud (Una vez)

```bash
# 1. Crear proyecto en Google Cloud Console
#    → https://console.cloud.google.com/

# 2. Habilitar APIs:
#    - Cloud Firestore API
#    - Generative AI API

# 3. Crear Service Account:
#    IAM & Admin → Service Accounts → Create
#    Roles: Cloud Datastore User, Firebase Admin

# 4. Descargar clave JSON:
#    Service Account → Keys → Add Key → JSON
#    Guardar como: justicia-cafe-key.json

# 5. Configurar credenciales (WSL/Linux):
export GOOGLE_APPLICATION_CREDENTIALS="/ruta/completa/a/justicia-cafe-key.json"

# Para Windows PowerShell:
# $env:GOOGLE_APPLICATION_CREDENTIALS="C:\ruta\a\justicia-cafe-key.json"

# 6. Obtener Gemini API Key:
#    → https://makersuite.google.com/app/apikey
```

### 2️⃣ Configurar Proyecto

```bash
# Instalar dependencias
pip install -r requirements.txt

# Copiar configuración
cp .env.example .env

# Editar .env (mínimo)
nano .env
# Agregar:
# GEMINI_API_KEY=AIza...
# GOOGLE_CLOUD_PROJECT=tu-proyecto-gcp
```

### 3️⃣ Poblar Datos

```bash
# Crear datos de ejemplo
python seed_advanced.py

# ✅ Esto crea:
# - 6 insumos (café, leche, vasos, etc.)
# - 2 recetas completas (Latte, Bagel)
# - 2 productos del menú
# - 5 pedidos históricos
```

### 4️⃣ Iniciar Servidor

```bash
# Iniciar backend
uvicorn app.main:app --reload --port 8000

# ✅ Servidor corriendo en: http://localhost:8000
# 📚 Docs interactivos: http://localhost:8000/docs
```

### 5️⃣ Validar Funcionalidad

```bash
# Test 1: Health Check
curl http://localhost:8000/health

# Test 2: Explosión de Receta (dry run)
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
#   "costo_total": 16.30,
#   "validacion_insumos": [...]
# }

# Test 3: KPIs Financieros
curl "http://localhost:8000/analytics/kpis?dias=1"

# Respuesta esperada:
# {
#   "kpis": {
#     "costo_primo": {...},
#     "food_cost_percentage": {...}
#   }
# }

# Test 4: Generar QR
curl -X POST http://localhost:8000/qr/generate \
  -H "Content-Type: application/json" \
  -d '{"ubicacion": "Mesa-01"}'

# Respuesta incluye URL del QR y endpoint de imagen
```

---

## 🎯 ENDPOINTS PRINCIPALES

### Chat con IA
```bash
POST /chat
{
  "mensaje": "Quiero un latte grande",
  "telefono": "+5215512345678"
}
```

### Inventario
```bash
# Explotar receta (deducir stock)
POST /inventory/explotar-receta

# Alertas de stock
GET /inventory/alertas-stock

# Registrar compra
POST /inventory/compra

# Valor total del inventario
GET /inventory/valor-total
```

### Analytics
```bash
# KPIs completos
GET /analytics/kpis?dias=7

# Dashboard resumido
GET /analytics/dashboard-summary
```

### Sistema QR
```bash
# Generar QR para mesa
POST /qr/generate

# Imagen del QR
GET /qr/image/{qr_id}

# Analytics por ubicación
GET /qr/analytics/{qr_id}
```

---

## 📱 INTEGRACIÓN WHATSAPP (Opcional)

### Requisitos
1. Cuenta Meta Business (gratuita)
2. Número de teléfono verificado
3. Configurar en `.env`:

```env
WHATSAPP_ACCESS_TOKEN=EAAxxxx
WHATSAPP_PHONE_NUMBER_ID=1234567890
WHATSAPP_BUSINESS_ACCOUNT_ID=1234567890
ALERT_PHONE_NUMBERS=+5215512345678
```

### Configurar Webhook
```bash
# En Meta Developer Console:
# Webhook URL: https://tu-dominio.com/api/webhook/whatsapp
# Verify Token: (el que pusiste en WHATSAPP_WEBHOOK_TOKEN)
```

---

## 🔧 COMANDOS ÚTILES

### Ver Logs en Tiempo Real
```bash
# Si usas archivo de logs
tail -f logs/app.log

# O ver output directo del servidor
uvicorn app.main:app --log-level debug
```

### Resetear Base de Datos (Firestore)
```bash
# ⚠️ PELIGRO: Borra TODOS los datos
# Ir a: https://console.cloud.google.com/firestore
# Seleccionar colección → Delete collection
```

### Re-seed Datos
```bash
# Ejecutar de nuevo el seeding
python seed_advanced.py
```

---

## 🐛 TROUBLESHOOTING

### Error: "Could not authenticate with Firestore"

**Solución:**
```bash
# Verificar variable de entorno
echo $GOOGLE_APPLICATION_CREDENTIALS

# Si está vacía, configurarla:
export GOOGLE_APPLICATION_CREDENTIALS="/ruta/al/key.json"

# Verificar que el archivo existe:
ls -l $GOOGLE_APPLICATION_CREDENTIALS
```

### Error: "Module not found: app"

**Solución:**
```bash
# Asegurarse de estar en el directorio correcto
cd /home/user/webapp

# Reinstalar dependencias
pip install -r requirements.txt --upgrade
```

### Error: "Permission denied" en Firestore

**Solución:**
```bash
# Ir a IAM & Admin en GCP Console
# Buscar tu Service Account
# Agregar rol: "Cloud Datastore User"
```

### Puerto 8000 ya en uso

**Solución:**
```bash
# Matar proceso en puerto 8000
kill $(lsof -ti:8000)

# O usar otro puerto
uvicorn app.main:app --port 8001
```

---

## 📊 VERIFICAR EN FIRESTORE CONSOLE

Ir a: https://console.cloud.google.com/firestore

Deberías ver estas colecciones:
- ✅ `insumos` (6 documentos)
- ✅ `recetas` (2 documentos)
- ✅ `productos_menu` (2 documentos)
- ✅ `pedidos` (5+ documentos)
- ✅ `menu` (legacy - si existe)
- ✅ `clientes` (se crea con primer pedido)

---

## 🎓 PRÓXIMOS PASOS

### Para Desarrollo
1. **Explorar API Docs:** http://localhost:8000/docs
2. **Probar endpoints** con Postman o curl
3. **Revisar logs** para entender el flujo
4. **Modificar recetas** en `seed_advanced.py`

### Para Producción
1. **Configurar dominio** (e.g., api.justiciaycafe.com)
2. **Desplegar en Cloud Run:**
   ```bash
   gcloud run deploy justicia-cafe-api \
     --source . \
     --region us-central1 \
     --allow-unauthenticated
   ```
3. **Configurar WhatsApp** con URL pública
4. **Contratar PAC** para facturación (Facturama recomendado)
5. **Implementar React PWA** (frontend producción)

---

## 📚 DOCUMENTACIÓN COMPLETA

- **README.md:** Guía completa con setup GCP detallado
- **IMPLEMENTACION_V2.md:** Resumen ejecutivo de toda la implementación
- **README_TECNICO.md:** Arquitectura y detalles técnicos
- **API Docs:** http://localhost:8000/docs (interactivo)

---

## 💡 TIPS PRO

### Performance
```bash
# Usar gunicorn para producción (múltiples workers)
gunicorn app.main:app -w 4 -k uvicorn.workers.UvicornWorker
```

### Monitoreo
```bash
# Ver uso de recursos
htop

# Ver conexiones activas
netstat -tulpn | grep 8000
```

### Backup de Firestore
```bash
# Ir a: https://console.cloud.google.com/firestore/import-export
# Export collections → Seleccionar bucket de Cloud Storage
```

---

## ✅ CHECKLIST DE INICIO

- [ ] Google Cloud Project creado
- [ ] Firestore habilitado
- [ ] Service Account creado y JSON descargado
- [ ] GOOGLE_APPLICATION_CREDENTIALS configurado
- [ ] Gemini API Key obtenida
- [ ] .env configurado
- [ ] Dependencias instaladas (`pip install -r requirements.txt`)
- [ ] Datos seedeados (`python seed_advanced.py`)
- [ ] Servidor iniciado (`uvicorn app.main:app --reload`)
- [ ] Tests de validación pasados (curl commands)
- [ ] Firestore Console verificada (colecciones creadas)

---

**🎉 ¡Listo! Tu sistema Justicia y Café V2 está corriendo.**

**Explora la API en:** http://localhost:8000/docs

---

**Versión:** 2.0.0
**Soporte:** Ver IMPLEMENTACION_V2.md para detalles técnicos
