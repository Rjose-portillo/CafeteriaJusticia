"""
Fiscal Models for SAT (Mexico) Compliance
Handles electronic invoicing (CFDI 4.0), tax calculations, and customer fiscal data.
"""
from enum import Enum
from typing import List, Optional, Dict, Any
from datetime import datetime, timezone
from decimal import Decimal
from pydantic import BaseModel, Field, field_validator
import re


class RegimenFiscal(str, Enum):
    """
    SAT Tax Regimes (most common for small businesses).
    Full list: http://omawww.sat.gob.mx/tramitesyservicios/Paginas/documentos/catRegimenFiscal.pdf
    """
    PERSONA_FISICA_ACTIVIDAD_EMPRESARIAL = "612"
    PERSONA_MORAL_GENERAL = "601"
    REGIMEN_SIMPLIFICADO_CONFIANZA = "626"


class UsoCFDI(str, Enum):
    """
    CFDI Usage codes (what the invoice will be used for).
    Most common for coffee shop customers.
    """
    GASTOS_GENERAL = "G03"  # General expenses (most common)
    ADQUISICION_MERCANCIAS = "G01"  # Merchandise acquisition
    GASTOS_FUNERALES = "D10"  # Just for reference
    CONSTRUCCION = "I01"  # Construction
    MOBILIARIO_EQUIPO = "I02"  # Furniture and equipment


class FormaPago(str, Enum):
    """Payment method codes per SAT catalog."""
    EFECTIVO = "01"
    CHEQUE_NOMINATIVO = "02"
    TRANSFERENCIA_ELECTRONICA = "03"
    TARJETA_CREDITO = "04"
    TARJETA_DEBITO = "28"
    POR_DEFINIR = "99"


class MetodoPago(str, Enum):
    """Payment timing per SAT."""
    PAGO_UNA_EXHIBICION = "PUE"  # Payment in one installment
    PAGO_PARCIALIDADES = "PPD"   # Payment in installments


class EstadoFactura(str, Enum):
    """Invoice status lifecycle."""
    PENDIENTE = "PENDIENTE"
    TIMBRADA = "TIMBRADA"
    CANCELADA = "CANCELADA"
    ERROR = "ERROR"


class DatosFiscales(BaseModel):
    """
    Customer fiscal data for invoicing.
    Validated against SAT requirements.
    """
    cliente_id: str = Field(..., description="Internal customer ID (usually phone)")
    
    # SAT-required fields
    rfc: str = Field(..., description="RFC (12 chars for moral, 13 for física)")
    razon_social: str = Field(..., description="Legal name or business name")
    regimen_fiscal: str = Field(
        default=RegimenFiscal.PERSONA_FISICA_ACTIVIDAD_EMPRESARIAL.value,
        description="SAT regime code"
    )
    codigo_postal: str = Field(..., description="5-digit postal code")
    
    # Invoice preferences
    uso_cfdi: str = Field(
        default=UsoCFDI.GASTOS_GENERAL.value,
        description="Default CFDI usage"
    )
    email_facturacion: str = Field(..., description="Email for invoice delivery")
    
    # Validation tracking
    validado_sat: bool = Field(default=False, description="RFC validated against SAT")
    fecha_validacion: Optional[datetime] = None
    constancia_situacion_url: Optional[str] = Field(
        None,
        description="URL to Constancia de Situación Fiscal"
    )
    
    # Metadata
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: Optional[datetime] = None
    
    @field_validator("rfc")
    @classmethod
    def validate_rfc(cls, v: str) -> str:
        """Validate RFC format (basic check)."""
        v = v.upper().strip()
        # Persona Moral: 3 letters + 6 numbers + 3 chars
        # Persona Física: 4 letters + 6 numbers + 3 chars
        pattern_moral = r"^[A-ZÑ&]{3}\d{6}[A-V1-9][A-Z1-9][0-9A]$"
        pattern_fisica = r"^[A-ZÑ&]{4}\d{6}[A-V1-9][A-Z1-9][0-9A]$"
        
        if not (re.match(pattern_moral, v) or re.match(pattern_fisica, v)):
            raise ValueError(
                "RFC inválido. Debe ser 12 caracteres (moral) o 13 (física) "
                "en formato: XAXX010101000"
            )
        return v
    
    @field_validator("codigo_postal")
    @classmethod
    def validate_cp(cls, v: str) -> str:
        """Validate postal code is 5 digits."""
        if not re.match(r"^\d{5}$", v):
            raise ValueError("Código postal debe ser 5 dígitos")
        return v
    
    class Config:
        use_enum_values = True
        json_encoders = {datetime: lambda v: v.isoformat()}


class ConceptoFactura(BaseModel):
    """
    Individual line item in the invoice.
    Follows CFDI 4.0 structure.
    """
    # SAT Product/Service code
    clave_prod_serv: str = Field(
        default="50202306",
        description="SAT code: 50202306 = Café y té preparado"
    )
    
    # Product identification
    no_identificacion: str = Field(..., description="Internal product ID")
    
    # Quantity and unit
    cantidad: Decimal = Field(..., gt=0)
    clave_unidad: str = Field(default="H87", description="SAT unit code: H87 = Pieza")
    unidad: str = Field(default="Servicio", description="Unit description")
    
    # Description and pricing
    descripcion: str = Field(..., description="Product description")
    valor_unitario: Decimal = Field(..., ge=0, description="Unit price before tax")
    importe: Decimal = Field(..., ge=0, description="Subtotal (quantity * unit price)")
    descuento: Decimal = Field(default=Decimal("0"), ge=0)
    
    # Taxes (IVA = 16% in Mexico)
    iva_tasa: Decimal = Field(default=Decimal("0.16"), description="VAT rate")
    iva_importe: Decimal = Field(default=Decimal("0"), description="VAT amount")
    
    @field_validator("iva_importe", mode="before")
    @classmethod
    def calcular_iva(cls, v, info):
        """Auto-calculate VAT if not provided."""
        if v == Decimal("0") and info.data:
            base = info.data.get("importe", Decimal("0")) - info.data.get("descuento", Decimal("0"))
            tasa = info.data.get("iva_tasa", Decimal("0.16"))
            return base * tasa
        return v
    
    class Config:
        json_encoders = {Decimal: lambda v: float(v)}


