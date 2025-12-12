"""
Main FastAPI Application Entry Point.
Initializes the API, configures CORS, and loads services on startup.
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.api.routers import chat_router, orders_router, menu_router
from app.services.menu_service import get_menu_service
from app.services.gemini_service import get_gemini_service

# V2 Imports
from app.api.routers.inventory import router as inventory_router
from app.api.routers.analytics import router as analytics_router
from app.api.routers.qr import router as qr_router
from app.api.routers.webhook import router as webhook_router
from app.api.routers.payments import router as payments_router
from app.scheduler import setup_scheduler, shutdown_scheduler, get_scheduler_status


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan manager.
    Handles startup and shutdown events.
    """
    # Startup
    print(f"🚀 Iniciando {settings.APP_NAME} v{settings.APP_VERSION}")
    print(f"📍 Ambiente: {settings.ENV}")
    
    # Load menu cache
    menu_service = get_menu_service()
    menu_service.load_menu()
    
    # Initialize Gemini (this will use the loaded menu)
    gemini_service = get_gemini_service()
    
    # Start scheduler (V2)
    print("⏰ Iniciando scheduler...")
    setup_scheduler()
    
    print("✅ Servicios inicializados correctamente")
    
    yield
    
    # Shutdown
    print("⏰ Deteniendo scheduler...")
    shutdown_scheduler()
    print("👋 Cerrando aplicación...")


# Create FastAPI app
app = FastAPI(
    title=settings.APP_NAME,
    description="API para el sistema de pedidos de cafetería con IA",
    version=settings.APP_VERSION,
    lifespan=lifespan,
    docs_url="/docs" if settings.DEBUG else None,
    redoc_url="/redoc" if settings.DEBUG else None
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:8501",  # Streamlit default
        "http://127.0.0.1:8501",
        "http://localhost:3000",  # React dev
        "http://127.0.0.1:3000",
        "*"  # Allow all in development
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(chat_router)
app.include_router(orders_router)
app.include_router(menu_router)

# V2 Routers
app.include_router(inventory_router)
app.include_router(analytics_router)
app.include_router(qr_router)
app.include_router(webhook_router)
app.include_router(payments_router)


@app.get("/")
async def root():
    """Root endpoint with API info."""
    return {
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "running",
        "docs": "/docs" if settings.DEBUG else "disabled",
        "v2_features": {
            "inventory": True,
            "analytics": True,
            "qr_system": True,
            "webhooks": True,
            "payments": True,
            "scheduler": True
        }
    }


@app.get("/health")
async def health():
    """Health check endpoint."""
    menu_service = get_menu_service()
    scheduler_status = get_scheduler_status()
    
    return {
        "status": "healthy",
        "environment": settings.ENV,
        "menu_loaded": menu_service.is_loaded,
        "menu_items": menu_service.item_count,
        "scheduler": scheduler_status
    }


# For direct execution
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG
    )