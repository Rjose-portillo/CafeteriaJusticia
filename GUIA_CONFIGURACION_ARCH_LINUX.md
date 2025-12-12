# 🐧 GUÍA DE CONFIGURACIÓN ARCH LINUX - JUSTICIA Y CAFÉ V2
## Configuración Específica para WSL 2 + Fish Shell

### 📋 REQUISITOS DEL ENTORNO
- **OS**: Windows 11 con WSL 2
- **Distro**: Arch Linux (pacman)
- **Shell**: Fish Shell
- **Editor**: VS Code (Remote - WSL)
- **Ubicación**: ~/Cafeteria

---

## 🔧 PASO 1: PREPARACIÓN DEL ENTORNO

### 1.1 Actualizar Sistema Arch Linux
```fish
# Actualizar repositorios y sistema
sudo pacman -Syu

# Instalar herramientas básicas
sudo pacman -S --needed git curl wget unzip fish
```

### 1.2 Configurar Fish Shell como Default
```fish
# Añadir Fish al sistema
echo (which fish) | sudo tee -a /etc/shells

# Cambiar shell por defecto
chsh -s (which fish)

# Reiniciar terminal para aplicar cambios
exit
# Volver a abrir terminal (ahora usa Fish)
```

### 1.3 Instalar Fisher (Plugin Manager para Fish)
```fish
# Instalar Fisher
curl -sL https://git.io/fisher | source && fisher install jorgebucaran/fisher

# Instalar plugins útiles
fisher install IlanCosman/tide # Oh-my-posh alternative para Fish
fisher install jorgebucaran/hydro # Tema moderno
```

### 1.4 Configurar SSH Keys (para Git)
```fish
# Generar SSH key
ssh-keygen -t ed25519 -C "tu_email@ejemplo.com"

# Agregar al ssh-agent
eval (ssh-agent)
ssh-add ~/.ssh/id_ed25519

# Mostrar clave pública para agregar a GitHub/GitLab
cat ~/.ssh/id_ed25519.pub
```

---

## 📁 PASO 2: ESTRUCTURA DEL PROYECTO

### 2.1 Crear Directorio del Proyecto
```fish
# Crear directorio principal
mkdir -p ~/Cafeteria
cd ~/Cafeteria

# Inicializar git
git init
```

### 2.2 Clonar/Configurar el Repositorio
```fish
# Si tienes el repo en GitHub/GitLab
git clone https://github.com/tu-usuario/justicia-cafe-v2.git .

# O copiar archivos manualmente si no hay repo
```

### 2.3 Verificar Estructura
```fish
# Ver estructura completa
tree -a -I '.git'

# Deberías ver:
# .
# ├── app/
# ├── frontend/
# ├── requirements.txt
# ├── .env.example
# ├── main.py
# └── README.md
```

---

## 🐍 PASO 3: INSTALACIÓN DE PYTHON Y DEPENDENCIAS

### 3.1 Instalar Python 3.10+ y herramientas
```fish
# Instalar Python y herramientas de desarrollo
sudo pacman -S python python-pip python-venv python-setuptools

# Verificar versión
python --version  # Debe ser >= 3.10
```

### 3.2 Crear Entorno Virtual con Fish
```fish
# Crear entorno virtual
python -m venv venv

# Activar entorno virtual (Fish syntax)
source venv/bin/activate.fish

# Verificar activación (prompt debe cambiar)
which python  # Debe apuntar a venv/bin/python

# Actualizar pip
pip install --upgrade pip
```

### 3.3 Instalar Dependencias del Sistema
```fish
# Dependencias del sistema necesarias
sudo pacman -S gcc  # Para compilar algunos packages
sudo pacman -S pkg-config  # Para configuraciones de sistema
sudo pacman -S openssl  # Para HTTPS requests

# Si usas Google Cloud SDK
yay -S google-cloud-sdk  # O usar pacman si está en AUR
```

### 3.4 Instalar Dependencias Python
```fish
# Instalar desde requirements.txt
pip install -r requirements.txt

# Verificar instalación
pip list | grep -E "(fastapi|streamlit|google-cloud)"
```

---

## 🔑 PASO 4: CONFIGURACIÓN DE VARIABLES DE ENTORNO

### 4.1 Crear archivo .env
```fish
# Copiar template
cp .env.example .env

# Editar con tu editor preferido
nano .env
# O con VS Code
code .env
```

