# ✅ CHECKLIST DE VERIFICACIÓN FINAL - JUSTICIA Y CAFÉ V2
## Sanity Check Completo del Sistema

### 📋 RESUMEN
Esta es la verificación final para asegurar que el sistema **Justicia y Café V2** esté completamente configurado y funcionando en tu entorno de desarrollo (Arch Linux + WSL 2 + Fish Shell).

---

## 🔍 VERIFICACIÓN 1: ENTORNO Y DEPENDENCIAS

### 1.1 Sistema Operativo
```fish
# Verificar distribución
cat /etc/os-release
# Debe mostrar: Arch Linux

# Verificar kernel
uname -r
# Debe mostrar: versión WSL 2

# Verificar Fish Shell
echo $SHELL
# Debe apuntar a Fish

# Verificar versión Fish
fish --version
# Debe ser >= 3.0
```

### 1.2 Python y Entorno Virtual
```fish
# Verificar versión Python
python --version
# Debe ser >= 3.10

# Verificar que entorno virtual está activado
which python
# Debe apuntar a: /home/tu_usuario/Cafeteria/venv/bin/python

# Verificar pip en entorno virtual
which pip
# Debe apuntar a: /home/tu_usuario/Cafeteria/venv/bin/pip

# Verificar packages principales
pip list | grep -E "(fastapi|streamlit|google-cloud|generativeai)"
# Debe mostrar versiones instaladas
```

### 1.3 Dependencias del Sistema
```fish
# Verificar GCC (para compilar packages)
gcc --version
# Debe mostrar versión instalada

# Verificar OpenSSL
openssl version
# Debe mostrar versión

# Verificar Git
git --version
# Debe mostrar versión
```

---

## 🔑 VERIFICACIÓN 2: CREDENCIALES Y APIS

### 2.1 Variables de Entorno
```fish
# Verificar variables críticas
echo "=== VARIABLES DE ENTORNO ==="
echo "GEMINI_API_KEY:" $GEMINI_API_KEY
echo "GOOGLE_CLOUD_PROJECT:" $GOOGLE_CLOUD_PROJECT
echo "GOOGLE_APPLICATION_CREDENTIALS:" $GOOGLE_APPLICATION_CREDENTIALS
echo "PYTHONPATH:" $PYTHONPATH

# Verificar que no están vacías
if test -z "$GEMINI_API_KEY"
    echo "❌ GEMINI_API_KEY está vacía"
else
    echo "✅ GEMINI_API_KEY configurada"
end

if test -z "$GOOGLE_CLOUD_PROJECT"
    echo "❌ GOOGLE_CLOUD_PROJECT está vacío"
else
    echo "✅ GOOGLE_CLOUD_PROJECT configurado"
end
```

### 2.2 Archivos de Configuración
```fish
# Verificar archivos críticos
echo "=== ARCHIVOS DE CONFIGURACIÓN ==="

# .env file
if test -f .env
    echo "✅ .env existe"
    chmod 600 .env
    echo "✅ Permisos .env correctos (600)"
else
    echo "❌ .env no existe"
end

# Service Account JSON
if test -f justicia-cafe-key.json
    echo "✅ justicia-cafe-key.json existe"
    chmod 600 justicia-cafe-key.json
    echo "✅ Permisos JSON correctos (600)"
    
    # Verificar que es JSON válido
    if cat justicia-cafe-key.json | jq '.type' > /dev/null 2>&1
        echo "✅ JSON válido"
    else
        echo "❌ JSON inválido"
    end
else
    echo "❌ justicia-cafe-key.json no existe"
end
```

### 2.3 Test de Conectividad APIs
```fish
# Test Google Cloud/Firestore
python -c "
import os, sys
sys.path.append('.')
try:
    from google.cloud import firestore
    from dotenv import load_dotenv
    load_dotenv()
    
    os.environ['GOOGLE_APPLICATION_CREDENTIALS'] = os.getenv('GOOGLE_APPLICATION_CREDENTIALS', './justicia-cafe-key.json')
    db = firestore.Client()
    print('✅ Firestore: Conectado - Project:', db.project)
    
    # Test de consulta simple
    collections = list(db.collections())
    print('📊 Colecciones disponibles:', len(collections))
    
except Exception as e:
    print('❌ Firestore Error:', str(e))
"

# Test Gemini AI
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
        response = model.generate_content('Hola, responde OK')
        print('✅ Gemini AI: Conectado exitosamente')
        print('🤖 Respuesta:', response.text[:50] + '...')
    else:
        print('❌ Gemini: API key no encontrada')
        
except Exception as e:
    print('❌ Gemini Error:', str(e))
"
```

