"""
QR Code Models for Location Tracking and Onboarding
Enables customers to scan QR codes at tables/locations to start ordering.
"""
from typing import Optional
from datetime import datetime, timezone
from pydantic import BaseModel, Field


class QRCode(BaseModel):
    """
    QR Code model for physical location tracking.
    Each table/location has a unique QR code.
    """
    qr_id: str = Field(..., description="Unique QR identifier (e.g., QR-abc123)")
    ubicacion: str = Field(..., description="Location: Mesa-01, Barra-A, Patio-03, etc.")
    url: str = Field(..., description="Full URL that QR code points to")
    
    # Status
    activo: bool = Field(default=True, description="Whether QR is active")
    
    # Analytics
    total_escaneos: int = Field(default=0, description="Total times scanned")
    ultimo_escaneo: Optional[datetime] = None
    
    # Metadata
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    notas: Optional[str] = Field(None, description="Admin notes about this location")
    
    class Config:
        json_encoders = {datetime: lambda v: v.isoformat()}


class SessionQR(BaseModel):
    """
    Session initiated from QR code scan.
    Tracks which location a customer is ordering from.
    """
    session_id: str = Field(..., description="Customer phone number or session ID")
    qr_id: str = Field(..., description="QR code that was scanned")
    ubicacion: str = Field(..., description="Location name")
    
    # Timing
    timestamp_escaneo: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="When QR was scanned"
    )
    
    # Journey tracking
    primer_pedido: bool = Field(default=True, description="Is this their first order from this location?")
    pedidos_realizados: int = Field(default=0, description="Orders made in this session")
    
    # Metadata
    user_agent: Optional[str] = Field(None, description="Browser/device info")
    ip_address: Optional[str] = Field(None, description="Client IP for analytics")
    
    class Config:
        json_encoders = {datetime: lambda v: v.isoformat()}


class ScanEvent(BaseModel):
    """
    Individual QR scan event for analytics.
    Helps understand traffic patterns and popular locations.
    """
    event_id: str
    qr_id: str
    ubicacion: str
    
    # Session info
    session_id: Optional[str] = None
    
    # Timing
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    hora_del_dia: int = Field(..., ge=0, le=23, description="Hour of day (0-23)")
    dia_semana: int = Field(..., ge=0, le=6, description="Day of week (0=Monday)")
    
    # Outcome
    completo_pedido: bool = Field(default=False, description="Did they complete an order?")
    tiempo_hasta_pedido_segundos: Optional[int] = Field(
        None,
        description="Seconds from scan to order completion"
    )
    
    class Config:
        json_encoders = {datetime: lambda v: v.isoformat()}
