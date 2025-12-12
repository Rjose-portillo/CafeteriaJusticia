"""
Facturación Service for Justicia y Café V2
Handles SAT-compliant electronic invoicing (CFDI 4.0).

NOTE: This is a FRAMEWORK for invoice generation.
For PRODUCTION, you MUST integrate with a certified PAC:
- Facturama (https://www.facturama.mx/) - Recommended
- Finkok (https://www.finkok.com/)
- SW Sapien (https://sw.com.mx/)
"""
from typing import Dict, Any, Optional, List
from datetime import datetime, timezone
from decimal import Decimal
import re

from app.models.fiscal_models import (
    DatosFiscales, FacturaElectronica, ConceptoFactura,
    EstadoFactura, FormaPago, MetodoPago, UsoCFDI
)
from app.services.firestore_service import FirestoreService


class FacturacionService:
    """
    Electronic invoicing service (CFDI 4.0 compliant).
    
    PRODUCTION CHECKLIST:
    1. ✅ Data models (DONE)
    2. ✅ RFC validation (DONE - basic)
    3. ⚠️ PAC integration (PLACEHOLDER - needs real API)
    4. ⚠️ Digital certificates (CSD - you need SAT certificates)
    5. ⚠️ Email delivery (needs SendGrid/Mailgun)
    """
    
    def __init__(self):
        self.db = FirestoreService()
        self.collection_clientes = "clientes"
        self.collection_facturas = "facturas"
        self.collection_config = "config"
        
        # Emisor (your business) - CONFIGURE THIS
        self.emisor = {
            "rfc": "XAXX010101000",  # ⚠️ REPLACE with your real RFC
            "nombre": "JUSTICIA Y CAFE SC",  # ⚠️ REPLACE
            "regimen": "612"  # ⚠️ REPLACE with your tax regime
        }
    
    # ============================================
    # CUSTOMER FISCAL DATA
    # ============================================
    
    async def registrar_datos_fiscales(
        self,
        cliente_id: str,
        rfc: str,
        razon_social: str,
        codigo_postal: str,
        email: str,
        regimen_fiscal: str = "612",
        uso_cfdi: str = UsoCFDI.GASTOS_GENERAL.value
    ) -> Dict[str, Any]:
        """
        Register and validate customer fiscal data.
        
        Args:
            cliente_id: Customer ID (usually phone)
            rfc: RFC (tax ID)
            razon_social: Legal/business name
            codigo_postal: Postal code
            email: Email for invoice delivery
            regimen_fiscal: SAT tax regime code
            uso_cfdi: CFDI usage code
        
        Returns:
            Dict with registration result
        """
        try:
            # Validate RFC
            validacion = self._validar_rfc_local(rfc)
            if not validacion["valido"]:
                return {
                    "exito": False,
                    "error": validacion["error"]
                }
            
            # Create fiscal data object
            datos_fiscales = DatosFiscales(
                cliente_id=cliente_id,
                rfc=rfc.upper(),
                razon_social=razon_social.upper(),
                regimen_fiscal=regimen_fiscal,
                codigo_postal=codigo_postal,
                uso_cfdi=uso_cfdi,
                email_facturacion=email,
                validado_sat=True,  # Would be validated with real SAT API
                fecha_validacion=datetime.now(timezone.utc)
            )
            
            # Save to customer profile
            await self.db.update_document(
                self.collection_clientes,
                cliente_id,
                {"datos_fiscales": datos_fiscales.model_dump()}
            )
            
            return {
                "exito": True,
                "mensaje": "Datos fiscales registrados correctamente",
                "datos": datos_fiscales.model_dump()
            }
            
        except Exception as e:
            return {
                "exito": False,
                "error": f"Error al registrar datos: {str(e)}"
            }
    
    def _validar_rfc_local(self, rfc: str) -> Dict[str, Any]:
        """
        Basic local RFC validation (format only).
        
        For PRODUCTION: integrate with SAT web service or vefirfc.com.mx
        
        Args:
            rfc: RFC to validate
        
        Returns:
            Dict with validation result
        """
        rfc = rfc.upper().strip()
        
        # Patterns
        pattern_moral = r"^[A-ZÑ&]{3}\d{6}[A-V1-9][A-Z1-9][0-9A]$"
        pattern_fisica = r"^[A-ZÑ&]{4}\d{6}[A-V1-9][A-Z1-9][0-9A]$"
        
        if re.match(pattern_moral, rfc):
            return {
                "valido": True,
                "rfc": rfc,
                "tipo": "MORAL"
            }
        elif re.match(pattern_fisica, rfc):
            return {
                "valido": True,
                "rfc": rfc,
                "tipo": "FISICA"
            }
        else:
            return {
                "valido": False,
                "error": "RFC inválido (formato incorrecto)"
            }
    
    # ============================================
    # INVOICE GENERATION
    # ============================================
    
    async def generar_factura(
        self,
        pedido_id: str,
        cliente_id: str,
        forma_pago: str = FormaPago.TRANSFERENCIA_ELECTRONICA.value,
        metodo_pago: str = MetodoPago.PAGO_UNA_EXHIBICION.value
    ) -> Dict[str, Any]:
        """
        Generate electronic invoice for an order.
        
        ⚠️ IMPORTANT: This creates the invoice structure.
        For PRODUCTION, you need to:
        1. Sign with your CSD (digital certificate)
        2. Send to PAC for stamping (timbrado)
        3. Receive UUID and digital stamps
        4. Generate PDF representation
        5. Send to customer via email
        
        Args:
            pedido_id: Order ID to invoice
            cliente_id: Customer ID
            forma_pago: Payment method code
            metodo_pago: Payment timing code
        
        Returns:
            Dict with invoice data
        """
        # 1. Get order data
        pedido = await self.db.get_document("pedidos", pedido_id)
        if not pedido:
            return {
                "exito": False,
                "error": f"Pedido {pedido_id} no encontrado"
            }
        
        # 2. Get customer fiscal data
        cliente = await self.db.get_document(self.collection_clientes, cliente_id)
        if not cliente or "datos_fiscales" not in cliente:
            return {
                "exito": False,
                "error": "Cliente no tiene datos fiscales registrados"
            }
        
        datos_fiscales = DatosFiscales(**cliente["datos_fiscales"])
        
        # 3. Convert order items to CFDI concepts
        conceptos = []
        subtotal = Decimal("0")
        
        for item in pedido.get("items", []):
            concepto = ConceptoFactura(
                clave_prod_serv="50202306",  # Coffee and tea prepared
                no_identificacion=str(item.get("id", "N/A")),
                cantidad=Decimal(str(item["cantidad"])),
                clave_unidad="H87",  # Piece
                unidad="Servicio",
                descripcion=item["nombre_producto"],
                valor_unitario=Decimal(str(item["precio_unitario"])),
                importe=Decimal(str(item["precio_unitario"] * item["cantidad"]))
            )
            conceptos.append(concepto)
            subtotal += concepto.importe
        
        # 4. Calculate totals
        total_iva = sum(c.iva_importe for c in conceptos)
        total = subtotal + total_iva
        
        # 5. Get next folio
        folio = await self._get_next_folio()
        
        # 6. Create invoice
        factura = FacturaElectronica(
            factura_id=f"FAC-{pedido_id}",
            serie="FAC",
            folio=folio,
            fecha_emision=datetime.now(timezone.utc),
            # Emisor
            emisor_rfc=self.emisor["rfc"],
            emisor_nombre=self.emisor["nombre"],
            emisor_regimen=self.emisor["regimen"],
            # Receptor
            receptor_rfc=datos_fiscales.rfc,
            receptor_nombre=datos_fiscales.razon_social,
            receptor_regimen=datos_fiscales.regimen_fiscal,
            receptor_uso_cfdi=datos_fiscales.uso_cfdi,
            receptor_codigo_postal=datos_fiscales.codigo_postal,
            # Conceptos y totales
            conceptos=conceptos,
            subtotal=subtotal,
            total_impuestos_trasladados=total_iva,
            total=total,
            # Pago
            forma_pago=forma_pago,
            metodo_pago=metodo_pago,
            # Relaciones
            pedido_id=pedido_id,
            estado=EstadoFactura.PENDIENTE
        )
        
        # 7. ⚠️ PRODUCTION: Send to PAC for stamping
        # resultado_timbrado = await self._timbrar_con_pac(factura)
        # For now, we simulate success
        resultado_timbrado = {
            "exito": False,
            "mensaje": "⚠️ SIMULACIÓN: En producción, aquí se enviaría al PAC"
        }
        
        # 8. Save to database
        await self.db.set_document(
            self.collection_facturas,
            factura.factura_id,
            factura.model_dump()
        )
        
        return {
            "exito": True,
            "factura_id": factura.factura_id,
            "serie_folio": f"{factura.serie}-{factura.folio}",
            "subtotal": float(subtotal),
            "iva": float(total_iva),
            "total": float(total),
            "estado": factura.estado,
            "nota": "⚠️ Factura creada pero NO timbrada (se necesita integración PAC)",
            "timbrado": resultado_timbrado
        }
    
    async def _get_next_folio(self) -> int:
        """Get next sequential invoice folio number."""
        config = await self.db.get_document(self.collection_config, "facturacion")
        if not config:
            await self.db.set_document(
                self.collection_config,
                "facturacion",
                {"ultimo_folio": 0}
            )
            return 1
        
        nuevo_folio = config["ultimo_folio"] + 1
        await self.db.update_document(
            self.collection_config,
            "facturacion",
            {"ultimo_folio": nuevo_folio}
        )
        return nuevo_folio
    
    # ============================================
    # PAC INTEGRATION (PLACEHOLDER)
    # ============================================
    
    async def _timbrar_con_pac(
        self,
        factura: FacturaElectronica
    ) -> Dict[str, Any]:
        """
        ⚠️ PLACEHOLDER: PAC integration for stamping.
        
        In PRODUCTION, this would:
        1. Sign CFDI with your CSD certificate
        2. Send XML to PAC API (Facturama/Finkok/etc.)
        3. Receive UUID and SAT stamp
        4. Update invoice with timbrado data
        5. Generate PDF
        6. Send to customer email
        
        Example for Facturama:
        ```python
        async with httpx.AsyncClient() as client:
            response = await client.post(
                "https://api.facturama.mx/api/3/cfdis",
                json=self._build_facturama_payload(factura),
                auth=(username, password)
            )
            # Process response...
        ```
        """
        return {
            "exito": False,
            "mensaje": "PAC integration not configured. See documentation."
        }
