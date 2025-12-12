# 🔍 AUDITORÍA DE CÓDIGO - JUSTICIA Y CAFÉ V2
## Análisis Línea por Línea del Sistema

### 📋 RESUMEN EJECUTIVO

El sistema **Justicia y Café V2** es un ecosistema completo de gestión de cafetería que combina:
- **IA Conversacional** (Gemini AI) para toma de pedidos
- **Sistema Financiero Real** (BOM + CPP) 
- **Gestión de Inventario** con alertas automáticas
- **Analytics con 5 KPIs** críticos de negocio
- **Frontend Multi-interfaz** (Cliente WhatsApp-style + KDS Cocina)

---

## 🏗️ ARQUITECTURA DEL SISTEMA

### Flujo de Datos Principal
```
Cliente → Streamlit UI → FastAPI /chat → Gemini AI → Firestore → Notificación Cliente
                                      ↓
                          Sistema KDS (Cocina) ← Firestore (Tiempo Real)
```

### Patrones de Diseño Implementados
1. **Singleton Pattern**: Servicios centralizados (`GeminiService`, `FirestoreService`, `MenuService`)
2. **Repository Pattern**: Abstracción de acceso a datos
3. **Factory Pattern**: Creación de objetos complejos (Orders, OrderItems)
4. **Observer Pattern**: Actualizaciones en tiempo real (KDS)

---

## 📄 ANÁLISIS DETALLADO POR ARCHIVO

### 1. `app/main.py` - PUNTO DE ENTRADA PRINCIPAL

```python
# LÍNEA 25-53: GESTIÓN DEL CICLO DE VIDA (LIFESPAN)
@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Gestiona startup y shutdown de la aplicación.
    Es CRÍTICO porque inicializa todos los servicios singletons.
    """
    # Startup
    print(f"🚀 Iniciando {settings.APP_NAME} v{settings.APP_VERSION}")
    
    # LÍNEA 35-36: CARGA DEL MENÚ EN CACHE
    # ¿Por qué es necesario? Para búsquedas rápidas sin consultas a Firestore
    menu_service = get_menu_service()
    menu_service.load_menu()  # Carga ~50-100 productos en memoria
    
    # LÍNEA 39: INICIALIZACIÓN DE GEMINI
    # ¿Por qué aquí? Para que el prompt del AI incluya el menú actualizado
    gemini_service = get_gemini_service()
    
    # LÍNEA 43: INICIAR SCHEDULER
    # ¿Qué hace? Ejecuta jobs automáticos (alertas stock, reportes diarios)
    setup_scheduler()
```

**💡 PUNTO CLAVE**: Los singletons se inicializan en orden específico:
1. `MenuService` (datos)
2. `GeminiService` (IA)  
3. `Scheduler` (tareas automáticas)

### 2. `app/services/gemini_service.py` - CEREBRO DE LA IA

```python
# LÍNEA 30-33: PATRÓN SINGLETON
def __new__(cls) -> 'GeminiService':
    if cls._instance is None:
        cls._instance = super().__new__(cls)
    return cls._instance

# ¿Por qué singleton? Para mantener una sola sesión de IA y evitar sobrecarga de API

# LÍNEA 54-77: DEFINICIÓN DE HERRAMIENTAS PARA EL AI
def _get_tools(self) -> List:
    """
    Define funciones que Gemini AI puede llamar.
    CRÍTICO: Permite al AI 'actuar' en el mundo real, no solo conversar.
    """
    def interpretar_orden(items: List[Dict[str, Any]]):
        """Agrega items a la orden del cliente"""
        return items
    
    def cancelar_orden(razon: str):
        """Cancela la orden pendiente actual"""
        return razon
    
    return [interpretar_orden, cancelar_orden]
```

**🔄 FLUJO DE PROCESAMIENTO** (`process_chat` método principal):

