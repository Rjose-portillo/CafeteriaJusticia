"""
Financial Models for Justicia y Café V2
Handles cost accounting, inventory management, and recipe costing.
Implements Bill of Materials (BOM) and Cost Average Weighted (CPP) methodologies.
"""
from enum import Enum
from typing import List, Optional, Dict, Any
from datetime import datetime, timezone
from decimal import Decimal
from pydantic import BaseModel, Field, computed_field, field_validator


class UnidadMedida(str, Enum):
    """Standard measurement units for inventory."""
    GRAMOS = "g"
    KILOGRAMOS = "kg"
    MILILITROS = "ml"
    LITROS = "l"
    PIEZAS = "pz"
    ONZAS = "oz"


class TipoMovimiento(str, Enum):
    """Inventory movement types."""
    ENTRADA = "ENTRADA"  # Purchase/receiving
    SALIDA = "SALIDA"    # Usage/sale
    AJUSTE = "AJUSTE"    # Inventory adjustment
    MERMA = "MERMA"      # Waste/spoilage


class Insumo(BaseModel):
    """
    Base ingredient or material in inventory.
    Tracks cost using Weighted Average Cost (CPP - Costo Promedio Ponderado).
    """
    insumo_id: str = Field(..., description="Unique identifier (e.g., INS-CAFE-001)")
    nombre: str = Field(..., description="Ingredient name")
    categoria: str = Field(..., description="Category: Café, Lácteos, Panadería, etc.")
    unidad_medida: UnidadMedida
    
    # Costing - using Decimal for precise financial calculations
    costo_por_unidad: Decimal = Field(..., description="Cost per unit in MXN (Weighted Average)")
    
    # Supplier info
    proveedor: str
    sku_proveedor: Optional[str] = None
    
    # Stock management
    stock_actual: Decimal = Field(default=Decimal("0"))
    stock_minimo: Decimal = Field(default=Decimal("0"))
    stock_maximo: Optional[Decimal] = None
    
    # Tracking
    ultima_compra: Optional[datetime] = None
    fecha_vencimiento: Optional[datetime] = None
    
    # Metadata
    activo: bool = Field(default=True)
    notas: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    
    class Config:
        use_enum_values = True
        json_encoders = {
            Decimal: lambda v: float(v),
            datetime: lambda v: v.isoformat()
        }


class ComponenteReceta(BaseModel):
    """
    Single ingredient component within a recipe.
    Part of the Bill of Materials (BOM).
    """
    insumo_id: str
    nombre_insumo: str
    cantidad: Decimal = Field(..., gt=0, description="Quantity required")
    unidad: UnidadMedida
    costo_unitario: Decimal = Field(..., description="Cost per unit at recipe creation")
    
    @computed_field
    @property
    def costo_total(self) -> Decimal:
        """Calculate total cost for this component."""
        return self.cantidad * self.costo_unitario
    
    class Config:
        use_enum_values = True
        json_encoders = {Decimal: lambda v: float(v)}


class Receta(BaseModel):
    """
    Complete recipe with Bill of Materials (BOM).
    Defines how to produce a menu item from raw ingredients.
    """
    receta_id: str = Field(..., description="Unique identifier (e.g., REC-LATTE-G)")
    producto_id: str = Field(..., description="Linked menu product ID")
    nombre_producto: str
    
    # Bill of Materials
    componentes: List[ComponenteReceta] = Field(..., description="List of ingredients")
    
    # Production specs
    tiempo_preparacion_min: int = Field(default=5, ge=1)
    rendimiento: Decimal = Field(default=Decimal("1"), description="Number of portions produced")
    
    # Versioning and tracking
    version: int = Field(default=1)
    activa: bool = Field(default=True)
    notas: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: Optional[datetime] = None
    
    @computed_field
    @property
    def costo_total_receta(self) -> Decimal:
        """Sum of all component costs."""
        return sum(c.costo_total for c in self.componentes)
    
    @computed_field
    @property
    def costo_por_porcion(self) -> Decimal:
        """Cost per unit if recipe produces multiple portions."""
        if self.rendimiento > 0:
            return self.costo_total_receta / self.rendimiento
        return Decimal("0")
    
    class Config:
        json_encoders = {
            Decimal: lambda v: float(v),
            datetime: lambda v: v.isoformat()
        }


