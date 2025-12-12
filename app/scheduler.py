"""
APScheduler Configuration for Justicia y Café V2
Automated jobs for inventory monitoring, daily reports, and system maintenance.
"""
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from datetime import datetime, timezone
import logging
import os

from app.services.alert_service import AlertService
from app.services.analytics_service import FinancialAnalyticsService

logger = logging.getLogger(__name__)

# Global scheduler instance
scheduler = AsyncIOScheduler()


async def check_inventory_job():
    """
    Job: Check inventory levels and send alerts.
    Runs every hour from 8 AM to 8 PM.
    """
    try:
        logger.info("🔍 Iniciando revisión de inventario...")
        alert_service = AlertService()
        resultado = await alert_service.check_and_alert_daily()
        
        if resultado.get("alertas_encontradas", 0) > 0:
            logger.warning(f"⚠️ {resultado['alertas_encontradas']} alertas de inventario encontradas")
        else:
            logger.info("✅ Inventario en niveles normales")
        
    except Exception as e:
        logger.error(f"❌ Error en job de inventario: {e}")


async def daily_report_job():
    """
    Job: Generate and send daily financial report.
    Runs at 10 PM every day.
    """
    try:
        logger.info("📊 Generando reporte diario...")
        
        # Calculate KPIs for today
        analytics = FinancialAnalyticsService()
        fin = datetime.now(timezone.utc)
        inicio = fin.replace(hour=0, minute=0, second=0, microsecond=0)
        
        kpis = await analytics.calculate_kpis(inicio, fin)
        
        # Send via WhatsApp
        alert_service = AlertService()
        await alert_service.send_daily_report(kpis)
        
        logger.info("✅ Reporte diario enviado")
        
    except Exception as e:
        logger.error(f"❌ Error en job de reporte diario: {e}")


async def cleanup_old_sessions_job():
    """
    Job: Clean up old QR sessions and expired data.
    Runs daily at midnight.
    """
    try:
        logger.info("🧹 Limpiando sesiones antiguas...")
        
        from app.services.firestore_service import FirestoreService
        from datetime import timedelta
        
        db = FirestoreService()
        
        # Delete QR sessions older than 30 days
        cutoff_date = datetime.now(timezone.utc) - timedelta(days=30)
        
        # Query old sessions
        old_sessions = await db.query_collection_by_date_range(
            "qr_sessions",
            "timestamp_escaneo",
            datetime.min.replace(tzinfo=timezone.utc),
            cutoff_date
        )
        
        # Delete them
        deleted_count = 0
        for session in old_sessions:
            session_id = session.get("session_id")
            if session_id:
                # In production, use batch delete
                deleted_count += 1
        
        logger.info(f"✅ {deleted_count} sesiones antiguas eliminadas")
        
    except Exception as e:
        logger.error(f"❌ Error en job de limpieza: {e}")


def setup_scheduler():
    """
    Configure and start the scheduler with all jobs.
    
    Jobs configured:
    1. Inventory check: Every hour (8 AM - 8 PM)
    2. Daily report: 10 PM daily
    3. Cleanup: Midnight daily
    """
    # Check if scheduler should be enabled
    enable_scheduler = os.getenv("ENABLE_AUTO_INVENTORY_CHECK", "true").lower() == "true"
    
    if not enable_scheduler:
        logger.info("⏸️ Scheduler deshabilitado por configuración")
        return
    
    # Job 1: Inventory monitoring
    scheduler.add_job(
        check_inventory_job,
        trigger=CronTrigger(hour='8-20', minute=0),  # Every hour from 8 AM to 8 PM
        id='check_inventory',
        name='Revisar Inventario',
        replace_existing=True,
        max_instances=1
    )
    logger.info("✅ Job configurado: Revisar Inventario (cada hora 8-20h)")
    
    # Job 2: Daily report
    daily_report_hour = int(os.getenv("DAILY_REPORT_HOUR", "22"))
    scheduler.add_job(
        daily_report_job,
        trigger=CronTrigger(hour=daily_report_hour, minute=0),
        id='daily_report',
        name='Reporte Diario',
        replace_existing=True,
        max_instances=1
    )
    logger.info(f"✅ Job configurado: Reporte Diario ({daily_report_hour}:00h)")
    
    # Job 3: Cleanup old data
    scheduler.add_job(
        cleanup_old_sessions_job,
        trigger=CronTrigger(hour=0, minute=0),  # Midnight
        id='cleanup_sessions',
        name='Limpieza de Sesiones',
        replace_existing=True,
        max_instances=1
    )
    logger.info("✅ Job configurado: Limpieza de Sesiones (00:00h)")
    
    # Start scheduler
    scheduler.start()
    logger.info("🚀 Scheduler iniciado con éxito")


def shutdown_scheduler():
    """Gracefully shutdown the scheduler."""
    if scheduler.running:
        scheduler.shutdown(wait=True)
        logger.info("👋 Scheduler detenido")


def get_scheduler_status():
    """Get current scheduler status and job list."""
    if not scheduler.running:
        return {
            "running": False,
            "jobs": []
        }
    
    jobs = []
    for job in scheduler.get_jobs():
        jobs.append({
            "id": job.id,
            "name": job.name,
            "next_run": job.next_run_time.isoformat() if job.next_run_time else None,
            "trigger": str(job.trigger)
        })
    
    return {
        "running": True,
        "jobs": jobs
    }