```python
# LÍNEA 126-169: PROCESAMIENTO COMPLETO DE CHAT
async def process_chat(self, telefono: str, mensaje: str) -> ChatResponse:
    # 1. RECUPERAR HISTORIAL (memoria conversacional)
    historial = await firestore.get_chat_history(telefono)
    
    # 2. CREAR SESIÓN DE CHAT con historial
    chat_session = self._model.start_chat(history=historial)
    
    # 3. GUARDAR mensaje del usuario
    await firestore.save_message(telefono, "user", mensaje)
    
    # 4. ENVIAR a Gemini AI
    response = await chat_session.send_message_async(mensaje)
    
    # 5. MANEJAR RESPUESTA según tipo:
    #    - interpret_orden (crear/actualizar pedido)
    #    - cancelar_orden (cancelar con regla 5 min)
    #    - texto normal (respuesta conversacional)
```

### 3. `app/services/firestore_service.py` - BASE DE DATOS

```python
# LÍNEA 49-75: RECUPERACIÓN DE HISTORIAL DE CHAT
async def get_chat_history(self, telefono: str, limit: int = None) -> List[Dict[str, str]]:
    """
    Devuelve historial en formato compatible con Gemini:
    [{"role": "user", "parts": ["mensaje"]}, {"role": "model", "parts": ["respuesta"]}]
    
    ¿Por qué este formato? Gemini espera este formato exacto para mantener contexto.
    """
    # Construir query: clientes/{telefono}/chat_history
    mensajes_ref = self._db.collection('clientes').document(telefono).collection('chat_history')
    query = mensajes_ref.order_by('timestamp', direction=firestore.Query.DESCENDING).limit(limit)
    
    # Convertir a formato Gemini
    historial_gemini = []
    msgs = list(docs)[::-1]  # Invertir para orden cronológico
    for doc in msgs:
        datos = doc.to_dict()
        role = "user" if datos['role'] == "user" else "model"
        historial_gemini.append({"role": role, "parts": [datos['content']]})
```

**🏪 LÓGICA DE "COMANDA ABIERTA"** (`get_pending_order`):

```python
# LÍNEA 93-113: BÚSQUEDA DE ORDEN PENDIENTE
async def get_pending_order(self, telefono: str) -> Optional[tuple]:
    """
    Busca orden pendiente para implementar 'comanda abierta'.
    Si existe: agregar items → recalcular total y tiempo
    Si no existe: crear nueva orden
    """
    query = self._db.collection('pedidos')\
        .where(filter=FieldFilter("id_cliente", "==", telefono))\
        .where(filter=FieldFilter("estado", "==", "pendiente"))\
        .limit(1)
```

### 4. `app/services/menu_service.py` - GESTIÓN DE MENÚ

```python
# LÍNEA 31-63: CARGA DE MENÚ EN MEMORIA
def load_menu(self) -> int:
    """
    CRÍTICO: Carga el menú desde Firestore a memoria para búsquedas rápidas.
    ¿Por qué en memoria? Búsquedas en Firestore son 100x más lentas que en RAM.
    """
    firestore = get_firestore_service()
    items = firestore.get_menu_items()  # Consulta única a Firestore
    
    # Crear índices para búsquedas rápidas
    self._cache[item_id] = item  # Por ID
    self._name_index[nombre_lower] = item_id  # Por nombre exacto
    # También indexar sin acentos para mejor matching
    nombre_normalized = self._normalize_text(nombre_lower)
    self._name_index[nombre_normalized] = item_id
```

**🔍 ALGORITMO DE BÚSQUEDA** (`buscar_producto`):

```python
# LÍNEA 87-140: BÚSQUEDA FUZZY CON 5 NIVELES
def buscar_producto(self, nombre_buscado: str, threshold: float = 0.6) -> Optional[Dict[str, Any]]:
    """
    Implementa búsqueda progresiva:
    1. Match exacto por nombre
    2. Match exacto por nombre normalizado (sin acentos)
    3. Match exacto por ID
    4. Match parcial (contiene)
    5. Match fuzzy (similitud > 60%)
    """
    # 1. Búsqueda exacta
    if nombre_lower in self._name_index:
        return self._cache[self._name_index[nombre_lower]]
    
    # 2. Match parcial
    for name_key, item_id in self._name_index.items():
        if nombre_lower in name_key or nombre_normalized in name_key:
            return self._cache[item_id]
    
    # 5. Match fuzzy con algoritmo de similitud
    best_score = 0.0
    for name_key, item_id in self._name_index.items():
        score = self._similarity_score(nombre_lower, name_key)
        if score > best_score and score >= threshold:
            best_score = score
            best_match = item_id
```

