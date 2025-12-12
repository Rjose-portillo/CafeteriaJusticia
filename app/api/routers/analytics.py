"""
Analytics API Routes for Justicia y Café V2
Financial KPIs and business intelligence.
"""
from fastapi import APIRouter, HTTPException, Query
from typing import Dict, Any, Optional
from datetime import datetime, timedelta, timezone

from app.services.analytics_service import FinancialAnalyticsService


router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/kpis")
async def get_kpis(
    fecha_inicio: Optional[str] = Query(
        None,
        description="Start date (ISO format: 2024-01-01). Defaults to today."
    ),
    fecha_fin: Optional[str] = Query(
        None,
        description="End date (ISO format: 2024-01-31). Defaults to today."
    ),
    dias: int = Query(
        1,
        ge=1,
        le=365,
        description="Number of days to analyze (if dates not provided)"
    ),
    incluir_labor: bool = Query(
        True,
        description="Include labor cost in prime cost calculation"
    )
) -> Dict[str, Any]:
    """
    Calculate all 5 critical KPIs for a date range.
    
    KPIs:
    1. Costo Primo (Prime Cost): Food Cost + Labor Cost
    2. Merma (Waste): Spoilage percentage
    3. Ticket Promedio por Hora: Average ticket by hour
    4. Food Cost Percentage: COGS as % of sales
    5. Rotación de Inventario: Inventory turnover
    
    Returns comprehensive financial analysis.
    """
    service = FinancialAnalyticsService()
    
    # Parse dates
    if fecha_inicio and fecha_fin:
        try:
            inicio = datetime.fromisoformat(fecha_inicio.replace("Z", "+00:00"))
            fin = datetime.fromisoformat(fecha_fin.replace("Z", "+00:00"))
        except ValueError:
            raise HTTPException(
                status_code=400,
                detail="Invalid date format. Use ISO format: 2024-01-01"
            )
    else:
        # Default: last N days
        fin = datetime.now(timezone.utc)
        inicio = fin - timedelta(days=dias)
    
    # Calculate KPIs
    kpis = await service.calculate_kpis(
        fecha_inicio=inicio,
        fecha_fin=fin,
        incluir_labor_cost=incluir_labor
    )
    
    return kpis


@router.get("/dashboard-summary")
async def get_dashboard_summary() -> Dict[str, Any]:
    """
    Quick summary for dashboard (last 24 hours).
    
    Returns simplified metrics for quick overview.
    """
    service = FinancialAnalyticsService()
    
    fin = datetime.now(timezone.utc)
    inicio = fin - timedelta(days=1)
    
    kpis = await service.calculate_kpis(inicio, fin)
    
    # Extract key metrics
    food_cost = kpis["kpis"]["food_cost_percentage"]
    ticket = kpis["kpis"]["ticket_promedio_hora"]
    merma = kpis["kpis"]["merma"]
    
    return {
        "periodo": "Últimas 24 horas",
        "ventas_totales": food_cost["ventas"],
        "ticket_promedio": ticket["promedio_global"],
        "food_cost_porcentaje": food_cost["porcentaje"],
        "merma_valor": merma["valor_total"],
        "alertas": {
            "food_cost": food_cost["alerta"],
            "merma": merma["alerta"]
        },
        "hora_pico": ticket["hora_pico"]
    }
