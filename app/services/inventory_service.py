"""
Inventory Service for Justicia y Café V2
Handles inventory management, recipe costing, and Bill of Materials (BOM) explosion.
Implements Weighted Average Cost (CPP - Costo Promedio Ponderado) methodology.
"""
from typing import Dict, List, Optional, Any
from datetime import datetime, timezone
from decimal import Decimal
import uuid

from app.models.financial_models import (
    Insumo, Receta, ComponenteReceta, MovimientoInventario,
    TipoMovimiento, UnidadMedida, StockAlert
)
from app.services.firestore_service import FirestoreService


class InventoryService:
    """
    Core inventory management service.
    
    Key Features:
    - Recipe explosion (BOM) with automatic stock deduction
    - Weighted Average Cost calculation
    - Stock level monitoring and alerts
    - Inventory movement tracking
    - Purchase order management
    """
    
    def __init__(self):
        self.db = FirestoreService()
        self.collection_insumos = "insumos"
        self.collection_recetas = "recetas"
        self.collection_movimientos = "movimientos_inventario"
        self.collection_alertas = "alertas_stock"
    
    # ============================================
    # CORE: RECIPE EXPLOSION (BOM)
    # ============================================
    
    async def explotar_receta(
        self,
        receta_id: str,
        cantidad: int = 1,
        pedido_id: Optional[str] = None,
        dry_run: bool = False
    ) -> Dict[str, Any]:
        """
        Explode recipe into ingredients and deduct from inventory.
        This is the CRITICAL operation that happens on every sale.
        
        Process:
        1. Fetch recipe and validate
        2. Check ALL ingredients are available (atomic operation)
        3. If dry_run=False, deduct stock and create movement records
        4. Generate alerts for low stock
        
        Args:
            receta_id: Recipe to explode
            cantidad: Number of portions to produce
            pedido_id: Reference to order (for traceability)
            dry_run: If True, only validate without deducting stock
        
        Returns:
            Dict with success status, cost calculation, and alerts
        """
        # 1. Fetch recipe
        receta_doc = await self.db.get_document(self.collection_recetas, receta_id)
        if not receta_doc:
            return {
                "exito": False,
                "error": f"Receta {receta_id} no encontrada",
                "codigo": "RECETA_NO_ENCONTRADA"
            }
        
        receta = Receta(**receta_doc)
        
        if not receta.activa:
            return {
                "exito": False,
                "error": f"Receta {receta_id} está inactiva",
                "codigo": "RECETA_INACTIVA"
            }
        
        # 2. Validate ALL ingredients availability (BEFORE deducting anything)
        alertas = []
        insumos_disponibles = True
        validacion_insumos = []
        
        for componente in receta.componentes:
            insumo_doc = await self.db.get_document(
                self.collection_insumos,
                componente.insumo_id
            )
            
            if not insumo_doc:
                return {
                    "exito": False,
                    "error": f"Insumo {componente.insumo_id} no encontrado en inventario",
                    "codigo": "INSUMO_NO_ENCONTRADO"
                }
            
            insumo = Insumo(**insumo_doc)
            cantidad_requerida = componente.cantidad * Decimal(str(cantidad))
            
            # Check stock
            if insumo.stock_actual < cantidad_requerida:
                alertas.append({
                    "tipo": "ERROR",
                    "insumo": insumo.nombre,
                    "insumo_id": insumo.insumo_id,
                    "stock_actual": float(insumo.stock_actual),
                    "requerido": float(cantidad_requerida),
                    "faltante": float(cantidad_requerida - insumo.stock_actual),
                    "unidad": insumo.unidad_medida
                })
                insumos_disponibles = False
            elif insumo.stock_actual - cantidad_requerida < insumo.stock_minimo:
                # Will be below minimum after deduction
                alertas.append({
                    "tipo": "WARNING",
                    "insumo": insumo.nombre,
                    "insumo_id": insumo.insumo_id,
                    "mensaje": f"Stock bajará de nivel mínimo ({insumo.stock_minimo} {insumo.unidad_medida})",
                    "stock_resultante": float(insumo.stock_actual - cantidad_requerida),
                    "stock_minimo": float(insumo.stock_minimo)
                })
            
            validacion_insumos.append({
                "insumo_id": insumo.insumo_id,
                "nombre": insumo.nombre,
                "disponible": insumo.stock_actual >= cantidad_requerida,
                "stock_actual": float(insumo.stock_actual),
                "requerido": float(cantidad_requerida)
            })
        
        # If not all available, return error
        if not insumos_disponibles:
            return {
                "exito": False,
                "error": "Stock insuficiente para completar la receta",
                "codigo": "STOCK_INSUFICIENTE",
                "alertas": alertas,
                "validacion_insumos": validacion_insumos
            }
        
        # If dry run, stop here
        if dry_run:
            return {
                "exito": True,
                "dry_run": True,
                "receta": receta.nombre_producto,
                "cantidad_producida": cantidad,
                "costo_total": float(receta.costo_total_receta * Decimal(str(cantidad))),
                "alertas": alertas,
                "validacion_insumos": validacion_insumos
            }
        
        # 3. Deduct stock and create movement records
        movimientos = []
        costo_total = Decimal("0")
        
        for componente in receta.componentes:
            cantidad_descontar = componente.cantidad * Decimal(str(cantidad))
            
            # Create movement record
            movimiento = MovimientoInventario(
                movimiento_id=f"MOV-{uuid.uuid4().hex[:8].upper()}",
                tipo=TipoMovimiento.SALIDA,
                insumo_id=componente.insumo_id,
                cantidad=cantidad_descontar,
                unidad=componente.unidad,
                costo_unitario=componente.costo_unitario,
                costo_total=cantidad_descontar * componente.costo_unitario,
                referencia=pedido_id,
                motivo=f"Venta: {receta.nombre_producto} (x{cantidad})",
                usuario="SISTEMA",
                timestamp=datetime.now(timezone.utc)
            )
            
            # Save movement
            await self.db.set_document(
                self.collection_movimientos,
                movimiento.movimiento_id,
                movimiento.model_dump()
            )
            
            # Update stock
            insumo_actual = await self.db.get_document(
                self.collection_insumos,
                componente.insumo_id
            )
            nuevo_stock = Decimal(str(insumo_actual["stock_actual"])) - cantidad_descontar
            
            await self.db.update_document(
                self.collection_insumos,
                componente.insumo_id,
                {"stock_actual": float(nuevo_stock)}
            )
            
            movimientos.append(movimiento.model_dump())
            costo_total += movimiento.costo_total
        
        return {
            "exito": True,
            "receta": receta.nombre_producto,
            "cantidad_producida": cantidad,
            "costo_total": float(costo_total),
            "costo_por_unidad": float(costo_total / Decimal(str(cantidad))),
            "movimientos": movimientos,
            "alertas": alertas
        }
    
    # ============================================
    # STOCK MONITORING
    # ============================================
    
    async def check_stock_alerts(self) -> List[Dict[str, Any]]:
        """
        Check all ingredients and return alerts for low stock.
        
        Returns:
            List of alerts with criticality levels
        """
        insumos_docs = await self.db.get_collection(self.collection_insumos)
        alertas = []
        
        for doc in insumos_docs:
            insumo = Insumo(**doc)
            
            if not insumo.activo:
                continue
            
            criticidad = None
            if insumo.stock_actual == 0:
                criticidad = "CRÍTICO"
            elif insumo.stock_actual <= insumo.stock_minimo:
                criticidad = "BAJO"
            
            if criticidad:
                alerta = {
                    "insumo_id": insumo.insumo_id,
                    "nombre": insumo.nombre,
                    "categoria": insumo.categoria,
                    "stock_actual": float(insumo.stock_actual),
                    "stock_minimo": float(insumo.stock_minimo),
                    "unidad": insumo.unidad_medida,
                    "proveedor": insumo.proveedor,
                    "criticidad": criticidad,
                    "porcentaje_stock": float(
                        (insumo.stock_actual / insumo.stock_minimo * 100)
                        if insumo.stock_minimo > 0 else 0
                    )
                }
                alertas.append(alerta)
                
                # Save alert to database
                alerta_obj = StockAlert(
                    alerta_id=f"ALERT-{insumo.insumo_id}-{datetime.now(timezone.utc).isoformat()}",
                    insumo_id=insumo.insumo_id,
                    nombre_insumo=insumo.nombre,
                    stock_actual=insumo.stock_actual,
                    stock_minimo=insumo.stock_minimo,
                    unidad=insumo.unidad_medida,
                    criticidad=criticidad,
                    proveedor=insumo.proveedor
                )
                
                await self.db.set_document(
                    self.collection_alertas,
                    alerta_obj.alerta_id,
                    alerta_obj.model_dump()
                )
        
        # Sort by criticality (CRÍTICO first, then BAJO)
        alertas.sort(key=lambda x: (x["criticidad"] == "BAJO", x["porcentaje_stock"]))
        
        return alertas
    
    # ============================================
    # PURCHASE MANAGEMENT
    # ============================================
    
    async def registrar_compra(
        self,
        insumo_id: str,
        cantidad: Decimal,
        costo_unitario: Decimal,
        factura: str,
        usuario: str = "ADMIN",
        proveedor: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Register a purchase and update stock using Weighted Average Cost.
        
        Formula CPP (Costo Promedio Ponderado):
        nuevo_costo = (stock_anterior * costo_anterior + cantidad_comprada * costo_compra) / stock_nuevo
        
        Args:
            insumo_id: Ingredient ID
            cantidad: Quantity purchased
            costo_unitario: Cost per unit in this purchase
            factura: Invoice number
            usuario: User making the purchase
            proveedor: Supplier (optional, updates if provided)
        
        Returns:
            Dict with purchase details and new stock
        """
        # Get current ingredient data
        insumo_doc = await self.db.get_document(self.collection_insumos, insumo_id)
        if not insumo_doc:
            return {
                "exito": False,
                "error": f"Insumo {insumo_id} no encontrado",
                "codigo": "INSUMO_NO_ENCONTRADO"
            }
        
        insumo = Insumo(**insumo_doc)
        
        # Calculate new weighted average cost
        stock_anterior = insumo.stock_actual
        costo_anterior = insumo.costo_por_unidad
        
        nuevo_stock = stock_anterior + cantidad
        
        # Weighted average formula
        if nuevo_stock > 0:
            nuevo_costo_promedio = (
                (stock_anterior * costo_anterior + cantidad * costo_unitario) / nuevo_stock
            )
        else:
            nuevo_costo_promedio = costo_unitario
        
        # Create purchase movement
        movimiento = MovimientoInventario(
            movimiento_id=f"COMPRA-{uuid.uuid4().hex[:8].upper()}",
            tipo=TipoMovimiento.ENTRADA,
            insumo_id=insumo_id,
            cantidad=cantidad,
            unidad=insumo.unidad_medida,
            costo_unitario=costo_unitario,
            costo_total=cantidad * costo_unitario,
            referencia=factura,
            motivo="Compra a proveedor",
            usuario=usuario,
            timestamp=datetime.now(timezone.utc),
            notas=f"Proveedor: {proveedor or insumo.proveedor}"
        )
        
        # Save movement
        await self.db.set_document(
            self.collection_movimientos,
            movimiento.movimiento_id,
            movimiento.model_dump()
        )
        
        # Update ingredient
        update_data = {
            "stock_actual": float(nuevo_stock),
            "costo_por_unidad": float(nuevo_costo_promedio),
            "ultima_compra": datetime.now(timezone.utc).isoformat()
        }
        
        if proveedor:
            update_data["proveedor"] = proveedor
        
        await self.db.update_document(
            self.collection_insumos,
            insumo_id,
            update_data
        )
        
        return {
            "exito": True,
            "movimiento_id": movimiento.movimiento_id,
            "insumo": insumo.nombre,
            "cantidad_comprada": float(cantidad),
            "costo_compra": float(costo_unitario),
            "stock_anterior": float(stock_anterior),
            "stock_nuevo": float(nuevo_stock),
            "costo_anterior": float(costo_anterior),
            "costo_promedio_nuevo": float(nuevo_costo_promedio),
            "valor_total_compra": float(cantidad * costo_unitario)
        }
    
    # ============================================
    # ADJUSTMENTS AND WASTE
    # ============================================
    
    async def registrar_merma(
        self,
        insumo_id: str,
        cantidad: Decimal,
        motivo: str,
        usuario: str = "ADMIN"
    ) -> Dict[str, Any]:
        """
        Register waste/spoilage.
        
        Args:
            insumo_id: Ingredient ID
            cantidad: Quantity wasted (positive number)
            motivo: Reason (vencido, derrame, error, etc.)
            usuario: User reporting
        
        Returns:
            Dict with movement details
        """
        insumo_doc = await self.db.get_document(self.collection_insumos, insumo_id)
        if not insumo_doc:
            return {
                "exito": False,
                "error": f"Insumo {insumo_id} no encontrado"
            }
        
        insumo = Insumo(**insumo_doc)
        
        # Create waste movement
        movimiento = MovimientoInventario(
            movimiento_id=f"MERMA-{uuid.uuid4().hex[:8].upper()}",
            tipo=TipoMovimiento.MERMA,
            insumo_id=insumo_id,
            cantidad=cantidad,
            unidad=insumo.unidad_medida,
            costo_unitario=insumo.costo_por_unidad,
            costo_total=cantidad * insumo.costo_por_unidad,
            motivo=motivo,
            usuario=usuario,
            timestamp=datetime.now(timezone.utc)
        )
        
        await self.db.set_document(
            self.collection_movimientos,
            movimiento.movimiento_id,
            movimiento.model_dump()
        )
        
        # Deduct from stock
        nuevo_stock = insumo.stock_actual - cantidad
        await self.db.update_document(
            self.collection_insumos,
            insumo_id,
            {"stock_actual": float(nuevo_stock)}
        )
        
        return {
            "exito": True,
            "movimiento_id": movimiento.movimiento_id,
            "insumo": insumo.nombre,
            "cantidad_merma": float(cantidad),
            "valor_merma": float(movimiento.costo_total),
            "stock_nuevo": float(nuevo_stock)
        }
    
    # ============================================
    # REPORTING
    # ============================================
    
    async def get_valor_inventario(self) -> Dict[str, Any]:
        """
        Calculate total inventory value.
        
        Returns:
            Dict with total value and breakdown by category
        """
        insumos_docs = await self.db.get_collection(self.collection_insumos)
        
        valor_total = Decimal("0")
        por_categoria = {}
        
        for doc in insumos_docs:
            insumo = Insumo(**doc)
            if not insumo.activo:
                continue
            
            valor = insumo.stock_actual * insumo.costo_por_unidad
            valor_total += valor
            
            if insumo.categoria not in por_categoria:
                por_categoria[insumo.categoria] = Decimal("0")
            por_categoria[insumo.categoria] += valor
        
        return {
            "valor_total": float(valor_total),
            "por_categoria": {k: float(v) for k, v in por_categoria.items()},
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
