"""
Webhook Routes for External Integrations
Handles webhooks from WhatsApp, payment providers, etc.
"""
from fastapi import APIRouter, Request, Response, HTTPException, Query
from typing import Dict, Any
import logging

from app.services.alert_service import AlertService

router = APIRouter(prefix="/webhook", tags=["Webhooks"])
logger = logging.getLogger(__name__)


# ============================================
# WHATSAPP CLOUD API WEBHOOK
# ============================================

@router.get("/whatsapp")
async def verify_whatsapp_webhook(
    mode: str = Query(..., alias="hub.mode"),
    token: str = Query(..., alias="hub.verify_token"),
    challenge: str = Query(..., alias="hub.challenge")
):
    """
    Verify webhook for WhatsApp Cloud API setup.
    
    Meta calls this endpoint to verify your webhook URL.
    
    Args:
        mode: Should be "subscribe"
        token: Must match WHATSAPP_WEBHOOK_TOKEN
        challenge: Challenge string from Meta
    
    Returns:
        Challenge string if valid, 403 otherwise
    """
    logger.info(f"📞 Verificación de webhook WhatsApp: mode={mode}, token={token[:10]}...")
    
    alert_service = AlertService()
    challenge_response = alert_service.verify_webhook(mode, token, challenge)
    
    if challenge_response:
        logger.info("✅ Webhook verificado correctamente")
        return Response(content=challenge_response, media_type="text/plain")
    else:
        logger.warning("❌ Verificación de webhook falló")
        raise HTTPException(status_code=403, detail="Verification failed")


@router.post("/whatsapp")
async def handle_whatsapp_webhook(request: Request):
    """
    Handle incoming WhatsApp messages from webhook.
    
    Meta sends POST requests to this endpoint when:
    - Customer sends a message
    - Message status changes
    - Other WhatsApp events
    
    Returns:
        200 OK to acknowledge receipt
    """
    try:
        body = await request.json()
        logger.info(f"📨 Webhook WhatsApp recibido: {body.get('entry', [{}])[0].get('id', 'unknown')}")
        
        # Process message
        alert_service = AlertService()
        resultado = await alert_service.handle_webhook_message(body)
        
        if resultado.get("procesado"):
            logger.info(f"✅ Mensaje procesado de {resultado.get('from', 'unknown')}")
        else:
            logger.warning(f"⚠️ Mensaje no procesado: {resultado.get('motivo', 'unknown')}")
        
        # Always return 200 to Meta
        return {"status": "ok"}
        
    except Exception as e:
        logger.error(f"❌ Error procesando webhook WhatsApp: {e}")
        # Still return 200 to prevent retries
        return {"status": "error", "message": str(e)}


# ============================================
# PAYMENT WEBHOOKS (STRIPE)
# ============================================

@router.post("/stripe")
async def handle_stripe_webhook(request: Request):
    """
    Handle Stripe payment webhooks.
    
    Events:
    - payment_intent.succeeded
    - payment_intent.failed
    - charge.refunded
    
    Returns:
        200 OK
    """
    try:
        body = await request.json()
        event_type = body.get("type")
        
        logger.info(f"💳 Webhook Stripe: {event_type}")
        
        # Process based on event type
        if event_type == "payment_intent.succeeded":
            payment_intent = body.get("data", {}).get("object", {})
            pedido_id = payment_intent.get("metadata", {}).get("pedido_id")
            
            if pedido_id:
                # Update order status
                from app.services.firestore_service import FirestoreService
                db = FirestoreService()
                await db.update_document(
                    "pedidos",
                    pedido_id,
                    {
                        "metodo_pago": "stripe",
                        "pago_confirmado": True,
                        "stripe_payment_intent": payment_intent.get("id")
                    }
                )
                logger.info(f"✅ Pago confirmado para pedido {pedido_id}")
        
        elif event_type == "payment_intent.failed":
            payment_intent = body.get("data", {}).get("object", {})
            logger.warning(f"❌ Pago falló: {payment_intent.get('id')}")
        
        return {"status": "ok"}
        
    except Exception as e:
        logger.error(f"❌ Error procesando webhook Stripe: {e}")
        return {"status": "error", "message": str(e)}


# ============================================
# CONEKTA WEBHOOK (MEXICO)
# ============================================

@router.post("/conekta")
async def handle_conekta_webhook(request: Request):
    """
    Handle Conekta payment webhooks.
    
    Events:
    - order.paid
    - order.canceled
    - charge.refunded
    
    Returns:
        200 OK
    """
    try:
        body = await request.json()
        event_type = body.get("type")
        
        logger.info(f"💳 Webhook Conekta: {event_type}")
        
        if event_type == "order.paid":
            order_data = body.get("data", {}).get("object", {})
            pedido_id = order_data.get("metadata", {}).get("pedido_id")
            
            if pedido_id:
                from app.services.firestore_service import FirestoreService
                db = FirestoreService()
                await db.update_document(
                    "pedidos",
                    pedido_id,
                    {
                        "metodo_pago": "conekta",
                        "pago_confirmado": True,
                        "conekta_order_id": order_data.get("id")
                    }
                )
                logger.info(f"✅ Pago Conekta confirmado para pedido {pedido_id}")
        
        return {"status": "ok"}
        
    except Exception as e:
        logger.error(f"❌ Error procesando webhook Conekta: {e}")
        return {"status": "error", "message": str(e)}


# ============================================
# HEALTH CHECK FOR WEBHOOKS
# ============================================

@router.get("/health")
async def webhook_health():
    """Health check endpoint for webhook monitoring."""
    return {
        "status": "healthy",
        "webhooks": {
            "whatsapp": "configured",
            "stripe": "configured",
            "conekta": "configured"
        }
    }
