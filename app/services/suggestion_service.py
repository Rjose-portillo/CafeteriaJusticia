"""
Smart Suggestion Service for Justicia y Café V2
Dynamic product recommendations based on context:
- Weather (temperature, rain)
- Time of day
- Customer history
- Inventory levels (move slow stock)
"""
from typing import List, Dict, Any, Optional
from datetime import datetime
import httpx
import os

from app.services.firestore_service import FirestoreService


class SmartSuggestionService:
    """
    Contextual product recommendation engine.
    
    Factors:
    1. Weather: Hot/cold/rainy conditions
    2. Time: Breakfast/lunch/dinner/late night
    3. Cart: Cross-selling opportunities
    4. Inventory: Promote items near expiration
    5. History: Customer preferences
    """
    
    def __init__(self):
        self.db = FirestoreService()
        self.weather_api_key = os.getenv("OPENWEATHER_API_KEY", "")
        self.weather_cache = {}
        self.cache_ttl = 3600  # 1 hour
    
    # ============================================
    # WEATHER INTEGRATION
    # ============================================
    
    async def get_current_weather(
        self,
        lat: float = 19.4326,  # CDMX
        lon: float = -99.1332
    ) -> Optional[Dict[str, Any]]:
        """
        Get current weather from OpenWeatherMap.
        
        Free tier: 1000 calls/day
        
        Args:
            lat: Latitude (default: CDMX)
            lon: Longitude
        
        Returns:
            Dict with weather data or None if error
        """
        cache_key = f"{lat},{lon}"
        
        # Check cache
        if cache_key in self.weather_cache:
            cached_data, timestamp = self.weather_cache[cache_key]
            if (datetime.now().timestamp() - timestamp) < self.cache_ttl:
                return cached_data
        
        if not self.weather_api_key:
            return None
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    "https://api.openweathermap.org/data/2.5/weather",
                    params={
                        "lat": lat,
                        "lon": lon,
                        "appid": self.weather_api_key,
                        "units": "metric",
                        "lang": "es"
                    },
                    timeout=5.0
                )
                
                if response.status_code == 200:
                    data = response.json()
                    weather = {
                        "temperatura": data["main"]["temp"],
                        "sensacion_termica": data["main"]["feels_like"],
                        "descripcion": data["weather"][0]["description"],
                        "lluvia": "rain" in data,
                        "humedad": data["main"]["humidity"],
                        "timestamp": datetime.now().timestamp()
                    }
                    
                    # Cache result
                    self.weather_cache[cache_key] = (weather, datetime.now().timestamp())
                    
                    return weather
        except Exception as e:
            print(f"Error getting weather: {e}")
        
        return None
    
    # ============================================
    # SUGGESTION GENERATION
    # ============================================
    
    async def generate_contextual_suggestions(
        self,
        session_id: str,
        productos_carrito: Optional[List[str]] = None
    ) -> List[Dict[str, Any]]:
        """
        Generate smart suggestions based on all context factors.
        
        Args:
            session_id: Customer ID
            productos_carrito: Items already in cart
        
        Returns:
            List of suggestion objects (max 2)
        """
        sugerencias = []
        
        # Get context data
        clima = await self.get_current_weather()
        hora_actual = datetime.now().hour
        
        if productos_carrito is None:
            productos_carrito = []
        
        # ============================================
        # RULE 1: WEATHER-BASED
        # ============================================
        if clima:
            temp = clima["temperatura"]
            
            if temp < 15:  # Cold
                sugerencias.append({
                    "tipo": "clima_frio",
                    "productos": ["Chocolate Caliente", "Cappuccino", "Chai Latte"],
                    "mensaje": f"🧥 Hace frío ({temp:.0f}°C), ¿qué tal algo calientito?",
                    "prioridad": 1,
                    "razon": "temperatura_baja"
                })
            elif temp > 28:  # Hot
                sugerencias.append({
                    "tipo": "clima_calor",
                    "productos": ["Cold Brew", "Frappuccino", "Limonada Fría"],
                    "mensaje": f"☀️ Con este calor ({temp:.0f}°C), te recomiendo algo fresco",
                    "prioridad": 1,
                    "razon": "temperatura_alta"
                })
            
            if clima["lluvia"]:
                sugerencias.append({
                    "tipo": "lluvia",
                    "productos": ["Pan Dulce", "Galletas", "Concha"],
                    "mensaje": "🌧️ Está lloviendo, ¿un panecito para acompañar?",
                    "prioridad": 2,
                    "razon": "clima_lluvia"
                })
        
        # ============================================
        # RULE 2: TIME-BASED
        # ============================================
        if 7 <= hora_actual <= 10:  # Breakfast
            sugerencias.append({
                "tipo": "hora_desayuno",
                "productos": ["Bagel", "Sandwich de Jamón", "Avena con Fruta"],
                "mensaje": "🌅 Buenos días, ¿ya desayunaste?",
                "prioridad": 1,
                "razon": "hora_desayuno"
            })
        elif 14 <= hora_actual <= 16:  # Lunch
            sugerencias.append({
                "tipo": "hora_comida",
                "productos": ["Ensalada César", "Wrap de Pollo", "Sopa del Día"],
                "mensaje": "🍽️ Hora de comer, tenemos opciones ligeras",
                "prioridad": 1,
                "razon": "hora_comida"
            })
        elif hora_actual >= 20:  # Night
            sugerencias.append({
                "tipo": "hora_noche",
                "productos": ["Té Relajante", "Leche con Miel", "Descafeinado"],
                "mensaje": "🌙 Ya es tarde, ¿algo sin cafeína?",
                "prioridad": 1,
                "razon": "hora_noche"
            })
        
        # ============================================
        # RULE 3: CART-BASED (Cross-selling)
        # ============================================
        if productos_carrito:
            # Check if they have coffee
            tiene_cafe = any(
                "café" in p.lower() or "latte" in p.lower() or "espresso" in p.lower()
                for p in productos_carrito
            )
            
            if tiene_cafe:
                sugerencias.append({
                    "tipo": "cross_sell",
                    "productos": ["Dona Glaseada", "Cookie Chispas Chocolate", "Croissant"],
                    "mensaje": "☕ Tu café va perfecto con...",
                    "prioridad": 3,
                    "razon": "cross_sell_cafe"
                })
        
        # ============================================
        # RULE 4: INVENTORY-BASED (Promote slow movers)
        # ============================================
        # TODO: Query inventory for items near expiration
        # This would require integration with inventory system
        
        # Sort by priority and return top 2
        sugerencias_ordenadas = sorted(sugerencias, key=lambda x: x["prioridad"])
        return sugerencias_ordenadas[:2]
    
    # ============================================
    # GEMINI INTEGRATION
    # ============================================
    
    async def get_context_for_gemini(
        self,
        session_id: str,
        productos_carrito: Optional[List[str]] = None
    ) -> str:
        """
        Generate context string to inject into Gemini prompt.
        
        This enhances the AI with contextual awareness.
        
        Args:
            session_id: Customer ID
            productos_carrito: Current cart items
        
        Returns:
            Formatted context string for Gemini
        """
        clima = await self.get_current_weather()
        sugerencias = await self.generate_contextual_suggestions(
            session_id,
            productos_carrito
        )
        
        contexto = "\n\n--- CONTEXTO PARA SUGERENCIAS ---\n"
        
        if clima:
            contexto += f"\nClima actual en CDMX:\n"
            contexto += f"- Temperatura: {clima['temperatura']:.0f}°C\n"
            contexto += f"- Condición: {clima['descripcion']}\n"
            contexto += f"- Lluvia: {'Sí' if clima['lluvia'] else 'No'}\n"
        
        if sugerencias:
            contexto += f"\nSugerencias prioritarias:\n"
            for s in sugerencias:
                productos_str = ", ".join(s['productos'])
                contexto += f"- {s['mensaje']}: {productos_str}\n"
        
        contexto += "\nINSTRUCCIÓN: Cuando el cliente termine su pedido principal, "
        contexto += "ofrécele SOLO UNA sugerencia de forma natural. "
        contexto += "Ejemplo: 'Por cierto, con este frío te vendría bien un chocolate caliente 🍫'\n"
        
        return contexto
