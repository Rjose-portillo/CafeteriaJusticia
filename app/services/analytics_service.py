"""
Financial Analytics Service for Justicia y Café V2
Calculates critical KPIs for coffee shop management.
"""
from typing import Dict, List, Any
from datetime import datetime, timezone, timedelta
from decimal import Decimal
from collections import defaultdict

from app.services.firestore_service import FirestoreService
from app.models.financial_models import KPISnapshot


class FinancialAnalyticsService:
    """
    Financial analytics and KPI calculation service.
    
    Tracks 5 critical KPIs:
    1. Costo Primo (Prime Cost): Food Cost + Labor Cost
    2. Merma (Waste): Spoilage and waste tracking
    3. Ticket Promedio por Hora: Average ticket by hour
    4. Food Cost Percentage: Cost of goods as % of sales
    5. Rotación de Inventario: Inventory turnover
    """
    
    def __init__(self):
        self.db = FirestoreService()
    
    async def calculate_kpis(
        self,
        fecha_inicio: datetime,
        fecha_fin: datetime,
        incluir_labor_cost: bool = True
    ) -> Dict[str, Any]:
        """
        Calculate all 5 critical KPIs for a date range.
        
        Args:
            fecha_inicio: Start date (inclusive)
            fecha_fin: End date (inclusive)
            incluir_labor_cost: Include labor cost in prime cost
        
        Returns:
            Dict with all KPI calculations
        """
        # Calculate each KPI
        costo_primo = await self._calcular_costo_primo(
            fecha_inicio, fecha_fin, incluir_labor_cost
        )
        merma = await self._calcular_merma(fecha_inicio, fecha_fin)
        ticket_promedio_hora = await self._calcular_ticket_promedio_hora(
            fecha_inicio, fecha_fin
        )
        food_cost_pct = await self._calcular_food_cost_percentage(fecha_inicio, fecha_fin)
        rotacion = await self._calcular_rotacion_inventario(fecha_inicio, fecha_fin)
        
        return {
            "periodo": {
                "inicio": fecha_inicio.isoformat(),
                "fin": fecha_fin.isoformat(),
                "dias": (fecha_fin - fecha_inicio).days + 1
            },
            "kpis": {
                "costo_primo": costo_primo,
                "merma": merma,
                "ticket_promedio_hora": ticket_promedio_hora,
                "food_cost_percentage": food_cost_pct,
                "rotacion_inventario": rotacion
            },
            "generated_at": datetime.now(timezone.utc).isoformat()
        }
    
    # ============================================
    # KPI 1: COSTO PRIMO
    # ============================================
    
    async def _calcular_costo_primo(
        self,
        inicio: datetime,
        fin: datetime,
        incluir_labor: bool
    ) -> Dict[str, Any]:
        """
        Prime Cost = Food Cost + Labor Cost
        Ideal: 55-65% of sales for coffee shops
        """
        # Get completed orders
        pedidos = await self.db.query_collection_by_date_range(
            "pedidos",
            "fecha_creacion",
            inicio,
            fin,
            filters=[("estado", "==", "entregado")]
        )
        
        food_cost_total = Decimal("0")
        ventas_totales = Decimal("0")
        
        for pedido in pedidos:
            # Sum up costs from items (if available)
            for item in pedido.get("items", []):
                costo_item = Decimal(str(item.get("costo_unitario", 0))) * item.get("cantidad", 1)
                food_cost_total += costo_item
            
            ventas_totales += Decimal(str(pedido.get("total", 0)))
        
        # Labor cost (simplified - $50 MXN/hour average)
        horas_operacion = (fin - inicio).total_seconds() / 3600
        labor_cost = Decimal(str(horas_operacion * 50)) if incluir_labor else Decimal("0")
        
        costo_primo_total = food_cost_total + labor_cost
        porcentaje = float((costo_primo_total / ventas_totales * 100) if ventas_totales > 0 else 0)
        
        alerta = "OK"
        if porcentaje > 65:
            alerta = "ALTO"
        elif porcentaje > 70:
            alerta = "CRÍTICO"
        
        return {
            "total": float(costo_primo_total),
            "food_cost": float(food_cost_total),
            "labor_cost": float(labor_cost),
            "ventas": float(ventas_totales),
            "porcentaje": porcentaje,
            "alerta": alerta,
            "ideal_min": 55.0,
            "ideal_max": 65.0
        }
    
    # ============================================
    # KPI 2: MERMA
    # ============================================
    
    async def _calcular_merma(
        self,
        inicio: datetime,
        fin: datetime
    ) -> Dict[str, Any]:
        """
        Waste = Spoilage + Mistakes + Spillage
        Ideal: < 3% of purchase value
        """
        # Get waste movements
        movimientos_merma = await self.db.query_collection_by_date_range(
            "movimientos_inventario",
            "timestamp",
            inicio,
            fin,
            filters=[("tipo", "==", "MERMA")]
        )
        
        valor_merma = Decimal("0")
        items_criticos = []
        merma_por_categoria = defaultdict(lambda: Decimal("0"))
        
        for mov in movimientos_merma:
            valor = Decimal(str(mov.get("costo_total", 0)))
            valor_merma += valor
            
            items_criticos.append({
                "insumo_id": mov.get("insumo_id"),
                "cantidad": float(mov.get("cantidad", 0)),
                "valor": float(valor),
                "motivo": mov.get("motivo", "No especificado"),
                "fecha": mov.get("timestamp")
            })
        
        # Get purchase value for percentage
        movimientos_compra = await self.db.query_collection_by_date_range(
            "movimientos_inventario",
            "timestamp",
            inicio,
            fin,
            filters=[("tipo", "==", "ENTRADA")]
        )
        
        valor_compras = sum(
            Decimal(str(m.get("costo_total", 0))) for m in movimientos_compra
        )
        
        porcentaje = float((valor_merma / valor_compras * 100) if valor_compras > 0 else 0)
        
        alerta = "OK"
        if porcentaje > 3:
            alerta = "ALTO"
        elif porcentaje > 5:
            alerta = "CRÍTICO"
        
        return {
            "valor_total": float(valor_merma),
            "valor_compras": float(valor_compras),
            "porcentaje": porcentaje,
            "cantidad_eventos": len(movimientos_merma),
            "items_criticos": sorted(items_criticos, key=lambda x: x["valor"], reverse=True)[:5],
            "alerta": alerta,
            "ideal_max": 3.0
        }
    
    # ============================================
    # KPI 3: TICKET PROMEDIO POR HORA
    # ============================================
    
    async def _calcular_ticket_promedio_hora(
        self,
        inicio: datetime,
        fin: datetime
    ) -> Dict[str, Any]:
        """
        Average ticket value by hour of day.
        Helps identify peak hours and optimize staffing.
        """
        pedidos = await self.db.query_collection_by_date_range(
            "pedidos",
            "fecha_creacion",
            inicio,
            fin,
            filters=[("estado", "==", "entregado")]
        )
        
        ventas_por_hora = {h: {"total": Decimal("0"), "cantidad": 0} for h in range(24)}
        
        for pedido in pedidos:
            # Parse timestamp
            if isinstance(pedido.get("fecha_creacion"), str):
                fecha = datetime.fromisoformat(pedido["fecha_creacion"].replace("Z", "+00:00"))
            else:
                fecha = pedido.get("fecha_creacion")
            
            hora = fecha.hour
            ventas_por_hora[hora]["total"] += Decimal(str(pedido.get("total", 0)))
            ventas_por_hora[hora]["cantidad"] += 1
        
        desglose = {}
        for h, data in ventas_por_hora.items():
            if data["cantidad"] > 0:
                promedio = data["total"] / data["cantidad"]
            else:
                promedio = Decimal("0")
            
            desglose[f"{h:02d}:00"] = {
                "promedio": float(promedio),
                "total_ventas": float(data["total"]),
                "num_pedidos": data["cantidad"]
            }
        
        # Find peak hour
        hora_pico = max(
            [(h, d) for h, d in desglose.items()],
            key=lambda x: x[1]["total_ventas"],
            default=(None, {"total_ventas": 0})
        )
        
        total_pedidos = sum(p["cantidad"] for p in ventas_por_hora.values())
        total_ventas = sum(p["total"] for p in ventas_por_hora.values())
        promedio_global = float(total_ventas / total_pedidos) if total_pedidos > 0 else 0
        
        return {
            "promedio_global": promedio_global,
            "total_pedidos": total_pedidos,
            "desglose_horas": desglose,
            "hora_pico": {
                "hora": hora_pico[0],
                "ventas": hora_pico[1]["total_ventas"],
                "pedidos": hora_pico[1]["num_pedidos"]
            }
        }
    
    # ============================================
    # KPI 4: FOOD COST PERCENTAGE
    # ============================================
    
    async def _calcular_food_cost_percentage(
        self,
        inicio: datetime,
        fin: datetime
    ) -> Dict[str, Any]:
        """
        Food Cost % = (Cost of Goods Sold / Sales) × 100
        Ideal for coffee shop: 25-30%
        """
        pedidos = await self.db.query_collection_by_date_range(
            "pedidos",
            "fecha_creacion",
            inicio,
            fin,
            filters=[("estado", "==", "entregado")]
        )
        
        food_cost = Decimal("0")
        ventas = Decimal("0")
        
        for pedido in pedidos:
            for item in pedido.get("items", []):
                costo = Decimal(str(item.get("costo_unitario", 0))) * item.get("cantidad", 1)
                food_cost += costo
            ventas += Decimal(str(pedido.get("total", 0)))
        
        porcentaje = float((food_cost / ventas * 100) if ventas > 0 else 0)
        
        alerta = "OK"
        if porcentaje > 35:
            alerta = "ALTO"
        elif porcentaje > 40:
            alerta = "CRÍTICO"
        
        return {
            "food_cost": float(food_cost),
            "ventas": float(ventas),
            "porcentaje": porcentaje,
            "ideal_min": 25.0,
            "ideal_max": 30.0,
            "diferencia": porcentaje - 28.0,  # 28% is target
            "alerta": alerta
        }
    
    # ============================================
    # KPI 5: ROTACIÓN DE INVENTARIO
    # ============================================
    
    async def _calcular_rotacion_inventario(
        self,
        inicio: datetime,
        fin: datetime
    ) -> Dict[str, Any]:
        """
        Inventory Turnover = COGS / Average Inventory Value
        Ideal for coffee shop: 15-20 times/month (every 1.5-2 days)
        """
        # Get cost of sales
        food_cost_data = await self._calcular_food_cost_percentage(inicio, fin)
        costo_ventas = Decimal(str(food_cost_data["food_cost"]))
        
        # Get current inventory value
        insumos = await self.db.get_collection("insumos")
        valor_inventario = sum(
            Decimal(str(i.get("stock_actual", 0))) * Decimal(str(i.get("costo_por_unidad", 0)))
            for i in insumos
            if i.get("activo", True)
        )
        
        dias_periodo = (fin - inicio).days + 1
        
        if valor_inventario > 0:
            rotacion_veces = costo_ventas / valor_inventario
            dias_promedio = dias_periodo / rotacion_veces if rotacion_veces > 0 else 0
            veces_mes = float(rotacion_veces * (30 / dias_periodo)) if dias_periodo > 0 else 0
        else:
            rotacion_veces = Decimal("0")
            dias_promedio = 0
            veces_mes = 0
        
        alerta = "OK"
        if veces_mes < 10:
            alerta = "LENTO"
        elif veces_mes > 25:
            alerta = "MUY_RAPIDO"
        
        return {
            "dias_promedio": float(dias_promedio),
            "veces_mes": veces_mes,
            "costo_ventas": float(costo_ventas),
            "inventario_promedio": float(valor_inventario),
            "ideal_min": 15.0,
            "ideal_max": 20.0,
            "alerta": alerta
        }
