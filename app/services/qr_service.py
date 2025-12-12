"""
QR Code Service for Justicia y Café V2
Handles QR generation, tracking, and session management for location-based ordering.
"""
from typing import Dict, Any, Optional
from datetime import datetime, timezone
import secrets
import qrcode
from io import BytesIO

from app.models.qr_models import QRCode, SessionQR, ScanEvent
from app.services.firestore_service import FirestoreService


class QRService:
    """
    QR code management for table/location tracking.
    
    Flow:
    1. Generate unique QR for each table/location
    2. Customer scans QR
    3. System tracks location and creates session
    4. Orders are linked to location for service
    """
    
    def __init__(self):
        self.db = FirestoreService()
        self.collection_qr = "qr_codes"
        self.collection_sessions = "qr_sessions"
        self.collection_scans = "qr_scan_events"
    
    async def create_qr(
        self,
        ubicacion: str,
        base_url: str
    ) -> QRCode:
        """
        Create a new QR code for a location.
        
        Args:
            ubicacion: Location name (e.g., "Mesa-01", "Barra-A")
            base_url: Base URL of the application
        
        Returns:
            QRCode object with generated data
        """
        # Generate unique ID
        qr_id = f"QR-{secrets.token_urlsafe(8)}"
        url = f"{base_url}/qr/scan/{qr_id}"
        
        qr_data = QRCode(
            qr_id=qr_id,
            ubicacion=ubicacion,
            url=url,
            activo=True,
            total_escaneos=0,
            created_at=datetime.now(timezone.utc)
        )
        
        # Save to Firestore
        await self.db.set_document(
            self.collection_qr,
            qr_id,
            qr_data.model_dump()
        )
        
        return qr_data
    
    async def validate_qr(self, qr_id: str) -> Optional[QRCode]:
        """
        Validate QR code and check if it's active.
        
        Args:
            qr_id: QR code ID
        
        Returns:
            QRCode object if valid, None otherwise
        """
        doc = await self.db.get_document(self.collection_qr, qr_id)
        if doc and doc.get("activo"):
            return QRCode(**doc)
        return None
    
    async def increment_scan(self, qr_id: str):
        """Increment scan counter for a QR code."""
        doc = await self.db.get_document(self.collection_qr, qr_id)
        if doc:
            await self.db.update_document(
                self.collection_qr,
                qr_id,
                {
                    "total_escaneos": doc.get("total_escaneos", 0) + 1,
                    "ultimo_escaneo": datetime.now(timezone.utc).isoformat()
                }
            )
    
    async def track_session(
        self,
        session_id: str,
        qr_id: str,
        ubicacion: str,
        user_agent: Optional[str] = None,
        ip_address: Optional[str] = None
    ):
        """
        Track customer session from QR scan.
        
        Args:
            session_id: Customer phone or session ID
            qr_id: QR that was scanned
            ubicacion: Location name
            user_agent: Browser/device info
            ip_address: Client IP
        """
        session = SessionQR(
            session_id=session_id,
            qr_id=qr_id,
            ubicacion=ubicacion,
            timestamp_escaneo=datetime.now(timezone.utc),
            primer_pedido=True,
            pedidos_realizados=0,
            user_agent=user_agent,
            ip_address=ip_address
        )
        
        session_doc_id = f"{session_id}_{datetime.now(timezone.utc).isoformat()}"
        
        await self.db.set_document(
            self.collection_sessions,
            session_doc_id,
            session.model_dump()
        )
    
    async def log_scan_event(
        self,
        qr_id: str,
        ubicacion: str,
        session_id: Optional[str] = None
    ):
        """
        Log individual scan event for analytics.
        
        Args:
            qr_id: QR that was scanned
            ubicacion: Location name
            session_id: Customer session if available
        """
        now = datetime.now(timezone.utc)
        
        event = ScanEvent(
            event_id=f"SCAN-{secrets.token_urlsafe(8)}",
            qr_id=qr_id,
            ubicacion=ubicacion,
            session_id=session_id,
            timestamp=now,
            hora_del_dia=now.hour,
            dia_semana=now.weekday(),
            completo_pedido=False
        )
        
        await self.db.set_document(
            self.collection_scans,
            event.event_id,
            event.model_dump()
        )
    
    def generate_qr_image(self, url: str) -> BytesIO:
        """
        Generate QR code image.
        
        Args:
            url: URL to encode
        
        Returns:
            BytesIO with PNG image
        """
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_L,
            box_size=10,
            border=4,
        )
        qr.add_data(url)
        qr.make(fit=True)
        
        img = qr.make_image(fill_color="black", back_color="white")
        
        buf = BytesIO()
        img.save(buf, format='PNG')
        buf.seek(0)
        
        return buf
    
    async def get_location_analytics(self, qr_id: str) -> Dict[str, Any]:
        """
        Get analytics for a specific location.
        
        Args:
            qr_id: QR code ID
        
        Returns:
            Dict with analytics data
        """
        # Get QR data
        qr_doc = await self.db.get_document(self.collection_qr, qr_id)
        if not qr_doc:
            return {"error": "QR no encontrado"}
        
        # Get scan events
        scans = await self.db.get_collection(self.collection_scans)
        location_scans = [s for s in scans if s.get("qr_id") == qr_id]
        
        # Calculate metrics
        total_scans = len(location_scans)
        completed_orders = sum(1 for s in location_scans if s.get("completo_pedido"))
        conversion_rate = (completed_orders / total_scans * 100) if total_scans > 0 else 0
        
        # Scans by hour
        scans_by_hour = {}
        for scan in location_scans:
            hora = scan.get("hora_del_dia", 0)
            scans_by_hour[hora] = scans_by_hour.get(hora, 0) + 1
        
        return {
            "ubicacion": qr_doc.get("ubicacion"),
            "total_escaneos": total_scans,
            "pedidos_completados": completed_orders,
            "tasa_conversion": conversion_rate,
            "escaneos_por_hora": scans_by_hour,
            "activo": qr_doc.get("activo", False)
        }