---

## 📁 VERIFICACIÓN 3: ESTRUCTURA DEL PROYECTO

### 3.1 Archivos Principales
```fish
# Verificar estructura del proyecto
echo "=== ESTRUCTURA DEL PROYECTO ==="

# Archivos raíz
for file in main.py requirements.txt .env.example README.md
    if test -f $file
        echo "✅ $file"
    else
        echo "❌ $file faltante"
    end
end

# Directorios principales
for dir in app frontend
    if test -d $dir
        echo "✅ Directorio $dir/"
    else
        echo "❌ Directorio $dir/ faltante"
    end
end
```

### 3.2 Código Python
```fish
# Verificar imports principales
echo "=== VERIFICACIÓN DE IMPORTS ==="

python -c "
import sys
sys.path.append('.')

modules = [
    'fastapi',
    'streamlit', 
    'google.generativeai',
    'google.cloud.firestore',
    'pydantic',
    'python-dotenv'
]

for module in modules:
    try:
        __import__(module)
        print(f'✅ {module}')
    except ImportError as e:
        print(f'❌ {module}: {e}')
"

# Verificar módulos del proyecto
python -c "
import sys
sys.path.append('.')

try:
    from app.main import app
    print('✅ app.main: Import exitoso')
except Exception as e:
    print(f'❌ app.main: {e}')

try:
    from app.services.gemini_service import get_gemini_service
    print('✅ app.services.gemini_service: Import exitoso')
except Exception as e:
    print(f'❌ app.services.gemini_service: {e}')

try:
    from app.services.firestore_service import get_firestore_service
    print('✅ app.services.firestore_service: Import exitoso')
except Exception as e:
    print(f'❌ app.services.firestore_service: {e}')
"
```

---

## 🚀 VERIFICACIÓN 4: INICIO DE SERVICIOS

### 4.1 Test del Backend API
```fish
# Verificar que el puerto 8000 esté libre
echo "=== VERIFICACIÓN DE PUERTOS ==="
lsof -i :8000 && echo "❌ Puerto 8000 en uso" || echo "✅ Puerto 8000 libre"

lsof -i :8501 && echo "❌ Puerto 8501 en uso" || echo "✅ Puerto 8501 libre"

lsof -i :8502 && echo "❌ Puerto 8502 en uso" || echo "✅ Puerto 8502 libre"
```

### 4.2 Iniciar Backend (Test Rápido)
```fish
# Iniciar API en background para test
cd ~/Cafeteria
source venv/bin/activate.fish

# Test de inicio del servidor
timeout 10s uvicorn app.main:app --host 0.0.0.0 --port 8000 &
sleep 3

# Test de health endpoint
curl -s http://localhost:8000/health | jq '.'
# Debe retornar JSON con status "healthy"

# Verificar API docs
curl -s http://localhost:8000/docs | head -20
# Debe mostrar HTML de Swagger UI

# Limpiar proceso
pkill -f "uvicorn app.main"
```

### 4.3 Test de Endpoints Críticos
```fish
# Iniciar API en background
uvicorn app.main:app --host 0.0.0.0 --port 8000 &
sleep 3

echo "=== TEST DE ENDPOINTS ==="

# Health check
echo "1. Health Check:"
curl -s http://localhost:8000/health | jq '{status: .status, environment: .environment}'

# Test chat endpoint (con mensaje simple)
echo "2. Chat Endpoint:"
curl -s -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"mensaje": "Hola", "telefono": "+525599999999"}' | jq '{tipo: .tipo, mensaje: .mensaje}'

# Test menu endpoint
echo "3. Menu Endpoint:"
curl -s http://localhost:8000/menu | jq '{total_items: (.items | length)}'

# Limpiar
pkill -f "uvicorn app.main"
```

---

## 📊 VERIFICACIÓN 5: BASE DE DATOS Y DATOS

