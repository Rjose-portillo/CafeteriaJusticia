"""
Advanced Seeding Script for Justicia y Café V2
Seeds: Insumos, Recetas, Productos del Menú, Pedidos Históricos

IMPORTANT: This script DOES NOT delete/clean existing data to avoid 403 errors.
It creates new documents with unique IDs.
"""
import asyncio
from datetime import datetime, timezone, timedelta
from decimal import Decimal
import os

# Setup environment
os.environ.setdefault("GOOGLE_CLOUD_PROJECT", "justicia-cafe")

from app.services.firestore_service import FirestoreService
from app.models.financial_models import (
    Insumo, Receta, ProductoMenu, ComponenteReceta,
    UnidadMedida
)


async def seed_insumos(db: FirestoreService):
    """Seed base ingredients."""
    print("🌱 Seeding insumos...")
    
    insumos = [
        {
            "insumo_id": "INS-CAFE-001",
            "nombre": "Café Espresso Grano",
            "categoria": "Café",
            "unidad_medida": "g",
            "costo_por_unidad": 0.50,  # $0.50 MXN per gram
            "proveedor": "Café Importado SA",
            "stock_actual": 5000,  # 5 kg
            "stock_minimo": 1000,
            "activo": True
        },
        {
            "insumo_id": "INS-LECHE-001",
            "nombre": "Leche Entera Pasteurizada",
            "categoria": "Lácteos",
            "unidad_medida": "ml",
            "costo_por_unidad": 0.02,  # $0.02 MXN per ml
            "proveedor": "Lácteos del Valle",
            "stock_actual": 20000,  # 20 liters
            "stock_minimo": 5000,
            "activo": True
        },
        {
            "insumo_id": "INS-VASO-G",
            "nombre": "Vaso Desechable 16oz",
            "categoria": "Desechables",
            "unidad_medida": "pz",
            "costo_por_unidad": 1.50,
            "proveedor": "Empaques Ecológicos",
            "stock_actual": 500,
            "stock_minimo": 100,
            "activo": True
        },
        {
            "insumo_id": "INS-TAPA-G",
            "nombre": "Tapa para Vaso 16oz",
            "categoria": "Desechables",
            "unidad_medida": "pz",
            "costo_por_unidad": 0.80,
            "proveedor": "Empaques Ecológicos",
            "stock_actual": 500,
            "stock_minimo": 100,
            "activo": True
        },
        {
            "insumo_id": "INS-AZUCAR-001",
            "nombre": "Azúcar Refinada",
            "categoria": "Endulzantes",
            "unidad_medida": "g",
            "costo_por_unidad": 0.02,
            "proveedor": "Distribuidora Central",
            "stock_actual": 10000,  # 10 kg
            "stock_minimo": 2000,
            "activo": True
        },
        {
            "insumo_id": "INS-PAN-BAGEL",
            "nombre": "Bagel Natural",
            "categoria": "Panadería",
            "unidad_medida": "pz",
            "costo_por_unidad": 8.00,
            "proveedor": "Panadería Artesanal",
            "stock_actual": 50,
            "stock_minimo": 10,
            "activo": True
        }
    ]
    
    for insumo in insumos:
        await db.set_document("insumos", insumo["insumo_id"], insumo)
        print(f"   ✓ {insumo['nombre']}")
    
    print(f"✅ {len(insumos)} insumos creados\n")


