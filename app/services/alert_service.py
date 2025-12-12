"""
Alert Service for Justicia y Café V2
Handles multi-channel notifications (WhatsApp, Email, Dashboard).
Integrates with WhatsApp Cloud API (Meta Business Platform).
"""
from typing import List, Dict, Any, Optional
from datetime import datetime, timezone
import httpx
import os

from app.services.firestore_service import FirestoreService


class AlertService:
    """
    Multi-channel alert system.
    Priority: WhatsApp > Email > Dashboard
    
    WhatsApp Integration:
    Uses Meta's WhatsApp Cloud API (official, no Twilio needed for production).
    Requires: Business phone number verified with Meta.
    """
    
    def __init__(self):
        self.db = FirestoreService()
        
        # WhatsApp Cloud API config (Meta Business Platform)
        self.whatsapp_config = {
            "access_token": os.getenv("WHATSAPP_ACCESS_TOKEN", ""),
            "phone_number_id": os.getenv("WHATSAPP_PHONE_NUMBER_ID", ""),
            "business_account_id": os.getenv("WHATSAPP_BUSINESS_ACCOUNT_ID", ""),
            "webhook_verify_token": os.getenv("WHATSAPP_WEBHOOK_TOKEN", "justicia_cafe_2024"),
            "recipient_numbers": os.getenv("ALERT_PHONE_NUMBERS", "").split(",")
        }
        
        self.whatsapp_api_url = f"https://graph.facebook.com/v18.0/{self.whatsapp_config['phone_number_id']}/messages"
    
    # ============================================
    # STOCK ALERTS
    # ============================================
    
    async def send_stock_alert(self, alertas: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Send consolidated stock alerts via WhatsApp.
        
        Args:
            alertas: List of stock alerts from InventoryService
        
        Returns:
            Dict with send status
        """
        if not alertas:
            return {"enviado": False, "motivo": "No hay alertas"}
        
        # Build message
        mensaje = "🚨 *ALERTA DE INVENTARIO* 🚨\n\n"
        mensaje += f"📅 {datetime.now().strftime('%d/%m/%Y %H:%M')}\n\n"
        
        criticos = [a for a in alertas if a["criticidad"] == "CRÍTICO"]
        bajos = [a for a in alertas if a["criticidad"] == "BAJO"]
        
        if criticos:
            mensaje += "🔴 *CRÍTICO (Stock Agotado):*\n"
            for alerta in criticos:
                mensaje += f"❌ {alerta['nombre']}: {alerta['stock_actual']} {alerta['unidad']}\n"
                mensaje += f"   Proveedor: {alerta['proveedor']}\n\n"
        
        if bajos:
            mensaje += "🟡 *BAJO (Por debajo del mínimo):*\n"
            for alerta in bajos:
                mensaje += f"⚠️ {alerta['nombre']}: {alerta['stock_actual']}/{alerta['stock_minimo']} {alerta['unidad']}\n"
        
        mensaje += "\n📊 Revisa el inventario en el dashboard"
        
        # Send via WhatsApp
        resultado = await self._send_whatsapp_message(mensaje)
        
        # Log alert
        await self.db.set_document(
            "alertas_inventario",
            f"ALERT-{datetime.now(timezone.utc).isoformat()}",
            {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "alertas": alertas,
                "enviada_whatsapp": resultado["enviado"],
                "error": resultado.get("error")
            }
        )
        
        return resultado
    
    async def send_daily_report(self, kpis: Dict[str, Any]) -> Dict[str, Any]:
        """
        Send daily financial report via WhatsApp.
        
        Args:
            kpis: KPI data from FinancialAnalyticsService
        
        Returns:
            Dict with send status
        """
        fecha = datetime.now().strftime("%d/%m/%Y")
        
        mensaje = f"📊 *REPORTE DIARIO - {fecha}*\n\n"
        
        # Sales and costs
        costo_primo = kpis["kpis"]["costo_primo"]
        food_cost = kpis["kpis"]["food_cost_percentage"]
        ticket = kpis["kpis"]["ticket_promedio_hora"]
        merma = kpis["kpis"]["merma"]
        
        mensaje += f"💰 *Ventas:* ${food_cost['ventas']:.2f}\n"
        mensaje += f"📈 *Food Cost:* {food_cost['porcentaje']:.1f}% "
        mensaje += f"({'✅' if food_cost['alerta'] == 'OK' else '⚠️'})\n"
        mensaje += f"🎟️ *Ticket Promedio:* ${ticket['promedio_global']:.2f}\n"
        mensaje += f"⚠️ *Merma:* ${merma['valor_total']:.2f} ({merma['porcentaje']:.1f}%)\n\n"
        
        # Peak hour
        hora_pico = ticket['hora_pico']
        mensaje += f"🔥 *Hora Pico:* {hora_pico['hora']} "
        mensaje += f"(${hora_pico['ventas']:.2f})\n\n"
        
        # Alerts
        alertas = []
        if costo_primo["alerta"] != "OK":
            alertas.append(f"⚠️ Costo Primo alto ({costo_primo['porcentaje']:.1f}%)")
        if food_cost["alerta"] != "OK":
            alertas.append(f"⚠️ Food Cost alto ({food_cost['porcentaje']:.1f}%)")
        if merma["alerta"] != "OK":
            alertas.append(f"⚠️ Merma alta ({merma['porcentaje']:.1f}%)")
        
        if alertas:
            mensaje += "*Alertas:*\n" + "\n".join(alertas)
        else:
            mensaje += "✅ Todo dentro de rangos normales"
        
        return await self._send_whatsapp_message(mensaje)
    
    # ============================================
    # WHATSAPP INTEGRATION (META CLOUD API)
    # ============================================
    
    async def _send_whatsapp_message(
        self,
        mensaje: str,
        recipient: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Send message via WhatsApp Cloud API.
        
        Args:
            mensaje: Message text (markdown supported)
            recipient: Phone number (defaults to config)
        
        Returns:
            Dict with send status
        """
        if not self.whatsapp_config["access_token"]:
            return {
                "enviado": False,
                "error": "WhatsApp no configurado (falta WHATSAPP_ACCESS_TOKEN)"
            }
        
        recipients = [recipient] if recipient else self.whatsapp_config["recipient_numbers"]
        
        if not recipients or recipients == [""]:
            return {
                "enviado": False,
                "error": "No hay destinatarios configurados"
            }
        
        resultados = []
        
        for numero in recipients:
            # Clean phone number (remove spaces, dashes)
            numero_limpio = numero.replace(" ", "").replace("-", "")
            
            # WhatsApp Cloud API payload
            payload = {
                "messaging_product": "whatsapp",
                "recipient_type": "individual",
                "to": numero_limpio,
                "type": "text",
                "text": {
                    "preview_url": False,
                    "body": mensaje
                }
            }
            
            headers = {
                "Authorization": f"Bearer {self.whatsapp_config['access_token']}",
                "Content-Type": "application/json"
            }
            
            try:
                async with httpx.AsyncClient(timeout=30.0) as client:
                    response = await client.post(
                        self.whatsapp_api_url,
                        json=payload,
                        headers=headers
                    )
                    
                    if response.status_code in [200, 201]:
                        data = response.json()
                        resultados.append({
                            "numero": numero_limpio,
                            "enviado": True,
                            "message_id": data.get("messages", [{}])[0].get("id")
                        })
                    else:
                        resultados.append({
                            "numero": numero_limpio,
                            "enviado": False,
                            "error": response.text
                        })
            except Exception as e:
                resultados.append({
                    "numero": numero_limpio,
                    "enviado": False,
                    "error": str(e)
                })
        
        enviados = sum(1 for r in resultados if r["enviado"])
        
        return {
            "enviado": enviados > 0,
            "total_enviados": enviados,
            "total_intentos": len(resultados),
            "detalles": resultados
        }
    
    # ============================================
    # WEBHOOK HANDLING (for receiving WhatsApp messages)
    # ============================================
    
    def verify_webhook(self, mode: str, token: str, challenge: str) -> Optional[str]:
        """
        Verify webhook for WhatsApp Cloud API setup.
        
        This is called by Meta when setting up the webhook.
        
        Args:
            mode: Should be "subscribe"
            token: Should match WHATSAPP_WEBHOOK_TOKEN
            challenge: Challenge string from Meta
        
        Returns:
            Challenge string if valid, None otherwise
        """
        if mode == "subscribe" and token == self.whatsapp_config["webhook_verify_token"]:
            return challenge
        return None
    
    async def handle_webhook_message(self, body: Dict[str, Any]) -> Dict[str, Any]:
        """
        Handle incoming WhatsApp message from webhook.
        
        This allows customers to order via WhatsApp directly.
        
        Args:
            body: Webhook payload from Meta
        
        Returns:
            Dict with processing result
        """
        try:
            # Extract message data
            entry = body.get("entry", [{}])[0]
            changes = entry.get("changes", [{}])[0]
            value = changes.get("value", {})
            messages = value.get("messages", [])
            
            if not messages:
                return {"procesado": False, "motivo": "No hay mensajes"}
            
            message = messages[0]
            from_number = message.get("from")
            message_type = message.get("type")
            
            # Text message
            if message_type == "text":
                text_body = message.get("text", {}).get("body", "")
                
                # Process with Gemini AI
                from app.services.gemini_service import GeminiService
                gemini = GeminiService()
                
                respuesta = await gemini.process_message(
                    session_id=from_number,
                    user_message=text_body
                )
                
                # Send response back
                await self._send_whatsapp_message(
                    respuesta.get("mensaje", "No pude procesar tu mensaje"),
                    recipient=from_number
                )
                
                return {
                    "procesado": True,
                    "from": from_number,
                    "mensaje": text_body
                }
            
            # Audio message (voice order)
            elif message_type == "audio":
                audio_id = message.get("audio", {}).get("id")
                
                # Download and process with Whisper
                from app.services.voice_service import VoiceOrderService
                voice_service = VoiceOrderService()
                
                # TODO: Download audio from Meta and process
                return {
                    "procesado": False,
                    "motivo": "Audio pendiente de implementación"
                }
            
            return {"procesado": False, "motivo": f"Tipo de mensaje no soportado: {message_type}"}
            
        except Exception as e:
            return {"procesado": False, "error": str(e)}
    
    # ============================================
    # SCHEDULED CHECKS
    # ============================================
    
    async def check_and_alert_daily(self) -> Dict[str, Any]:
        """
        Daily job: Check inventory and send alerts if needed.
        
        Should be called by APScheduler.
        
        Returns:
            Dict with check results
        """
        from app.services.inventory_service import InventoryService
        
        inv_service = InventoryService()
        alertas = await inv_service.check_stock_alerts()
        
        resultado = {"alertas_encontradas": len(alertas)}
        
        if alertas:
            resultado["envio"] = await self.send_stock_alert(alertas)
        
        return resultado