### 4.2 Configurar .env para Desarrollo Local
```fish
# El archivo .env debe contener:
cat << 'EOF' > .env
# API Keys
GEMINI_API_KEY=tu_gemini_api_key_aqui
GOOGLE_CLOUD_PROJECT=tu_proyecto_gcp

# Environment
ENV=local
DEBUG=true

# Business Rules
CANCEL_TIME_LIMIT_MINUTES=5
DEFAULT_PREP_BUFFER_MINUTES=5
DEFAULT_COST_PERCENTAGE=0.30

# Chat Settings
CHAT_HISTORY_LIMIT=10
MESSAGE_BUFFER_SECONDS=2.0

# App Settings
APP_NAME="Justicia y Café"
APP_VERSION="2.0.0"
GEMINI_MODEL="gemini-2.0-flash"
EOF
```

### 4.3 Configurar Variables de Sesión Fish
```fish
# Agregar al archivo de configuración de Fish
echo 'set -gx GOOGLE_APPLICATION_CREDENTIALS "/home/tu_usuario/Cafeteria/justicia-cafe-key.json"' >> ~/.config/fish/config.fish
echo 'set -gx PYTHONPATH "/home/tu_usuario/Cafeteria"' >> ~/.config/fish/config.fish

# Recargar configuración
source ~/.config/fish/config.fish

# Verificar variables
env | grep GOOGLE
env | grep PYTHON
```

---

## ☁️ PASO 5: CONFIGURACIÓN DE GOOGLE CLOUD

### 5.1 Instalar Google Cloud SDK (si no está instalado)
```fish
# Instalar gcloud
yay -S google-cloud-sdk

# Inicializar gcloud
gcloud init

# Autenticar con tu cuenta Google
gcloud auth login
```

### 5.2 Configurar Proyecto y APIs
```fish
# Configurar proyecto
gcloud config set project tu_proyecto_gcp

# Habilitar APIs necesarias
gcloud services enable firestore.googleapis.com
gcloud services enable generative.googleapis.com
gcloud services enable cloudbuild.googleapis.com

# Verificar servicios habilitados
gcloud services list --enabled
```

### 5.3 Configurar Service Account
```fish
# Crear service account
gcloud iam service-accounts create justicia-cafe-sa \
    --description="Service account para Justicia y Café" \
    --display-name="Justicia Cafe SA"

# Asignar roles necesarios
gcloud projects add-iam-policy-binding tu_proyecto_gcp \
    --member="serviceAccount:justicia-cafe-sa@tu_proyecto_gcp.iam.gserviceaccount.com" \
    --role="roles/datastore.user"

gcloud projects add-iam-policy-binding tu_proyecto_gcp \
    --member="serviceAccount:justicia-cafe-sa@tu_proyecto_gcp.iam.gserviceaccount.com" \
    --role="roles/firebase.admin"

# Crear y descargar key
gcloud iam service-accounts keys create justicia-cafe-key.json \
    --iam-account=justicia-cafe-sa@tu_proyecto_gcp.iam.gserviceaccount.com

# Verificar archivo creado
ls -la justicia-cafe-key.json
```

---

## 🚀 PASO 6: CONFIGURACIÓN DE DESARROLLO

### 6.1 Instalar Extensiones VS Code
```fish
# Abrir VS Code en el directorio del proyecto
code .

# Instalar extensiones desde terminal
code --install-extension ms-python.python
code --install-extension ms-python.flake8
code --install-extension ms-python.pylint
code --install-extension ms-vscode.vscode-json
code --install-extension ms-vscode-remote.remote-wsl
```

### 6.2 Configurar Launch.json para Debug
```fish
# Crear directorio .vscode si no existe
mkdir -p .vscode

# Crear configuración de debug
cat << 'EOF' > .vscode/launch.json
{
    "version": "0.2.0",
    "configurations": [
        {
            "name": "Python: FastAPI",
            "type": "python",
            "request": "launch",
            "program": "${workspaceFolder}/venv/bin/uvicorn",
            "args": ["app.main:app", "--reload", "--host", "0.0.0.0", "--port", "8000"],
            "console": "integratedTerminal",
            "cwd": "${workspaceFolder}",
            "env": {
                "PYTHONPATH": "${workspaceFolder}"
            }
        },
        {
            "name": "Python: Cliente Frontend",
            "type": "python",
            "request": "launch",
            "program": "${workspaceFolder}/venv/bin/streamlit",
            "args": ["run", "frontend/cliente.py", "--server.port", "8501"],
            "console": "integratedTerminal",
            "cwd": "${workspaceFolder}"
        },
        {
            "name": "Python: Cocina Frontend",
            "type": "python",
            "request": "launch",
            "program": "${workspaceFolder}/venv/bin/streamlit",
            "args": ["run", "frontend/cocina.py", "--server.port", "8502"],
            "console": "integratedTerminal",
            "cwd": "${workspaceFolder}"
        }
    ]
}
EOF
```