async def seed_recetas(db: FirestoreService):
    """Seed product recipes."""
    print("🌱 Seeding recetas...")
    
    recetas = [
        {
            "receta_id": "REC-LATTE-G",
            "producto_id": "PROD-LATTE-G",
            "nombre_producto": "Latte Grande",
            "componentes": [
                {
                    "insumo_id": "INS-CAFE-001",
                    "nombre_insumo": "Café Espresso Grano",
                    "cantidad": 18,
                    "unidad": "g",
                    "costo_unitario": 0.50
                },
                {
                    "insumo_id": "INS-LECHE-001",
                    "nombre_insumo": "Leche Entera",
                    "cantidad": 250,
                    "unidad": "ml",
                    "costo_unitario": 0.02
                },
                {
                    "insumo_id": "INS-VASO-G",
                    "nombre_insumo": "Vaso 16oz",
                    "cantidad": 1,
                    "unidad": "pz",
                    "costo_unitario": 1.50
                },
                {
                    "insumo_id": "INS-TAPA-G",
                    "nombre_insumo": "Tapa",
                    "cantidad": 1,
                    "unidad": "pz",
                    "costo_unitario": 0.80
                }
            ],
            "tiempo_preparacion_min": 4,
            "rendimiento": 1,
            "version": 1,
            "activa": True,
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "receta_id": "REC-BAGEL-SAL",
            "producto_id": "PROD-BAGEL-SAL",
            "nombre_producto": "Bagel de Salmón",
            "componentes": [
                {
                    "insumo_id": "INS-PAN-BAGEL",
                    "nombre_insumo": "Bagel Natural",
                    "cantidad": 1,
                    "unidad": "pz",
                    "costo_unitario": 8.00
                }
                # Add more ingredients (cream cheese, salmon, etc.) in production
            ],
            "tiempo_preparacion_min": 3,
            "rendimiento": 1,
            "version": 1,
            "activa": True,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
    ]
    
    for receta in recetas:
        await db.set_document("recetas", receta["receta_id"], receta)
        
        # Calculate cost
        costo_total = sum(
            c["cantidad"] * c["costo_unitario"]
            for c in receta["componentes"]
        )
        print(f"   ✓ {receta['nombre_producto']} - Costo: ${costo_total:.2f}")
    
    print(f"✅ {len(recetas)} recetas creadas\n")


async def seed_productos_menu(db: FirestoreService):
    """Seed menu products."""
    print("🌱 Seeding productos del menú...")
    
    productos = [
        {
            "producto_id": "PROD-LATTE-G",
            "nombre": "Latte Grande",
            "categoria": "Bebidas",
            "precio_venta": 45.00,
            "receta_id": "REC-LATTE-G",
            "costo_receta": 16.30,  # Calculated from recipe
            "margen_bruto": 28.70,
            "margen_porcentaje": 63.78,
            "activo": True,
            "disponible": True,
            "popularidad": 0,
            "tiempo_preparacion": 4
        },
        {
            "producto_id": "PROD-BAGEL-SAL",
            "nombre": "Bagel de Salmón",
            "categoria": "Alimentos",
            "precio_venta": 75.00,
            "receta_id": "REC-BAGEL-SAL",
            "costo_receta": 8.00,  # Simplified
            "margen_bruto": 67.00,
            "margen_porcentaje": 89.33,
            "activo": True,
            "disponible": True,
            "popularidad": 0,
            "tiempo_preparacion": 3
        }
    ]
    
    for producto in productos:
        await db.set_document("productos_menu", producto["producto_id"], producto)
        print(f"   ✓ {producto['nombre']} - ${producto['precio_venta']:.2f} (Margen: {producto['margen_porcentaje']:.1f}%)")
    
    print(f"✅ {len(productos)} productos creados\n")


async def seed_pedidos_historicos(db: FirestoreService):
    """Seed 5 historical orders for analytics."""
    print("🌱 Seeding pedidos históricos...")
    
    base_time = datetime.now(timezone.utc) - timedelta(days=1)
    
    pedidos = []
    for i in range(5):
        pedido = {
            "id": f"PED-HIST-{i+1:03d}",
            "id_cliente": f"+521555555{i:04d}",
            "fecha_creacion": (base_time + timedelta(hours=i*2)).isoformat(),
            "items": [
                {
                    "nombre_producto": "Latte Grande",
                    "cantidad": 1 + (i % 2),
                    "precio_unitario": 45.00,
                    "costo_unitario": 16.30,
                    "tiempo_prep_unitario": 4
                }
            ],
            "total": 45.00 * (1 + (i % 2)),
            "estado": "entregado",
            "metodo_pago": "efectivo",
            "tiempo_preparacion_total": 4 * (1 + (i % 2))
        }
        pedidos.append(pedido)
    
    for pedido in pedidos:
        await db.set_document("pedidos", pedido["id"], pedido)
        print(f"   ✓ {pedido['id']} - ${pedido['total']:.2f}")
    
    print(f"✅ {len(pedidos)} pedidos históricos creados\n")


async def main():
    """Run all seeding operations."""
    print("=" * 60)
    print("JUSTICIA Y CAFÉ V2 - ADVANCED SEEDING")
    print("=" * 60)
    print()
    
    db = FirestoreService()
    
    try:
        await seed_insumos(db)
        await seed_recetas(db)
        await seed_productos_menu(db)
        await seed_pedidos_historicos(db)
        
        print("=" * 60)
        print("✅ SEEDING COMPLETADO EXITOSAMENTE")
        print("=" * 60)
        print()
        print("Próximos pasos:")
        print("1. Verificar datos en Firestore Console")
        print("2. Probar explosión de recetas: POST /inventory/explotar-receta")
        print("3. Consultar KPIs: GET /analytics/kpis")
        print()
        
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        raise


if __name__ == "__main__":
    asyncio.run(main())
