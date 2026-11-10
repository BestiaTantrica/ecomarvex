#!/usr/bin/env python3
"""
📦 Carga y Activación de Stock Real: 10 Perfumes Identity Fragancias
EcoMarvex | ecomarvex.com
"""

import sqlite3
import json
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(__file__), "data", "tienda.db")

PERFUMES = [
    {
        "title": "Perfume Identity Arabian Collection: Type Club de Nuit Intense (50ml EDP)",
        "category": "Colección Árabe / Unisex",
        "image_url": "/static/images/perfumes/club-de-nuit-intense.jpeg",
        "sale_price": 24900.0,
        "discount_price": 28900.0,
        "stock": 1,
        "featured": 1,
        "description": "Edición especial Colección Árabe. Conocido mundialmente como 'La Bomba Negra'. Inspirado en la icónica vibra de Armaf Club de Nuit Intense Man y el linaje de Creed Aventus. Una salida cítrica explosiva de limón y grosella negra que evoluciona hacia un corazón ahumado de abedul y jazmín, cerrando con almizcle, ámbar gris y pachulí. Eau de Parfum de 50ml con estela demoledora y máxima persistencia en piel. Ideal tanto para hombres con carácter como para mujeres audaces.",
        "supplier_name": "EcoMarvex (Stock Propio en Mano)",
        "shipping_origin": "Buenos Aires (Stock Inmediato)",
        "dispatch_time": "Despacho en 24 hs hábiles"
    },
    {
        "title": "Perfume Identity Homme: Type Sauvage (50ml EDP)",
        "category": "Perfumería Masculina",
        "image_url": "/static/images/perfumes/sauvage.jpeg",
        "sale_price": 24900.0,
        "discount_price": 28900.0,
        "stock": 1,
        "featured": 1,
        "description": "Inspiración olfativa de alta gama de Sauvage (Christian Dior). Un estallido vigoroso de bergamota de Calabria y pimienta de Sichuan, combinado con lavanda aromática y el magnetismo ambarado del ambroxan puro. Aroma limpio, fresco y sumamente masculino que genera cumplidos a cada paso. Eau de Parfum 50ml de alta concentración.",
        "supplier_name": "EcoMarvex (Stock Propio en Mano)",
        "shipping_origin": "Buenos Aires (Stock Inmediato)",
        "dispatch_time": "Despacho en 24 hs hábiles"
    },
    {
        "title": "Perfume Identity Femme: Type Good Girl (50ml EDP)",
        "category": "Perfumería Femenina",
        "image_url": "/static/images/perfumes/good-girl.jpeg",
        "sale_price": 24900.0,
        "discount_price": 28900.0,
        "stock": 1,
        "featured": 1,
        "description": "Inspiración olfativa premium de Good Girl (Carolina Herrera). El seductor juego entre la luminosidad floral del jazmín sambac y los nardos con el misterio gourmand del café tostado, almendra, cacao amargo y haba tonka. Una fragancia atrevida, elegante y sensual para noches inolvidables. Eau de Parfum 50ml de fijación prolongada.",
        "supplier_name": "EcoMarvex (Stock Propio en Mano)",
        "shipping_origin": "Buenos Aires (Stock Inmediato)",
        "dispatch_time": "Despacho en 24 hs hábiles"
    },
    {
        "title": "Perfume Identity Homme: Type Invictus (50ml EDP)",
        "category": "Perfumería Masculina",
        "image_url": "/static/images/perfumes/invictus.jpeg",
        "sale_price": 24900.0,
        "discount_price": 28900.0,
        "stock": 1,
        "featured": 0,
        "description": "Inspiración olfativa de Invictus (Paco Rabanne). El aroma de la victoria y la energía. Combina notas marinas refrescantes, pomelo chispeante y hojas de laurel aromáticas con un fondo viril de madera de guayaco, ámbar gris y musgo de roble. Dinámico, juvenil y conquistador. Eau de Parfum 50ml.",
        "supplier_name": "EcoMarvex (Stock Propio en Mano)",
        "shipping_origin": "Buenos Aires (Stock Inmediato)",
        "dispatch_time": "Despacho en 24 hs hábiles"
    },
    {
        "title": "Perfume Identity Homme: Type One Million (50ml EDP)",
        "category": "Perfumería Masculina",
        "image_url": "/static/images/perfumes/one-million.jpeg",
        "sale_price": 24900.0,
        "discount_price": 28900.0,
        "stock": 1,
        "featured": 0,
        "description": "Inspiración olfativa de 1 Million (Paco Rabanne). El clásico seductor de la noche. Notas de mandarina roja y menta fresca que dan paso a un corazón especiado de canela dulce y flor de rosa, asentado sobre cuero rubio, ámbar y maderas preciosas. Calidez, picardía y presencia imponente. Eau de Parfum 50ml.",
        "supplier_name": "EcoMarvex (Stock Propio en Mano)",
        "shipping_origin": "Buenos Aires (Stock Inmediato)",
        "dispatch_time": "Despacho en 24 hs hábiles"
    },
    {
        "title": "Perfume Identity Homme: Type 212 Men (50ml EDP)",
        "category": "Perfumería Masculina",
        "image_url": "/static/images/perfumes/212-men.jpeg",
        "sale_price": 24900.0,
        "discount_price": 28900.0,
        "stock": 1,
        "featured": 0,
        "description": "Inspiración olfativa de 212 Men NYC (Carolina Herrera). La sofisticación urbana y pulcra por excelencia. Notas verdes frescas de césped cortado y petit grain, fusionadas con jengibre picante, gardenia blanca, sándalo cremoso e incienso místico. El perfume ideal para el hombre activo, profesional y elegante de uso diario. Eau de Parfum 50ml.",
        "supplier_name": "EcoMarvex (Stock Propio en Mano)",
        "shipping_origin": "Buenos Aires (Stock Inmediato)",
        "dispatch_time": "Despacho en 24 hs hábiles"
    },
    {
        "title": "Perfume Identity Homme: Type Scandal (50ml EDP)",
        "category": "Perfumería Masculina",
        "image_url": "/static/images/perfumes/scandal.jpeg",
        "sale_price": 24900.0,
        "discount_price": 28900.0,
        "stock": 1,
        "featured": 0,
        "description": "Inspiración olfativa de Scandal Pour Homme (Jean Paul Gaultier). Un golpe maestro de sensualidad adictiva. Acordes de salvia esclarea y mandarina combinados con un corazón dulce de caramelo dorado tostado y haba tonka, con un fondo imponente de vetiver amaderado. Para hombres que pisan fuerte y dejan huella. Eau de Parfum 50ml.",
        "supplier_name": "EcoMarvex (Stock Propio en Mano)",
        "shipping_origin": "Buenos Aires (Stock Inmediato)",
        "dispatch_time": "Despacho en 24 hs hábiles"
    },
    {
        "title": "Perfume Identity Femme: Type La Vie Est Belle (50ml EDP)",
        "category": "Perfumería Femenina",
        "image_url": "/static/images/perfumes/la-vie-est-belle.jpeg",
        "sale_price": 24900.0,
        "discount_price": 28900.0,
        "stock": 1,
        "featured": 0,
        "description": "Inspiración olfativa de La Vie Est Belle (Lancôme). La oda a la belleza y a la felicidad femenina. Exquisito corazón de iris pálido noble, flor de azahar y jazmín sambac, arropado por deliciosas notas de praliné dulce, vainilla tibia, grosellas negras y pachulí. Un aroma dulce, elegante y profundamente reconfortante. Eau de Parfum 50ml.",
        "supplier_name": "EcoMarvex (Stock Propio en Mano)",
        "shipping_origin": "Buenos Aires (Stock Inmediato)",
        "dispatch_time": "Despacho en 24 hs hábiles"
    },
    {
        "title": "Perfume Identity Femme: Type L'Interdit (50ml EDP)",
        "category": "Perfumería Femenina",
        "image_url": "/static/images/perfumes/l-interdit.jpeg",
        "sale_price": 24900.0,
        "discount_price": 28900.0,
        "stock": 1,
        "featured": 0,
        "description": "Inspiración olfativa de L'Interdit (Givenchy). Un tributo a la feminidad atrevida y sin límites. Fusión contrastante entre un bouquet de flores blancas luminosas (nardos opulentos, azahar y jazmín) con la profundidad oscura y terrosa del pachulí y vetiver. Sofisticación pura, misterio y personalidad arrolladora. Eau de Parfum 50ml.",
        "supplier_name": "EcoMarvex (Stock Propio en Mano)",
        "shipping_origin": "Buenos Aires (Stock Inmediato)",
        "dispatch_time": "Despacho en 24 hs hábiles"
    },
    {
        "title": "Perfume Identity Femme: Type Olympéa (50ml EDP)",
        "category": "Perfumería Femenina",
        "image_url": "/static/images/perfumes/olympea.jpeg",
        "sale_price": 24900.0,
        "discount_price": 28900.0,
        "stock": 1,
        "featured": 0,
        "description": "Inspiración olfativa de Olympéa (Paco Rabanne). El perfume de una diosa contemporánea. Una creación magnética que combina mandarina verde y jazmín de agua con un acorde fascinante de vainilla salada, ámbar gris y madera de cachemira. Fresca, sensual y sumamente cautivadora. Eau de Parfum 50ml.",
        "supplier_name": "EcoMarvex (Stock Propio en Mano)",
        "shipping_origin": "Buenos Aires (Stock Inmediato)",
        "dispatch_time": "Despacho en 24 hs hábiles"
    }
]