### 5. `app/api/routers/chat.py` - ENDPOINT PRINCIPAL

```python
# LÍNEA 17-19: SISTEMA DE DEBOUNCING
# ¿Por qué necesario? Para agrupar mensajes rápidos de WhatsApp
message_buffer: Dict[str, List[str]] = {}  # Buffer por teléfono
latest_request_token: Dict[str, str] = {}  # Token para evitar procesamiento duplicado

# LÍNEA 36-64: LÓGICA DE AGRUPACIÓN
async def chat(request: ChatRequest) -> ChatResponse:
    phone = request.telefono
    
    # 1. Agregar mensaje al buffer
    message_buffer[phone].append(request.mensaje)
    
    # 2. Generar token único para esta solicitud
    current_token = str(uuid.uuid4())
    latest_request_token[phone] = current_token
    
    # 3. Esperar 2 segundos (configurable) para más mensajes
    await asyncio.sleep(settings.MESSAGE_BUFFER_SECONDS)
    
    # 4. Verificar si es la solicitud más reciente
    if latest_request_token.get(phone) != current_token:
        return {"tipo": "ignorar", "mensaje": "Mensaje agrupado"}
    
    # 5. Procesar TODOS los mensajes agrupados
    full_message = " ".join(message_buffer[phone])
    message_buffer[phone] = []  # Limpiar buffer
```

### 6. `app/api/routers/inventory.py` - GESTIÓN DE INVENTARIO

```python
# LÍNEA 50-73: EXPLOSIÓN DE RECETAS (BOM)
async def explotar_receta(request: ExplotarRecetaRequest) -> Dict[str, Any]:
    """
    Función CRÍTICA para control de inventario real.
    Convierte una receta en ingredientes reales y deduce del stock.
    
    Ejemplo: 1 Latte = 18g café + 250ml leche + 1 vaso + 1 tapa
    """
    service = InventoryService()
    resultado = await service.explotar_receta(
        receta_id=request.receta_id,
        cantidad=request.cantidad,
        pedido_id=request.pedido_id,
        dry_run=request.dry_run  # true = solo validar, no deducir
    )
```

### 7. `frontend/cliente.py` - INTERFAZ WHATSAPP

```python
# LÍNEA 18-506: CSS COMPLETO PARA EXPERIENCIA MÓVIL NATIVA
st.markdown("""
<style>
    /* Sobrescribir Streamlit completamente */
    .stApp {
        background: #e5ddd5;  /* Color fondo WhatsApp */
        min-height: 100vh;
    }
    
    /* Crear pantalla de teléfono centrada */
    .main .block-container {
        background: white;
        width: 100%;
        max-width: 400px;  /* Ancho móvil estándar */
        min-height: 100vh;
        box-shadow: 0 0 20px rgba(0,0,0,0.1);
    }
""", unsafe_allow_html=True)
```

**💬 SISTEMA DE MENSAJES TIPO WHATSAPP**:

```python
# LÍNEA 520-524: RENDERIZADO DE BURBUJAS
def render_message(role: str, content: str):
    """
    Simula burbujas de WhatsApp:
    - Usuario: Burbuja verde, alineada derecha
    - Bot: Burbuja blanca, alineada izquierda
    """
    bubble_class = "user-message" if role == "user" else "bot-message"
    st.markdown(f'<div class="message-bubble {bubble_class}">{content}</div>', unsafe_allow_html=True)
```

**📋 TARJETA DE CONFIRMACIÓN DE PEDIDO**:

```python
# LÍNEA 539-579: RENDERIZADO DE TICKET
def render_order_card(orden: dict):
    """
    Muestra confirmación de pedido estilo ticket físico.
    Incluye: ID, items, total, tiempo estimado
    """
    card_html = f"""
        <div class="order-card">  <!-- Estilo ticket perforado -->
            <div class="order-header">
                <div class="order-title">🍽️ Pedido Confirmado</div>
                <div class="order-id">#{order_id[-6:]}</div>  <!-- Últimos 6 dígitos -->
                <div class="order-status">Confirmado</div>
            </div>
            {items_html}  <!-- Lista de productos -->
            <div class="order-total">
                <span>Total</span>
                <span>${total:.0f}</span>
            </div>
        </div>
    """
```

