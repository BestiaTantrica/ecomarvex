#!/usr/bin/env python3
"""
📦 Carga y Activación de Stock Real y Catálogo Completo: EcoMarvex & Identity
Sincroniza stock inmediato (10 productos) y catálogo a pedido (Colección Árabe, Masculinos, Femeninos).
"""

import sqlite3
import json
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(__file__), "data", "tienda.db")
JSON_PATH = os.path.join(os.path.dirname(__file__), "data", "active_catalog_products.json")

def populate():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # 1. Desactivar productos antiguos demo si los hay
    c.execute("UPDATE products SET active = 0 WHERE title LIKE '%Velador%' OR title LIKE '%Lampara%'")

    # 2. Cargar catálogo desde JSON activo
    if os.path.exists(JSON_PATH):
        with open(JSON_PATH, "r", encoding="utf-8") as f:
            products = json.load(f)
    else:
        print("No se encontró active_catalog_products.json, saltando carga masiva.")
        products = []

    inserted = 0
    updated = 0

    for p in products:
        c.execute("SELECT id, stock FROM products WHERE title = ?", (p["title"],))
        row = c.fetchone()

        if row:
            pid, current_stock = row
            # Si es Good Girl o Invictus, preservar stock 0 (vendido)
            if "Good Girl" in p["title"] or "Invictus" in p["title"]:
                target_stock = 0
            else:
                target_stock = p.get("stock", 10)

            c.execute("""
            UPDATE products SET
                category = ?, image_url = ?, images_json = ?, sale_price = ?,
                discount_price = ?, stock = ?, featured = ?, description = ?,
                supplier_name = ?, shipping_origin = ?, dispatch_time = ?, active = 1
            WHERE id = ?
            """, (
                p["category"], p["image_url"], p.get("images_json", "[]"),
                p["sale_price"], p["discount_price"], target_stock, p.get("featured", 0),
                p["description"], p.get("supplier_name", "Identity Fragancias"),
                p.get("shipping_origin", "Despacho desde Rosario (Por Encargo)"),
                p.get("dispatch_time", "Demora aprox. 7 a 15 días"),
                pid
            ))
            updated += 1
        else:
            stock = 0 if ("Good Girl" in p["title"] or "Invictus" in p["title"]) else p.get("stock", 10)
            c.execute("""
            INSERT INTO products (
                title, description, category, image_url, images_json, cost_price,
                sale_price, discount_price, stock, supplier_sku, supplier_url,
                supplier_name, shipping_origin, dispatch_time, featured, active, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                p["title"], p["description"], p["category"], p["image_url"],
                p.get("images_json", "[]"), p.get("cost_price", 0.0), p["sale_price"],
                p["discount_price"], stock, p.get("supplier_sku", "CAT-ID"), "",
                p.get("supplier_name", "Identity Fragancias"),
                p.get("shipping_origin", "Despacho desde Rosario (Por Encargo)"),
                p.get("dispatch_time", "Demora aprox. 7 a 15 días"),
                p.get("featured", 0), 1, now_str
            ))
            inserted += 1

    # 3. Registrar venta directa de Good Girl e Invictus si aún no está registrada
    c.execute("SELECT id FROM orders WHERE order_code LIKE 'DIR-%'")
    if not c.fetchone():
        order_code = f"DIR-{datetime.now().strftime('%Y%m%d%H%M%S')}"
        items = [
            {
                "id": 37,
                "title": "Perfume Identity Femme: Type Good Girl (50ml EDP)",
                "quantity": 1,
                "price": 24900.0,
                "line_total": 24900.0,
                "image_url": "/static/images/perfumes/good-girl.jpeg"
            },
            {
                "id": 38,
                "title": "Perfume Identity Homme: Type Invictus (50ml EDP)",
                "quantity": 1,
                "price": 24900.0,
                "line_total": 24900.0,
                "image_url": "/static/images/perfumes/invictus.jpeg"
            }
        ]
        c.execute("""
        INSERT INTO orders (
            order_code, customer_name, customer_email, customer_phone,
            shipping_address, shipping_city, shipping_province, shipping_postal_code,
            payment_method, payment_status, order_status, items_json,
            subtotal, shipping_cost, total, estimated_profit, notes, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            order_code, "Venta Directa / Mano a Mano", "", "Presencial",
            "Retiro en mano", "CABA / GBA", "Buenos Aires", "",
            "efectivo_o_transferencia", "approved", "entregado",
            json.dumps(items, ensure_ascii=False),
            49800.0, 0.0, 49800.0, 49800.0,
            "Venta directa presencial registrada. Pago recibido ($49.800) y stock descontado.",
            now_str
        ))
        print(f"Venta directa {order_code} registrada en orders.")

    # 4. Políticas de envío en settings
    c.execute("UPDATE settings SET value='70000' WHERE key='free_shipping_min'")
    c.execute("UPDATE settings SET value='Envío 100% GRATIS llevando 3 perfumes o desde $70.000. Retiro en mano / Juntadas sin cargo.' WHERE key='shipping_policy_text'")

    conn.commit()

    c.execute("SELECT category, count(*) FROM products WHERE active = 1 GROUP BY category")
    print("\nCategorías activas:")
    for cat, cnt in c.fetchall():
        print(f"  • {cat}: {cnt} productos")

    conn.close()
    print(f"\n✅ Catálogo sincronizado: {inserted} nuevos, {updated} actualizados.")

if __name__ == "__main__":
    populate()
