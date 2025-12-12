"""
Inventory API Routes for Justicia y Café V2
Handles inventory management, recipe costing, and stock alerts.
"""
from fastapi import APIRouter, HTTPException, status
from typing import Dict, Any, Optional
from pydantic import BaseModel, Field
from decimal import Decimal

from app.services.inventory_service import InventoryService


router = APIRouter(prefix="/inventory", tags=["Inventory"])


# ============================================
# REQUEST MODELS
# ============================================

class ExplotarRecetaRequest(BaseModel):
    """Request to explode a recipe (deduct ingredients)."""
    receta_id: str
    cantidad: int = Field(default=1, gt=0)
    pedido_id: Optional[str] = None
    dry_run: bool = Field(default=False, description="Validate without deducting stock")


class RegistrarCompraRequest(BaseModel):
    """Request to register a purchase."""
    insumo_id: str
    cantidad: float = Field(gt=0)
    costo_unitario: float = Field(gt=0)
    factura: str
    usuario: str = "ADMIN"
    proveedor: Optional[str] = None


class RegistrarMermaRequest(BaseModel):
    """Request to register waste."""
    insumo_id: str
    cantidad: float = Field(gt=0)
    motivo: str
    usuario: str = "ADMIN"


# ============================================
# ENDPOINTS
# ============================================

@router.post("/explotar-receta")
async def explotar_receta(request: ExplotarRecetaRequest) -> Dict[str, Any]:
    """
    Explode recipe into ingredients and deduct from inventory.
    
    This is automatically called when an order is completed.
    Use dry_run=true to validate without deducting stock.
    """
    service = InventoryService()
    
    resultado = await service.explotar_receta(
        receta_id=request.receta_id,
        cantidad=request.cantidad,
        pedido_id=request.pedido_id,
        dry_run=request.dry_run
    )
    
    if not resultado["exito"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=resultado
        )
    
    return resultado


@router.get("/alertas-stock")
async def get_alertas_stock() -> Dict[str, Any]:
    """
    Get current stock alerts (low/out of stock items).
    
    Returns list of ingredients below minimum levels.
    """
    service = InventoryService()
    alertas = await service.check_stock_alerts()
    
    return {
        "total_alertas": len(alertas),
        "alertas": alertas
    }


@router.post("/compra")
async def registrar_compra(request: RegistrarCompraRequest) -> Dict[str, Any]:
    """
    Register a purchase and update inventory using Weighted Average Cost.
    
    Automatically recalculates cost per unit using CPP formula.
    """
    service = InventoryService()
    
    resultado = await service.registrar_compra(
        insumo_id=request.insumo_id,
        cantidad=Decimal(str(request.cantidad)),
        costo_unitario=Decimal(str(request.costo_unitario)),
        factura=request.factura,
        usuario=request.usuario,
        proveedor=request.proveedor
    )
    
    if not resultado["exito"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=resultado
        )
    
    return resultado


@router.post("/merma")
async def registrar_merma(request: RegistrarMermaRequest) -> Dict[str, Any]:
    """
    Register waste/spoilage and deduct from inventory.
    
    Tracks value of waste for profitability analysis.
    """
    service = InventoryService()
    
    resultado = await service.registrar_merma(
        insumo_id=request.insumo_id,
        cantidad=Decimal(str(request.cantidad)),
        motivo=request.motivo,
        usuario=request.usuario
    )
    
    if not resultado["exito"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=resultado
        )
    
    return resultado


@router.get("/valor-total")
async def get_valor_inventario() -> Dict[str, Any]:
    """
    Calculate total inventory value.
    
    Returns total value and breakdown by category.
    """
    service = InventoryService()
    return await service.get_valor_inventario()