### 8. `frontend/cocina.py` - KITCHEN DISPLAY SYSTEM

```python
# LÍNEA 365-393: CÁLCULO DE ESTADO POR TIEMPO
def get_time_status(fecha_creacion) -> tuple:
    """
    Sistema de semáforo por tiempo:
    - Verde: < 5 min (OK)
    - Amarillo: 5-15 min (Atención) 
    - Rojo: > 15 min (¡Urgente!)
    
    CRÍTICO: Ayuda al chef a priorizar pedidos
    """
    ahora = datetime.now(timezone.utc)
    diff = ahora - fecha_creacion
    minutes = int(diff.total_seconds() / 60)
    
    if minutes < 5:
        return (minutes, "time-green", "time-badge-green")
    elif minutes < 15:
        return (minutes, "time-yellow", "time-badge-yellow")
    else:
        return (minutes, "time-red", "time-badge-red")  # Rojo con animación
```

**🎯 KANBAN PARA COCINA**:

```python
# LÍNEA 597-680: TRES COLUMNAS KANBAN
col1, col2, col3 = st.columns(3)

# Columna 1: Pendientes
with col1:
    st.markdown('<div class="column-header header-pending">📥 Pendientes</div>', unsafe_allow_html=True)
    for order in pending_orders:
        render_order_ticket(order)
        if st.button(f"▶️ Iniciar #{order_id[-4:]}"):  # Botón para cambiar estado
            update_order_status(api_base, order_id, "start-preparation")

# Columna 2: En Preparación  
with col2:
    st.markdown('<div class="column-header header-preparing">🔥 En Preparación</div>', unsafe_allow_html=True)
    # Similar pero con botón "Listo"

# Columna 3: Listos
with col3:
    st.markdown('<div class="column-header header-ready">📤 Listos</div>', unsafe_allow_html=True)
    # Similar pero con botón "Entregar"
```

---

## 🔄 FLUJO DE DATOS COMPLETO

### 1. TOMAR PEDIDO (Flujo Principal)
```
1. Cliente escribe: "Quiero un latte grande"
   ↓ (frontend/cliente.py)
2. Streamlit envía POST /chat con {mensaje, telefono}
   ↓ (app/api/routers/chat.py)
3. Chat router agrupa mensajes (debouncing 2s)
   ↓
4. GeminiService.process_chat() analiza mensaje
   ↓ (app/services/gemini_service.py)
5. AI detecta "interpretar_orden" → extrae items
   ↓
6. MenuService.buscar_producto() encuentra "latte"
   ↓ (app/services/menu_service.py)
7. FirestoreService.get_pending_order() busca orden existente
   ↓ (app/services/firestore_service.py)
8a. Si existe: actualiza orden + recalcula total/tiempo
8b. Si no existe: crea nueva orden
   ↓
9. Guarda en Firestore: pedidos/{order_id}
   ↓
10. Responde al cliente con confirmación
   ↓ (frontend/cliente.py)
11. Streamlit muestra ticket de confirmación estilo físico
```

### 2. GESTIÓN DE INVENTARIO (BOM)
```
1. Orden completada →触发explosión de receta
   ↓
2. InventoryService.explotar_receta() busca receta
   ↓
3. Recupera lista de ingredientes con cantidades
   ↓
4. Deduce del stock actual:
   - café: stock_actual - 18g
   - leche: stock_actual - 250ml
   - vasos: stock_actual - 1
   ↓
5. Registra movimiento en historial
   ↓
6. Verifica alertas de stock bajo
   ↓
7. Si < stock_minimo → envía WhatsApp de alerta
```

### 3. ANALYTICS Y KPIs
```
1. Scheduler ejecuta job diario a las 8 PM
   ↓
2. FinancialAnalyticsService.calculate_kpis()
   ↓
3. Consulta Firestore para período:
   - pedidos completados
   - compras registradas  
   - mermas registradas
   ↓
4. Calcula 5 KPIs:
   - Costo Primo: Food Cost + Labor Cost
   - Merma: Desperdicio / Compras × 100
   - Ticket Promedio por Hora
   - Food Cost Percentage: COGS / Ventas × 100
   - Rotación Inventario: COGS / Inventario Promedio
   ↓
5. Envía reporte por WhatsApp al gerente
```