def populate():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # 1. Desactivar productos antiguos demo
    c.execute("UPDATE products SET active = 0 WHERE title LIKE '%Velador%' OR title LIKE '%Lampara%'")
    print(f"Productos demo de dropshipping desactivados.")

    # 2. Insertar o actualizar los 10 perfumes reales
    inserted = 0
    updated = 0
    for p in PERFUMES:
        c.execute("SELECT id FROM products WHERE title = ? OR image_url = ?", (p["title"], p["image_url"]))
        row = c.fetchone()
        images_json = json.dumps([p["image_url"]])

        if row:
            pid = row[0]
            c.execute("""
            UPDATE products SET
                title = ?, category = ?, image_url = ?, images_json = ?,
                sale_price = ?, discount_price = ?, stock = ?, featured = ?,
                description = ?, supplier_name = ?, shipping_origin = ?,
                dispatch_time = ?, active = 1
            WHERE id = ?
            """, (
                p["title"], p["category"], p["image_url"], images_json,
                p["sale_price"], p["discount_price"], p["stock"], p["featured"],
                p["description"], p["supplier_name"], p["shipping_origin"],
                p["dispatch_time"], pid
            ))
            updated += 1
        else:
            c.execute("""
            INSERT INTO products (
                title, description, category, image_url, images_json, cost_price,
                sale_price, discount_price, stock, supplier_sku, supplier_url,
                supplier_name, shipping_origin, dispatch_time, featured, active, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                p["title"], p["description"], p["category"], p["image_url"], images_json,
                0.0, p["sale_price"], p["discount_price"], p["stock"], "STOCK-REAL", "",
                p["supplier_name"], p["shipping_origin"], p["dispatch_time"],
                p["featured"], 1, now_str
            ))
            inserted += 1

    # 3. Actualizar regla de Envío Gratis a 70.000 (o 3 perfumes) y políticas de entrega
    c.execute("UPDATE settings SET value='70000' WHERE key='free_shipping_min'")
    c.execute("UPDATE settings SET value='Envío 100% GRATIS llevando 3 perfumes o desde $70.000. Retiro en mano / Juntadas entre amigos sin cargo. Para 1 o 2 unidades, envío a convenir según zona.' WHERE key='shipping_policy_text'")
    print("Ajustes de envío gratis ($70.000 / 3 perfumes) actualizados en settings.")

    conn.commit()

    c.execute("SELECT id, title, category, sale_price, stock, active FROM products WHERE active = 1")
    actives = c.fetchall()
    conn.close()

    print(f"✅ Proceso terminado: {inserted} insertados, {updated} actualizados.")
    print(f"📊 Total productos ACTIVOS en catálogo: {len(actives)}")
    for a in actives:
        print(f"  - [{a[0]}] {a[1]} | ${a[3]:,.0f} | Stock: {a[4]} ud | Cat: {a[2]}")

if __name__ == "__main__":
    populate()

