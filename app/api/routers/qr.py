"""
QR Code API Routes for Justicia y Café V2
Location tracking and onboarding system.
"""
from fastapi import APIRouter, HTTPException, Request, Query
from fastapi.responses import RedirectResponse, StreamingResponse
from typing import Dict, Any, Optional
from pydantic import BaseModel

from app.services.qr_service import QRService


router = APIRouter(prefix="/qr", tags=["QR System"])


class CreateQRRequest(BaseModel):
    """Request to create a new QR code."""
    ubicacion: str


# ============================================
# QR GENERATION
# ============================================

@router.post("/generate")
async def generate_qr(request: CreateQRRequest, http_request: Request) -> Dict[str, Any]:
    """
    Generate a unique QR code for a table/location.
    
    Args:
        ubicacion: Location name (e.g., "Mesa-01", "Barra-A")
    
    Returns:
        QR data including URL and image endpoint
    """
    service = QRService()
    base_url = str(http_request.base_url).rstrip('/')
    
    qr_data = await service.create_qr(
        ubicacion=request.ubicacion,
        base_url=base_url
    )
    
    return {
        "qr_id": qr_data.qr_id,
        "ubicacion": qr_data.ubicacion,
        "url": qr_data.url,
        "imagen_qr": f"{base_url}/qr/image/{qr_data.qr_id}",
        "created_at": qr_data.created_at.isoformat()
    }


# ============================================
# QR SCANNING
# ============================================

@router.get("/scan/{qr_id}")
async def scan_qr(
    qr_id: str,
    http_request: Request
) -> RedirectResponse:
    """
    Handle QR code scan.
    
    This is the endpoint the QR code points to.
    Validates QR, tracks scan, and redirects to chat interface.
    
    Args:
        qr_id: QR code ID
    
    Returns:
        Redirect to chat with location context
    """
    service = QRService()
    
    # Validate QR
    qr_data = await service.validate_qr(qr_id)
    if not qr_data:
        raise HTTPException(status_code=404, detail="QR inválido o expirado")
    
    # Increment counter
    await service.increment_scan(qr_id)
    
    # Log scan event
    await service.log_scan_event(
        qr_id=qr_id,
        ubicacion=qr_data.ubicacion
    )
    
    # Build chat URL with pre-fill
    base_url = str(http_request.base_url).rstrip('/')
    chat_url = f"{base_url}/chat?qr={qr_id}&loc={qr_data.ubicacion}"
    
    return RedirectResponse(url=chat_url, status_code=303)


# ============================================
# QR IMAGE
# ============================================

@router.get("/image/{qr_id}")
async def get_qr_image(qr_id: str) -> StreamingResponse:
    """
    Generate and return QR code PNG image.
    
    Args:
        qr_id: QR code ID
    
    Returns:
        PNG image
    """
    service = QRService()
    
    # Get QR data
    qr_data = await service.validate_qr(qr_id)
    if not qr_data:
        raise HTTPException(status_code=404, detail="QR no encontrado")
    
    # Generate image
    img_buffer = service.generate_qr_image(qr_data.url)
    
    return StreamingResponse(
        img_buffer,
        media_type="image/png",
        headers={
            "Content-Disposition": f"inline; filename=qr_{qr_id}.png"
        }
    )


# ============================================
# ANALYTICS
# ============================================

@router.get("/analytics/{qr_id}")
async def get_qr_analytics(qr_id: str) -> Dict[str, Any]:
    """
    Get analytics for a specific QR code/location.
    
    Returns:
        Analytics data including scans, conversions, and peak hours
    """
    service = QRService()
    return await service.get_location_analytics(qr_id)


@router.get("/list")
async def list_qr_codes(
    activo: Optional[bool] = Query(None, description="Filter by active status")
) -> Dict[str, Any]:
    """
    List all QR codes.
    
    Returns:
        List of QR codes with basic stats
    """
    from app.services.firestore_service import FirestoreService
    
    db = FirestoreService()
    filters = []
    
    if activo is not None:
        filters.append(("activo", "==", activo))
    
    qr_docs = await db.get_collection("qr_codes")
    
    # Filter if needed
    if filters:
        qr_docs = [doc for doc in qr_docs if doc.get("activo") == activo]
    
    return {
        "total": len(qr_docs),
        "qr_codes": qr_docs
    }