### 6.3 Configurar Settings.json para Python
```fish
cat << 'EOF' > .vscode/settings.json
{
    "python.defaultInterpreterPath": "./venv/bin/python",
    "python.linting.enabled": true,
    "python.linting.flake8Enabled": true,
    "python.linting.pylintEnabled": true,
    "python.formatting.provider": "black",
    "python.formatting.blackArgs": ["--line-length=88"],
    "python.analysis.autoImportCompletions": true,
    "python.analysis.typeCheckingMode": "basic",
    "files.associations": {
        "*.env": "dotenv"
    },
    "python.terminal.activateEnvironment": true
}
EOF
```

---

## 📊 PASO 7: POBLAR DATOS DE PRUEBA

### 7.1 Activar Entorno Virtual
```fish
# Activar entorno
source venv/bin/activate.fish

# Verificar que estamos en el entorno correcto
which python
which pip
```

### 7.2 Ejecutar Script de Seeding
```fish
# Ejecutar seeding de datos
python seed_advanced.py

# Verificar que se crearon las colecciones en Firestore
# Ir a: https://console.cloud.google.com/firestore
```

### 7.3 Verificar Datos Creados
```fish
# Verificar estructura en Firestore console:
# ✅ insumos (6 documentos)
# ✅ recetas (2 documentos)  
# ✅ productos_menu (2 documentos)
# ✅ pedidos (5+ documentos)
# ✅ menu (legacy - si existe)
# ✅ clientes (se crea con primer pedido)
```

---

## 🏃 PASO 8: EJECUTAR SERVICIOS

### 8.1 Script de Inicio Rápido
```fish
# Crear script de inicio para Fish
cat << 'EOF' > start_dev.fish
#!/usr/bin/env fish

# Activar entorno virtual
source venv/bin/activate.fish

# Función para mostrar ayuda
function show_help
    echo "🚀 Justica y Café V2 - Script de Desarrollo"
    echo ""
    echo "Uso: ./start_dev.fish [opción]"
    echo ""
    echo "Opciones:"
    echo "  all     - Iniciar todos los servicios (default)"
    echo "  api     - Solo backend API (puerto 8000)"
    echo "  cliente - Solo frontend cliente (puerto 8501)"
    echo "  cocina  - Solo frontend cocina (puerto 8502)"
    echo "  test    - Ejecutar tests"
    echo ""
end

# Función para iniciar API
function start_api
    echo "🔥 Iniciando backend API..."
    cd ~/Cafeteria
    source venv/bin/activate.fish
    uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
end

# Función para iniciar cliente
function start_cliente
    echo "📱 Iniciando frontend cliente..."
    cd ~/Cafeteria
    source venv/bin/activate.fish
    streamlit run frontend/cliente.py --server.port 8501 --server.address 0.0.0.0
end

# Función para iniciar cocina
function start_cocina
    echo "🍳 Iniciando frontend cocina..."
    cd ~/Cafeteria
    source venv/bin/activate.fish
    streamlit run frontend/cocina.py --server.port 8502 --server.address 0.0.0.0
end

# Función para ejecutar tests
function run_tests
    echo "🧪 Ejecutando tests..."
    cd ~/Cafeteria
    source venv/bin/activate.fish
    python -m pytest tests/ -v
end

# Parsear argumentos
set option "all"
if test (count $argv) -gt 0
    set option $argv[1]
end

# Ejecutar según opción
switch $option
    case "all"
        start_api &
        sleep 2
        start_cliente &
        sleep 2  
        start_cocina &
        echo ""
        echo "✅ Todos los servicios iniciados!"
        echo "🌐 API: http://localhost:8000"
        echo "📱 Cliente: http://localhost:8501"
        echo "🍳 Cocina: http://localhost:8502"
        echo ""
        echo "Presiona Ctrl+C para detener todos los servicios"
        wait
    case "api"
        start_api
    case "cliente"
        start_cliente
    case "cocina"
        start_cocina
    case "test"
        run_tests
    case "*"
        show_help
end
EOF

# Hacer ejecutable
chmod +x start_dev.fish
```

### 8.2 Usar el Script de Inicio
```fish
# Iniciar todos los servicios
./start_dev.fish all

# O individualmente
./start_dev.fish api        # Solo backend
./start_dev.fish cliente    # Solo frontend cliente
./start_dev.fish cocina     # Solo frontend cocina
```

---

## 🧪 PASO 9: VERIFICACIÓN DEL SISTEMA

### 9.1 Tests de Conectividad
```fish
# Test 1: Health Check API
curl http://localhost:8000/health

# Test 2: Verificar respuesta
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"mensaje": "Hola", "telefono": "+525599999999"}'

# Test 3: Explosión de receta (dry run)
curl -X POST http://localhost:8000/inventory/explotar-receta \
  -H "Content-Type: application/json" \
  -d '{"receta_id": "REC-LATTE-G", "cantidad": 1, "dry_run": true}'

# Test 4: KPIs
curl "http://localhost:8000/analytics/kpis?dias=1"
```