class FacturaElectronica(BaseModel):
    """
    Complete CFDI 4.0 Electronic Invoice.
    Designed for PAC (Proveedor Autorizado de Certificación) integration.
    """
    factura_id: str = Field(..., description="Internal invoice ID")
    
    # Invoice numbering
    serie: str = Field(default="FAC", description="Invoice series")
    folio: int = Field(..., gt=0, description="Sequential invoice number")
    
    # Timestamps
    fecha_emision: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="Invoice issue date"
    )
    
    # ============================================
    # EMISOR (Issuer - Your business)
    # ============================================
    emisor_rfc: str
    emisor_nombre: str
    emisor_regimen: str
    
    # ============================================
    # RECEPTOR (Receiver - Customer)
    # ============================================
    receptor_rfc: str
    receptor_nombre: str
    receptor_regimen: str
    receptor_uso_cfdi: str
    receptor_codigo_postal: str
    
    # ============================================
    # CONCEPTOS (Line items)
    # ============================================
    conceptos: List[ConceptoFactura] = Field(..., min_length=1)
    
    # ============================================
    # TOTALES
    # ============================================
    subtotal: Decimal = Field(..., ge=0, description="Sum of all line items before tax")
    descuento: Decimal = Field(default=Decimal("0"), ge=0)
    total_impuestos_trasladados: Decimal = Field(default=Decimal("0"), description="Total VAT")
    total: Decimal = Field(..., gt=0, description="Final total with taxes")
    
    # ============================================
    # MONEDA Y FORMA DE PAGO
    # ============================================
    moneda: str = Field(default="MXN")
    tipo_cambio: Decimal = Field(default=Decimal("1"))
    forma_pago: str = Field(
        default=FormaPago.TRANSFERENCIA_ELECTRONICA.value,
        description="Payment method code"
    )
    metodo_pago: str = Field(
        default=MetodoPago.PAGO_UNA_EXHIBICION.value,
        description="Payment timing"
    )
    
    # ============================================
    # TIMBRADO (PAC Stamping - filled after timbrado)
    # ============================================
    uuid_sat: Optional[str] = Field(None, description="SAT UUID (Folio Fiscal)")
    fecha_timbrado: Optional[datetime] = None
    certificado_sat: Optional[str] = None
    sello_cfdi: Optional[str] = None
    sello_sat: Optional[str] = None
    cadena_original: Optional[str] = None
    
    # ============================================
    # ARCHIVOS GENERADOS
    # ============================================
    xml_url: Optional[str] = Field(None, description="URL to XML file")
    pdf_url: Optional[str] = Field(None, description="URL to PDF file")
    
    # ============================================
    # RELACIONES
    # ============================================
    pedido_id: str = Field(..., description="Linked order ID")
    
    # ============================================
    # ESTADO Y CANCELACIÓN
    # ============================================
    estado: EstadoFactura = EstadoFactura.PENDIENTE
    cancelada: bool = Field(default=False)
    fecha_cancelacion: Optional[datetime] = None
    motivo_cancelacion: Optional[str] = None
    
    # Metadata
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: Optional[datetime] = None
    
    class Config:
        use_enum_values = True
        json_encoders = {
            Decimal: lambda v: float(v),
            datetime: lambda v: v.isoformat()
        }


class ConfiguracionPAC(BaseModel):
    """
    Configuration for PAC (Proveedor Autorizado de Certificación) integration.
    Stores credentials and settings for invoice stamping.
    """
    pac_provider: str = Field(..., description="facturama, finkok, sw_sapien, etc.")
    
    # Credentials (should be encrypted in production)
    username: str
    password: str
    api_key: Optional[str] = None
    
    # Endpoints
    base_url: str
    timbrado_endpoint: str
    cancelacion_endpoint: str
    
    # Certificate info
    certificado_cer: Optional[str] = Field(None, description="Path to .cer file")
    certificado_key: Optional[str] = Field(None, description="Path to .key file")
    password_certificado: Optional[str] = None
    
    # Settings
    ambiente: str = Field(default="produccion", description="produccion or prueba")
    activo: bool = Field(default=True)
    
    # Metadata
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: Optional[datetime] = None
    
    class Config:
        json_encoders = {datetime: lambda v: v.isoformat()}


class HistorialFacturacion(BaseModel):
    """
    Audit trail for invoice operations.
    Records all actions taken on invoices.
    """
    registro_id: str
    factura_id: str
    
    # Action details
    accion: str = Field(..., description="timbrado, cancelacion, envio_email, etc.")
    estado_anterior: Optional[str] = None
    estado_nuevo: str
    
    # Result
    exitoso: bool
    mensaje: Optional[str] = None
    error_detalle: Optional[Dict[str, Any]] = None
    
    # Tracking
    usuario: str = Field(default="SISTEMA")
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    
    class Config:
        json_encoders = {datetime: lambda v: v.isoformat()}