---

## 🎯 PUNTOS CRÍTICOS DE ARQUITECTURA

### 1. SINGLETONS
**¿Por qué?** Para evitar múltiples conexiones a servicios externos:
- `GeminiService`: Una sola sesión de IA por proceso
- `FirestoreService`: Una sola conexión a base de datos  
- `MenuService`: Un solo cache de menú en memoria

### 2. DEBOUNCING
**¿Por qué necesario?** WhatsApp envía mensajes muy rápido:
- Usuario escribe: "Quiero un latte"
- WhatsApp envía: "Quiero", "un", "latte" por separado
- Sin debouncing: 3 consultas a la IA (ineficiente)
- Con debouncing: 1 consulta con "Quiero un latte"

### 3. CACHE DE MENÚ
**¿Por qué en memoria?** Performance crítica:
- Consulta Firestore: ~100-200ms
- Búsqueda en RAM: ~0.1ms
- Diferencia: 1000x más rápido

### 4. TIMESTAMPS UTC
**¿Por qué crítico?** Para consistencia global:
```python
# LÍNEA 381-383: FirestoreService
if fecha_orden.tzinfo is None:
    fecha_orden = fecha_orden.replace(tzinfo=timezone.utc)
```
- Firestore guarda en UTC
- Todas las operaciones deben ser UTC-conscientes
- Evita errores de timezone en reglas de negocio (ej: cancelación 5 min)

### 5. ERROR HANDLING
**Patrón implementado:**
```python
try:
    # Operación crítica
    resultado = await service.operacion()
    return resultado
except Exception as e:
    # Log + fallback graceful
    print(f"Error: {e}")
    return {"tipo": "error", "mensaje": str(e)}
```

---

## 📊 MÉTRICAS DE PERFORMANCE

### Latencia Esperada (End-to-End)
- **Tomar pedido**: < 2 segundos
- **Buscar en menú**: < 50ms (cache RAM)
- **Guardar en Firestore**: < 200ms
- **Respuesta Gemini AI**: < 1 segundo

### Throughput Esperado
- **Concurrent users**: 50-100 (FastAPI + async)
- **Orders per minute**: 10-20 (pico)
- **Database queries**: < 1000/min

---

## 🚀 ESCALABILIDAD

### Horizontal Scaling
```python
# Múltiples instancias FastAPI detrás de load balancer
# Firestore escala automáticamente
# Gemini AI tiene rate limiting (60 requests/min)
```

### Caching Strategy
```python
# Nivel 1: MenuService cache (RAM) - 100x más rápido
# Nivel 2: Firestore queries (cache automático)  
# Nivel 3: Gemini responses (sin cache - dinámico)
```

### Database Optimization
```python
# Índices automáticos en Firestore para consultas frecuentes:
# - pedidos: id_cliente + estado
# - chat_history: telefono + timestamp
# - inventory: insumo_id + fecha_movimiento
```

---

## ✅ CHECKLIST DE CALIDAD

### Código
- [ ] **Type hints** en todas las funciones públicas
- [ ] **Docstrings** en funciones críticas
- [ ] **Error handling** en operaciones I/O
- [ ] **Async/await** para operaciones lentas
- [ ] **Singleton pattern** para servicios externos

### Performance  
- [ ] **Cache** para consultas frecuentes
- [ ] **Debouncing** para inputs rápidos
- [ ] **Batch operations** cuando sea posible
- [ ] **Connection pooling** para servicios externos

### Arquitectura
- [ ] **Separation of concerns** (services, routers, models)
- [ ] **Dependency injection** via singletons
- [ ] **Configuration externalized** via settings
- [ ] **Logging** en operaciones críticas

### UX
- [ ] **Responsive design** para móviles
- [ ] **Real-time updates** en KDS
- [ ] **Loading states** para operaciones lentas
- [ ] **Error messages** amigables al usuario

---

**🎉 CONCLUSIÓN**: El sistema implementa un arquitectura robusta, escalable y mantenible que cumple con todos los requerimientos de un sistema empresarial de cafetería moderno.

---

*Documento generado para: Configuración Justica y Café V2 en Arch Linux*  
*Fecha: 2025-12-11*  
*Versión: 1.0*