### 5.1 Conexión a Firestore
```fish
# Test de conexión y colecciones
python -c "
import os, sys
sys.path.append('.')

try:
    from google.cloud import firestore
    from app.core.config import settings
    
    print('=== VERIFICACIÓN FIRESTORE ===')
    print('Project ID:', settings.GOOGLE_CLOUD_PROJECT)
    
    db = firestore.Client()
    
    # Verificar colecciones
    collections = list(db.collections())
    print(f'📊 Colecciones encontradas: {len(collections)}')
    
    for collection in collections:
        docs = list(collection.limit(1).stream())
        print(f'  - {collection.id}: {len(docs)} documentos')
    
    print('✅ Firestore: Conexión exitosa')
    
except Exception as e:
    print('❌ Firestore Error:', str(e))
"
```

### 5.2 Poblar Datos de Prueba
```fish
# Ejecutar script de seeding
echo "=== POBLACIÓN DE DATOS ==="
python seed_advanced.py

# Verificar que se crearon datos
python -c "
import os, sys
sys.path.append('.')

try:
    from google.cloud import firestore
    from app.core.config import settings
    
    db = firestore.Client(project=settings.GOOGLE_CLOUD_PROJECT)
    
    # Verificar colecciones específicas
    collections_to_check = ['insumos', 'recetas', 'productos_menu', 'pedidos']
    
    for collection_name in collections_to_check:
        try:
            docs = list(db.collection(collection_name).limit(5).stream())
            print(f'✅ {collection_name}: {len(docs)} documentos')
        except Exception as e:
            print(f'❌ {collection_name}: Error - {e}')
    
    print('🎉 Seeding completado')
    
except Exception as e:
    print('❌ Error verificando datos:', str(e))
"
```

---

## 📱 VERIFICACIÓN 6: FRONTENDS

### 6.1 Test Frontend Cliente
```fish
# Iniciar frontend cliente en background
cd ~/Cafeteria
source venv/bin/activate.fish

streamlit run frontend/cliente.py --server.port 8501 --server.address 0.0.0.0 &
sleep 5

echo "=== VERIFICACIÓN FRONTEND CLIENTE ==="

# Verificar que está corriendo
curl -s http://localhost:8501 | head -10 | grep -i "streamlit\|justicia"
# Debe mostrar contenido HTML de Streamlit

# Verificar health del frontend
curl -s http://localhost:8501/_stcore/health
# Debe retornar {"status":"ok"}

# Limpiar
pkill -f "streamlit run frontend/cliente.py"
```

### 6.2 Test Frontend Cocina
```fish
# Iniciar frontend cocina en background
streamlit run frontend/cocina.py --server.port 8502 --server.address 0.0.0.0 &
sleep 5

echo "=== VERIFICACIÓN FRONTEND COCINA ==="

# Verificar que está corriendo
curl -s http://localhost:8502 | head -10 | grep -i "streamlit\|cocina"
# Debe mostrar contenido HTML de Streamlit

# Verificar health del frontend
curl -s http://localhost:8502/_stcore/health
# Debe retornar {"status":"ok"}

# Limpiar
pkill -f "streamlit run frontend/cocina.py"
```

---

## 🧪 VERIFICACIÓN 7: TESTS FUNCIONALES

### 7.1 Test Completo de Flujo de Pedido
```fish
# Iniciar todos los servicios
echo "=== TEST COMPLETO DE FLUJO ==="
./start_dev.fish api &
sleep 5

# Test de pedido completo
echo "1. Creando pedido de prueba..."

curl -s -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"mensaje": "Quiero un latte grande", "telefono": "+525599999999"}' | jq '.'

# Verificar que se creó orden en Firestore
python -c "
import os, sys
sys.path.append('.')

try:
    from google.cloud import firestore
    from app.core.config import settings
    
    db = firestore.Client(project=settings.GOOGLE_CLOUD_PROJECT)
    
    # Buscar orden pendiente
    orders = list(db.collection('pedidos').where('id_cliente', '==', '+525599999999').where('estado', '==', 'pendiente').limit(1).stream())
    
    if orders:
        order = orders[0].to_dict()
        print(f'✅ Orden creada: {order[\"id\"]}')
        print(f'   Total: ${order[\"total\"]}')
        print(f'   Items: {len(order[\"items\"])}')
    else:
        print('❌ No se encontró orden pendiente')
        
except Exception as e:
    print('❌ Error verificando orden:', str(e))
"

# Limpiar
pkill -f "uvicorn app.main"
```