### 9.2 Verificar Frontends
```fish
# Abrir en navegador:
# Cliente: http://localhost:8501
# Cocina: http://localhost:8502
# API Docs: http://localhost:8000/docs
```

### 9.3 Verificar Logs
```fish
# Ver logs en tiempo real del API
tail -f logs/app.log 2>/dev/null || echo "No hay logs de aplicación"

# Ver logs de Streamlit
# Aparecen en la terminal donde ejecutaste el comando
```

---

## 🔧 COMANDOS ÚTILES PARA DESARROLLO

### Gestión de Entorno Virtual
```fish
# Activar/Desactivar entorno
source venv/bin/activate.fish
deactivate  # En Fish, solo escribe 'deactivate'

# Ver paquetes instalados
pip list

# Actualizar paquetes
pip list --outdated
pip install --upgrade package_name
```

### Gestión de Git
```fish
# Ver estado
git status

# Agregar cambios
git add .
git commit -m "Tu mensaje de commit"

# Ver historial
git log --oneline

# Crear branch para feature
git checkout -b nueva-funcionalidad
```

### Debugging
```fish
# Ver logs de errores Python
python -u app/main.py  # Con output inmediato

# Verificar variables de entorno
env | grep -E "(GEMINI|GOOGLE|PYTHON)"

# Test de importación
python -c "from app.main import app; print('Import OK')"

# Verificar conexión Firestore
python -c "from app.services.firestore_service import get_firestore_service; fs = get_firestore_service(); print('Firestore:', fs.is_connected)"
```

### Limpieza y Reset
```fish
# Limpiar cache Python
find . -type d -name "__pycache__" -exec rm -rf {} +
find . -type f -name "*.pyc" -delete

# Reinstalar dependencias
pip uninstall -r requirements.txt -y
pip install -r requirements.txt

# Reset de base de datos (⚠️ PELIGROSO)
# Ir a Firestore console y eliminar colecciones manualmente
```

---

## 🚨 TROUBLESHOOTING COMÚN

### Error: "Could not authenticate with Firestore"
```fish
# Verificar variable de entorno
echo $GOOGLE_APPLICATION_CREDENTIALS

# Verificar que el archivo existe
ls -la $GOOGLE_APPLICATION_CREDENTIALS

# Verificar permisos del archivo
chmod 600 justicia-cafe-key.json
```

### Error: "Module not found: app"
```fish
# Verificar PYTHONPATH
echo $PYTHONPATH

# Agregar al PYTHONPATH
set -gx PYTHONPATH "/home/tu_usuario/Cafeteria"

# O ejecutar desde el directorio correcto
cd ~/Cafeteria
python -m uvicorn app.main:app --reload
```

### Error: Puerto ya en uso
```fish
# Ver procesos usando puerto 8000
lsof -i :8000

# Matar proceso específico
kill -9 PID

# O usar otro puerto
uvicorn app.main:app --reload --port 8001
```

### Error: Fish shell no reconoce comando
```fish
# Verificar que Fish es la shell por defecto
echo $SHELL

# Cambiar shell temporalmente
exec fish

# Cambiar shell permanentemente
chsh -s (which fish)
```

---

## ✅ CHECKLIST FINAL DE CONFIGURACIÓN

### Sistema
- [ ] Arch Linux actualizado
- [ ] Fish Shell configurado como default
- [ ] Python 3.10+ instalado
- [ ] Entorno virtual creado y activado

### Proyecto
- [ ] Repositorio clonado en ~/Cafeteria
- [ ] Dependencias instaladas (pip install -r requirements.txt)
- [ ] Archivo .env configurado
- [ ] Google Cloud SDK instalado y configurado

### Servicios Google Cloud
- [ ] Proyecto GCP creado
- [ ] Service Account configurado
- [ ] JSON key descargado
- [ ] APIs habilitadas (Firestore, Gemini)

### Datos
- [ ] Script seed_advanced.py ejecutado
- [ ] Colecciones verificadas en Firestore Console
- [ ] Test de conectividad exitoso

### Desarrollo
- [ ] VS Code configurado con extensiones
- [ ] Scripts de inicio funcionando
- [ ] Frontends accesibles en navegadores
- [ ] API docs disponibles en /docs

---

**🎉 ¡CONFIGURACIÓN COMPLETADA!**

Tu entorno de desarrollo está listo para trabajar con Justicia y Café V2 en Arch Linux con Fish Shell.

**🔗 URLs de Acceso:**
- **API Backend**: http://localhost:8000
- **Frontend Cliente**: http://localhost:8501  
- **Frontend Cocina**: http://localhost:8502
- **API Documentation**: http://localhost:8000/docs

---

*Guía específica para Arch Linux + WSL 2 + Fish Shell*  
*Fecha: 2025-12-11*  
*Versión: 1.0*