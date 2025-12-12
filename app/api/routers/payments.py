"""
Payment API Routes for Justicia y Café V2
Handles payment processing with Stripe and Conekta.
"""
from fastapi import APIRouter, HTTPException
from typing import Optional
from pydantic import BaseModel, Field

from app.services.payment_service import PaymentService


router = APIRouter(prefix="/payments", tags=["Payments"])


# ============================================
# REQUEST MODELS
# ============================================

class CreatePaymentRequest(BaseModel):
    """Request to create a payment."""
    pedido_id: str
    amount: float = Field(gt=0, description="Amount in MXN")
    provider: str = Field(default="stripe", description="stripe or conekta")
    customer_email: Optional[str] = None


class ConfirmPaymentRequest(BaseModel):
    """Request to confirm a payment."""
    payment_intent_id: str


class RefundRequest(BaseModel):
    """Request to refund a payment."""
    payment_intent_id: str
    amount: Optional[float] = Field(None, description="Amount to refund (None = full)")
    reason: str = Field(default="requested_by_customer")


# ============================================
# ENDPOINTS
# ============================================

@router.post("/create")
async def create_payment(request: CreatePaymentRequest):
    """
    Create a payment link for a customer.
    
    Supports:
    - Stripe (international cards)
    - Conekta (Mexico: cards, OXXO, SPEI)
    
    Returns payment URL that customer can use to complete payment.
    """
    service = PaymentService()
    
    resultado = await service.generate_payment_link(
        pedido_id=request.pedido_id,
        amount=request.amount,
        provider=request.provider,
        customer_email=request.customer_email
    )
    
    if not resultado["exito"]:
        raise HTTPException(status_code=400, detail=resultado)
    
    return resultado


@router.post("/confirm")
async def confirm_payment(request: ConfirmPaymentRequest):
    """
    Confirm a Stripe payment.
    
    Called after customer completes payment on Stripe Checkout.
    Updates order status in database.
    """
    service = PaymentService()
    
    resultado = await service.confirm_stripe_payment(request.payment_intent_id)
    
    if not resultado["exito"]:
        raise HTTPException(status_code=400, detail=resultado)
    
    return resultado


@router.post("/refund")
async def refund_payment(request: RefundRequest):
    """
    Refund a payment.
    
    Supports:
    - Full refund (amount=None)
    - Partial refund (specify amount)
    """
    service = PaymentService()
    
    resultado = await service.refund_stripe_payment(
        payment_intent_id=request.payment_intent_id,
        amount=request.amount,
        reason=request.reason
    )
    
    if not resultado["exito"]:
        raise HTTPException(status_code=400, detail=resultado)
    
    return resultado


@router.get("/status/{payment_intent_id}")
async def get_payment_status(payment_intent_id: str):
    """
    Get current status of a payment.
    
    Useful for polling payment status from frontend.
    """
    import stripe
    import os
    
    stripe_secret = os.getenv("STRIPE_SECRET_KEY", "")
    if not stripe_secret:
        raise HTTPException(status_code=500, detail="Stripe no configurado")
    
    stripe.api_key = stripe_secret
    
    try:
        payment_intent = stripe.PaymentIntent.retrieve(payment_intent_id)
        
        return {
            "payment_intent_id": payment_intent.id,
            "status": payment_intent.status,
            "amount": payment_intent.amount / 100,
            "currency": payment_intent.currency,
            "created": payment_intent.created
        }
    except Exception as e:
        raise HTTPException(status_code=404, detail=f"Payment not found: {str(e)}")