### 7.2 Test de Analytics
```fish
# Test de endpoints de analytics
echo "2. Test de analytics..."

curl -s "http://localhost:8000/analytics/kpis?dias=1" | jq '{
    kpis: .kpis | keys
}'

echo "3. Test de inventario..."
curl -s "http://localhost:8000/inventory/alertas-stock" | jq '{
    total_alertas: .total_alertas
}'
```

---

## 🔧 VERIFICACIÓN 8: SCRIPTS Y AUTOMATIZACIÓN

### 8.1 Scripts de Desarrollo
```fish
# Verificar scripts personalizados
echo "=== VERIFICACIÓN DE SCRIPTS ==="

if test -f start_dev.fish
    echo "✅ start_dev.fish existe"
    chmod +x start_dev.fish
else
    echo "❌ start_dev.fish faltante"
end

if test -f validate_credentials.fish
    echo "✅ validate_credentials.fish existe"
    chmod +x validate_credentials.fish
else
    echo "❌ validate_credentials.fish faltante"
end

# Test de scripts
echo "Test de script de validación:"
./validate_credentials.fish
```

### 8.2 Configuración VS Code
```fish
# Verificar configuración de VS Code
if test -d .vscode
    echo "✅ Directorio .vscode existe"
    
    if test -f .vscode/launch.json
        echo "✅ launch.json configurado"
    else
        echo "❌ launch.json faltante"
    end
    
    if test -f .vscode/settings.json
        echo "✅ settings.json configurado"
    else
        echo "❌ settings.json faltante"
    end
else
    echo "❌ Directorio .vscode faltante"
end
```

---

## 📋 VERIFICACIÓN 9: CHECKLIST FINAL COMPLETO

### Sistema Base
- [ ] **Arch Linux** actualizado y configurado
- [ ] **Fish Shell** como shell por defecto
- [ ] **Python 3.10+** instalado y funcional
- [ ] **Entorno virtual** creado y activado correctamente
- [ ] **Dependencias** instaladas sin errores

### Configuración
- [ ] **Archivo .env** configurado con todas las variables
- [ ] **Service Account JSON** descargado y con permisos correctos
- [ ] **GOOGLE_APPLICATION_CREDENTIALS** configurada en Fish
- [ ] **Variables de entorno** verificadas y no vacías

### APIs y Servicios
- [ ] **Gemini AI** conectado y respondiendo
- [ ] **Firestore** conectado con Project ID correcto
- [ ] **APIs de Google Cloud** habilitadas
- [ ] **Conexión a internet** funcional

### Código y Estructura
- [ ] **Estructura del proyecto** completa y correcta
- [ ] **Imports Python** funcionando sin errores
- [ ] **Configuración VS Code** configurada
- [ ] **Scripts de desarrollo** creados y funcionales

### Servicios de Desarrollo
- [ ] **Puerto 8000** libre para API
- [ ] **Puerto 8501** libre para cliente
- [ ] **Puerto 8502** libre para cocina
- [ ] **Backend API** inicia sin errores
- [ ] **Frontend Cliente** accesible en http://localhost:8501
- [ ] **Frontend Cocina** accesible en http://localhost:8502

### Base de Datos
- [ ] **Firestore** conectado exitosamente
- [ ] **Script seed_advanced.py** ejecutado sin errores
- [ ] **Colecciones** creadas en Firestore (insumos, recetas, productos_menu, pedidos)
- [ ] **Datos de prueba** verificados en Firestore Console

### Tests Funcionales
- [ ] **Health endpoint** responde correctamente
- [ ] **Chat endpoint** procesa mensajes
- [ ] **Menu endpoint** devuelve productos
- [ ] **Analytics endpoints** responden
- [ ] **Inventory endpoints** responden
- [ ] **Flujo completo** de pedido funciona

### Seguridad
- [ ] **Archivos sensibles** (.env, JSON) con permisos 600
- [ ] **Credenciales** no hardcodeadas en código
- [ ] **.gitignore** configurado para archivos sensibles

---

## 🎯 COMANDO DE VERIFICACIÓN AUTOMÁTICA

### Script Completo de Sanity Check
```fish
# Crear script de verificación completa
cat << 'EOF' > sanity_check.fish
#!/usr/bin/env fish

echo "🚀 JUSTICIA Y CAFÉ V2 - SANITY CHECK COMPLETO"
echo "=============================================="
echo ""

# Activar entorno virtual si no está activo
if not contains (which python) "$HOME/Cafeteria/venv/bin/python"
    echo "⚠️ Activando entorno virtual..."
    source venv/bin/activate.fish
end

# Cambiar al directorio del proyecto
cd ~/Cafeteria

echo "📍 Directorio actual:" (pwd)
echo "🐍 Python:" (python --version)
echo "🐟 Fish:" (fish --version)
echo ""

# Ejecutar todas las verificaciones
echo "🔍 Ejecutando verificaciones..."
echo ""

# 1. Verificar archivos críticos
echo "=== ARCHIVOS CRÍTICOS ==="
for file in .env justicia-cafe-key.json requirements.txt app/main.py
    if test -f $file
        echo "✅ $file"
    else
        echo "❌ $file faltante"
    end
end
echo ""

# 2. Test de imports
echo "=== IMPORTS PYTHON ==="
python -c "
import sys
sys.path.append('.')
modules = ['fastapi', 'google.generativeai', 'google.cloud.firestore']
for m in modules:
    try:
        __import__(m)
        print(f'✅ {m}')
    except:
        print(f'❌ {m}')
"
echo ""

# 3. Test de conectividad
echo "=== CONECTIVIDAD ==="
python -c "
import os, sys
sys.path.append('.')
try:
    from google.cloud import firestore
    db = firestore.Client()
    print('✅ Firestore conectado')
except Exception as e:
    print('❌ Firestore:', str(e))

try:
    import google.generativeai as genai
    from dotenv import load_dotenv
    load_dotenv()
    if os.getenv('GEMINI_API_KEY'):
        print('✅ Gemini configurado')
    else:
        print('❌ Gemini API key faltante')
except Exception as e:
    print('❌ Gemini:', str(e))
"
echo ""

# 4. Test de puertos
echo "=== PUERTOS ==="
lsof -i :8000 && echo "⚠️ Puerto 8000 en uso" || echo "✅ Puerto 8000 libre"
lsof -i :8501 && echo "⚠️ Puerto 8501 en uso" || echo "✅ Puerto 8501 libre"
lsof -i :8502 && echo "⚠️ Puerto 8502 en uso" || echo "✅ Puerto 8502 libre"
echo ""

echo "🎉 SANITY CHECK COMPLETADO"
echo ""
echo "Para iniciar todos los servicios, ejecuta:"
echo "  ./start_dev.fish all"
echo ""
echo "Para verificar documentación de la API:"
echo "  http://localhost:8000/docs"
echo ""
echo "Para acceder a los frontends:"
echo "  Cliente: http://localhost:8501"
echo "  Cocina:  http://localhost:8502"
EOF

chmod +x sanity_check.fish

# Ejecutar verificación completa
./sanity_check.fish
```

---

## 🚀 COMANDOS FINALES DE INICIO

```fish
# Comandos para iniciar el sistema completo
echo "🚀 INICIANDO JUSTICIA Y CAFÉ V2..."
echo ""

# 1. Activar entorno
source venv/bin/activate.fish

# 2. Verificar credenciales
./validate_credentials.fish

# 3. Poblar datos si es necesario
if test -z (python -c "from google.cloud import firestore; db=firestore.Client(); print(len(list(db.collections())))" 2>/dev/null)
    echo "📊 Poblando datos de prueba..."
    python seed_advanced.py
end

# 4. Iniciar todos los servicios
echo "🔥 Iniciando todos los servicios..."
./start_dev.fish all
```

---

**✅ ¡VERIFICACIÓN FINAL COMPLETADA!**

Si todos los checks pasaron, tu sistema **Justicia y Café V2** está completamente configurado y listo para desarrollo.

**🌐 URLs de Acceso:**
- **API Backend**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs  
- **Frontend Cliente**: http://localhost:8501
- **Frontend Cocina**: http://localhost:8502
- **Firestore Console**: https://console.cloud.google.com/firestore

**📞 Soporte:**
- **Documentación técnica**: AUDITORIA_CODIGO_DETALLADA.md
- **Guía de configuración**: GUIA_CONFIGURACION_ARCH_LINUX.md  
- **Configuración de credenciales**: GUIA_CREDENCIALES_APIS.md

---

*Checklist de verificación para Arch Linux + WSL 2 + Fish Shell*  
*Fecha: 2025-12-11*  
*Versión: 1.0*