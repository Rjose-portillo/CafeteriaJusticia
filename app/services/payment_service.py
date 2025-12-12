"""
Payment Service for Justicia y Café V2
Integrates with Stripe (international) and Conekta (Mexico).
"""
from typing import Dict, Any, Optional
from decimal import Decimal
import os
import stripe

from app.services.firestore_service import FirestoreService


class PaymentService:
    """
    Multi-provider payment service.
    
    Providers:
    - Stripe (international, credit/debit cards)
    - Conekta (Mexico-specific, OXXO, SPEI)
    """
    
    def __init__(self):
        self.db = FirestoreService()
        
        # Stripe configuration
        self.stripe_secret = os.getenv("STRIPE_SECRET_KEY", "")
        if self.stripe_secret:
            stripe.api_key = self.stripe_secret
        
        # Conekta configuration
        self.conekta_private_key = os.getenv("CONEKTA_PRIVATE_KEY", "")
        
        # Base URL for webhooks
        self.base_url = os.getenv("BASE_URL", "http://localhost:8000")
    
    # ============================================
    # STRIPE INTEGRATION
    # ============================================
    
    async def create_stripe_payment_intent(
        self,
        amount: float,
        currency: str = "mxn",
        pedido_id: str = None,
        customer_email: Optional[str] = None,
        description: str = "Pedido Justicia y Café"
    ) -> Dict[str, Any]:
        """
        Create a Stripe PaymentIntent.
        
        Args:
            amount: Amount in MXN (will be converted to centavos)
            currency: Currency code (mxn, usd, etc.)
            pedido_id: Order ID for tracking
            customer_email: Customer email (optional)
            description: Payment description
        
        Returns:
            Dict with client_secret and payment_intent_id
        """
        if not self.stripe_secret:
            return {
                "exito": False,
                "error": "Stripe no configurado (falta STRIPE_SECRET_KEY)"
            }
        
        try:
            # Convert to smallest currency unit (centavos)
            amount_cents = int(amount * 100)
            
            # Create PaymentIntent
            payment_intent = stripe.PaymentIntent.create(
                amount=amount_cents,
                currency=currency.lower(),
                description=description,
                metadata={
                    "pedido_id": pedido_id or "N/A",
                    "source": "justicia_y_cafe"
                },
                receipt_email=customer_email,
                automatic_payment_methods={
                    "enabled": True,
                }
            )
            
            return {
                "exito": True,
                "client_secret": payment_intent.client_secret,
                "payment_intent_id": payment_intent.id,
                "amount": amount,
                "currency": currency,
                "status": payment_intent.status
            }
            
        except stripe.error.StripeError as e:
            return {
                "exito": False,
                "error": f"Error Stripe: {str(e)}"
            }
        except Exception as e:
            return {
                "exito": False,
                "error": f"Error inesperado: {str(e)}"
            }
    
    async def confirm_stripe_payment(self, payment_intent_id: str) -> Dict[str, Any]:
        """
        Confirm a Stripe payment and update order.
        
        Args:
            payment_intent_id: Stripe PaymentIntent ID
        
        Returns:
            Dict with confirmation status
        """
        if not self.stripe_secret:
            return {
                "exito": False,
                "error": "Stripe no configurado"
            }
        
        try:
            # Retrieve PaymentIntent
            payment_intent = stripe.PaymentIntent.retrieve(payment_intent_id)
            
            # Check status
            if payment_intent.status == "succeeded":
                # Update order in Firestore
                pedido_id = payment_intent.metadata.get("pedido_id")
                if pedido_id and pedido_id != "N/A":
                    await self.db.update_document(
                        "pedidos",
                        pedido_id,
                        {
                            "metodo_pago": "stripe",
                            "pago_confirmado": True,
                            "stripe_payment_intent": payment_intent_id,
                            "monto_pagado": payment_intent.amount / 100
                        }
                    )
                
                return {
                    "exito": True,
                    "estado": "succeeded",
                    "pedido_id": pedido_id,
                    "monto": payment_intent.amount / 100
                }
            else:
                return {
                    "exito": False,
                    "estado": payment_intent.status,
                    "error": "Pago no completado"
                }
                
        except Exception as e:
            return {
                "exito": False,
                "error": str(e)
            }
    
    # ============================================
    # CONEKTA INTEGRATION (MEXICO)
    # ============================================
    
    async def create_conekta_order(
        self,
        amount: float,
        pedido_id: str,
        customer_name: str,
        customer_email: str,
        customer_phone: str,
        payment_method: str = "card"
    ) -> Dict[str, Any]:
        """
        Create a Conekta order.
        
        Args:
            amount: Amount in MXN
            pedido_id: Order ID
            customer_name: Customer name
            customer_email: Customer email
            customer_phone: Customer phone
            payment_method: card, oxxo_cash, spei
        
        Returns:
            Dict with order details and payment link
        """
        if not self.conekta_private_key:
            return {
                "exito": False,
                "error": "Conekta no configurado (falta CONEKTA_PRIVATE_KEY)"
            }
        
        try:
            import httpx
            
            # Convert to centavos
            amount_cents = int(amount * 100)
            
            # Prepare payload
            payload = {
                "currency": "MXN",
                "customer_info": {
                    "name": customer_name,
                    "email": customer_email,
                    "phone": customer_phone
                },
                "line_items": [
                    {
                        "name": f"Pedido #{pedido_id}",
                        "unit_price": amount_cents,
                        "quantity": 1
                    }
                ],
                "charges": [
                    {
                        "payment_method": {
                            "type": payment_method
                        }
                    }
                ],
                "metadata": {
                    "pedido_id": pedido_id
                }
            }
            
            # Call Conekta API
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    "https://api.conekta.io/orders",
                    json=payload,
                    headers={
                        "Authorization": f"Bearer {self.conekta_private_key}",
                        "Accept": "application/vnd.conekta-v2.0.0+json",
                        "Content-Type": "application/json"
                    }
                )
                
                if response.status_code in [200, 201]:
                    data = response.json()
                    
                    # Get payment URL based on method
                    payment_url = None
                    if payment_method == "oxxo_cash":
                        payment_url = data["charges"]["data"][0]["payment_method"].get("reference")
                    elif payment_method == "card":
                        payment_url = data["charges"]["data"][0]["payment_method"].get("url")
                    
                    return {
                        "exito": True,
                        "order_id": data["id"],
                        "payment_url": payment_url,
                        "payment_method": payment_method,
                        "amount": amount,
                        "status": data["payment_status"]
                    }
                else:
                    error_data = response.json()
                    return {
                        "exito": False,
                        "error": error_data.get("message", "Error de Conekta")
                    }
                    
        except Exception as e:
            return {
                "exito": False,
                "error": f"Error Conekta: {str(e)}"
            }
    
    # ============================================
    # GENERIC PAYMENT LINK GENERATOR
    # ============================================
    
    async def generate_payment_link(
        self,
        pedido_id: str,
        amount: float,
        provider: str = "stripe",
        customer_email: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Generate a universal payment link for a customer.
        
        Args:
            pedido_id: Order ID
            amount: Amount in MXN
            provider: stripe or conekta
            customer_email: Customer email
        
        Returns:
            Dict with payment URL
        """
        if provider == "stripe":
            result = await self.create_stripe_payment_intent(
                amount=amount,
                pedido_id=pedido_id,
                customer_email=customer_email
            )
            
            if result["exito"]:
                # Generate Stripe Checkout URL (simplified)
                payment_url = f"{self.base_url}/pay/stripe?client_secret={result['client_secret']}"
                return {
                    "exito": True,
                    "payment_url": payment_url,
                    "provider": "stripe",
                    "amount": amount
                }
            return result
        
        elif provider == "conekta":
            return {
                "exito": False,
                "error": "Conekta requiere más información del cliente"
            }
        
        else:
            return {
                "exito": False,
                "error": f"Proveedor desconocido: {provider}"
            }
    
    # ============================================
    # REFUNDS
    # ============================================
    
    async def refund_stripe_payment(
        self,
        payment_intent_id: str,
        amount: Optional[float] = None,
        reason: str = "requested_by_customer"
    ) -> Dict[str, Any]:
        """
        Refund a Stripe payment.
        
        Args:
            payment_intent_id: Stripe PaymentIntent ID
            amount: Amount to refund (None = full refund)
            reason: Reason for refund
        
        Returns:
            Dict with refund status
        """
        if not self.stripe_secret:
            return {
                "exito": False,
                "error": "Stripe no configurado"
            }
        
        try:
            refund_data = {
                "payment_intent": payment_intent_id,
                "reason": reason
            }
            
            if amount:
                refund_data["amount"] = int(amount * 100)
            
            refund = stripe.Refund.create(**refund_data)
            
            return {
                "exito": True,
                "refund_id": refund.id,
                "amount": refund.amount / 100,
                "status": refund.status
            }
            
        except Exception as e:
            return {
                "exito": False,
                "error": str(e)
            }