class ProductoMenu(BaseModel):
    """
    Menu product with pricing and cost analysis.
    Links to a recipe for cost calculation.
    """
    producto_id: str
    nombre: str
    categoria: str = Field(..., description="Bebidas, Alimentos, Postres")
    descripcion: Optional[str] = None
    
    # Pricing
    precio_venta: Decimal = Field(..., gt=0, description="Selling price in MXN")
    
    # Costing
    receta_id: str = Field(..., description="Linked recipe ID")
    costo_receta: Decimal = Field(default=Decimal("0"), description="Current recipe cost")
    
    # Margin analysis
    margen_bruto: Decimal = Field(default=Decimal("0"))
    margen_porcentaje: float = Field(default=0.0)
    
    # Menu management
    activo: bool = Field(default=True)
    disponible: bool = Field(default=True, description="Available for sale (stock check)")
    popularidad: int = Field(default=0, description="Number of times sold")
    
    # Display
    imagen_url: Optional[str] = None
    tiempo_preparacion: int = Field(default=5)
    
    @field_validator("margen_bruto", mode="before")
    @classmethod
    def calcular_margen_bruto(cls, v, info):
        """Auto-calculate gross margin."""
        if info.data:
            precio = info.data.get("precio_venta", Decimal("0"))
            costo = info.data.get("costo_receta", Decimal("0"))
            return precio - costo
        return v
    
    @field_validator("margen_porcentaje", mode="before")
    @classmethod
    def calcular_margen_porcentaje(cls, v, info):
        """Auto-calculate margin percentage."""
        if info.data:
            precio = info.data.get("precio_venta", Decimal("1"))
            costo = info.data.get("costo_receta", Decimal("0"))
            if precio > 0:
                return float((precio - costo) / precio * 100)
        return v
    
    class Config:
        json_encoders = {
            Decimal: lambda v: float(v),
            datetime: lambda v: v.isoformat()
        }


class MovimientoInventario(BaseModel):
    """
    Inventory movement tracking for audit trail.
    Records all stock changes (purchases, usage, adjustments, waste).
    """
    movimiento_id: str = Field(..., description="Unique movement ID")
    tipo: TipoMovimiento
    
    # What moved
    insumo_id: str
    cantidad: Decimal = Field(..., description="Quantity moved (positive or negative)")
    unidad: UnidadMedida
    
    # Costing
    costo_unitario: Optional[Decimal] = Field(None, description="Cost per unit at movement time")
    costo_total: Optional[Decimal] = Field(None, description="Total cost of movement")
    
    # Reference and tracking
    referencia: Optional[str] = Field(None, description="Reference to order, purchase, etc.")
    motivo: Optional[str] = Field(None, description="Reason for movement")
    usuario: str = Field(default="SISTEMA", description="User or system that made the movement")
    
    # Timestamps
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    
    # Metadata
    notas: Optional[str] = None
    
    @field_validator("costo_total", mode="before")
    @classmethod
    def calcular_costo_total(cls, v, info):
        """Auto-calculate total cost if not provided."""
        if v is None and info.data:
            cantidad = info.data.get("cantidad", Decimal("0"))
            costo_unitario = info.data.get("costo_unitario", Decimal("0"))
            if costo_unitario:
                return cantidad * costo_unitario
        return v
    
    class Config:
        use_enum_values = True
        json_encoders = {
            Decimal: lambda v: float(v),
            datetime: lambda v: v.isoformat()
        }


class StockAlert(BaseModel):
    """
    Stock level alert for low inventory.
    Generated by InventoryService for notification system.
    """
    alerta_id: str
    insumo_id: str
    nombre_insumo: str
    
    # Stock levels
    stock_actual: Decimal
    stock_minimo: Decimal
    unidad: UnidadMedida
    
    # Severity
    criticidad: str = Field(..., description="CRÍTICO (out of stock) or BAJO (below minimum)")
    
    # Supply info
    proveedor: str
    sku_proveedor: Optional[str] = None
    
    # Tracking
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    notificada: bool = Field(default=False)
    resuelta: bool = Field(default=False)
    
    class Config:
        use_enum_values = True
        json_encoders = {
            Decimal: lambda v: float(v),
            datetime: lambda v: v.isoformat()
        }


# ============================================
# ANALYTICS MODELS
# ============================================

class KPISnapshot(BaseModel):
    """
    Snapshot of Key Performance Indicators for a time period.
    Generated by FinancialAnalyticsService.
    """
    snapshot_id: str
    periodo_inicio: datetime
    periodo_fin: datetime
    
    # Core KPIs
    costo_primo: Dict[str, Any] = Field(
        default_factory=dict,
        description="Food Cost + Labor Cost analysis"
    )
    merma: Dict[str, Any] = Field(
        default_factory=dict,
        description="Waste analysis"
    )
    ticket_promedio_hora: Dict[str, Any] = Field(
        default_factory=dict,
        description="Average ticket by hour analysis"
    )
    food_cost_percentage: Dict[str, Any] = Field(
        default_factory=dict,
        description="Food cost as percentage of sales"
    )
    rotacion_inventario: Dict[str, Any] = Field(
        default_factory=dict,
        description="Inventory turnover analysis"
    )
    
    # Metadata
    generated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    generated_by: str = Field(default="SISTEMA")
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }
