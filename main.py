import os
import re
import json
import uuid
import logging
import urllib.parse
from datetime import datetime
from typing import Optional, List

from fastapi import FastAPI, Request, HTTPException, Depends, Form, UploadFile, File
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
import requests

from database import (
    init_db, get_connection, get_settings, update_setting,
    save_whatsapp_message, get_whatsapp_history,
    set_whatsapp_human_pause, is_whatsapp_human_paused
)

logger = logging.getLogger("main")
logging.basicConfig(level=logging.INFO)

app = FastAPI(title="Tienda Online Dropshipping", version="1.0.0")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")
TEMPLATES_DIR = os.path.join(BASE_DIR, "templates")

os.makedirs(STATIC_DIR, exist_ok=True)
os.makedirs(TEMPLATES_DIR, exist_ok=True)

UPLOADS_DIR = os.path.join(STATIC_DIR, "uploads")
os.makedirs(UPLOADS_DIR, exist_ok=True)

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
templates = Jinja2Templates(directory=TEMPLATES_DIR)

# Inicializar Base de Datos al arrancar
@app.on_event("startup")
def startup_event():
    init_db()

# ==========================================
# MODELOS Pydantic
# ==========================================
class CartItem(BaseModel):
    product_id: int
    quantity: int

class CheckoutRequest(BaseModel):
    customer_name: str
    customer_phone: str
    customer_email: Optional[str] = ""
    shipping_address: Optional[str] = ""
    shipping_city: Optional[str] = ""
    shipping_province: Optional[str] = ""
    shipping_postal_code: Optional[str] = ""
    payment_method: str # 'mercadopago', 'transferencia', 'whatsapp'
    notes: Optional[str] = ""
    items: List[CartItem]
    referral_code: Optional[str] = ""

class ProductCreateUpdate(BaseModel):
    title: str
    description: Optional[str] = ""
    category: Optional[str] = "Perfumería"
    image_url: Optional[str] = ""
    cost_price: Optional[float] = 0.0
    sale_price: float
    discount_price: Optional[float] = 0.0
    stock: Optional[int] = 1
    supplier_sku: Optional[str] = ""
    supplier_url: Optional[str] = ""
    supplier_name: Optional[str] = "EcoMarvex (Stock Propio)"
    shipping_origin: Optional[str] = "Buenos Aires (Stock Inmediato)"
    dispatch_time: Optional[str] = "Despacho en 24 hs hábiles"
    featured: Optional[int] = 0
    active: Optional[int] = 1

# ==========================================
# RUTAS PÚBLICAS (TIENDA STOREFRONT)
# ==========================================
@app.api_route("/", methods=["GET", "HEAD"], response_class=HTMLResponse)
async def index_page(request: Request):
    settings = get_settings()
    conn = get_connection()
    c = conn.cursor()
    c.execute("""
    SELECT * FROM products 
    WHERE active=1 
    ORDER BY 
        CASE 
            WHEN category LIKE '%Stock Inmediato%' AND stock > 0 THEN 0
            WHEN category LIKE '%Stock Inmediato%' AND stock = 0 THEN 1
            WHEN category LIKE '%Árabe%' THEN 2
            WHEN category LIKE '%Hombre%' THEN 3
            WHEN category LIKE '%Mujer%' THEN 4
            WHEN category LIKE '%Campo%' OR category LIKE '%Semillas%' OR category LIKE '%Huerta%' THEN 5
            WHEN category LIKE '%Antig%' OR category LIKE '%Colecc%' THEN 6
            ELSE 7 
        END,
        featured DESC, id DESC
    """)
    products = [dict(row) for row in c.fetchall()]
    
    for p in products:
        if p.get("images_json"):
            try:
                p["images"] = json.loads(p["images_json"])
            except Exception:
                p["images"] = [p["image_url"]] if p.get("image_url") else []
        else:
            p["images"] = [p["image_url"]] if p.get("image_url") else []
    
    # Categorías únicas ordenadas estratégicamente
    c.execute("""
    SELECT DISTINCT category FROM products 
    WHERE active=1 
    ORDER BY 
        CASE 
            WHEN category LIKE '%Inmediato%' THEN 0
            WHEN category LIKE '%Árabe%' THEN 1
            WHEN category LIKE '%Hombre%' THEN 2
            WHEN category LIKE '%Mujer%' THEN 3
            WHEN category LIKE '%Campo%' OR category LIKE '%Semillas%' OR category LIKE '%Huerta%' THEN 4
            WHEN category LIKE '%Antig%' OR category LIKE '%Colecc%' THEN 5
            ELSE 6 
        END
    """)
    categories = [row["category"] for row in c.fetchall() if row["category"]]
    
    # Emprendimientos / Tiendas Asociadas activas
    c.execute("SELECT id, name, owner_name, phone, code, category_focus, description FROM associates WHERE status='activo' ORDER BY id ASC")
    associated_stores = [dict(row) for row in c.fetchall()]
    conn.close()
    
    return templates.TemplateResponse("index.html", {
        "request": request,
        "settings": settings,
        "products": products,
        "categories": categories,
        "associated_stores": associated_stores
    })

@app.get("/tienda/{store_slug}")
async def store_page_redirect(store_slug: str):
    return RedirectResponse(url=f"/?tienda={store_slug}")

@app.get("/api/public/stores")
async def get_public_stores():
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT id, name, owner_name, code, category_focus, description FROM associates WHERE status='activo' ORDER BY id ASC")
    stores = [dict(r) for r in c.fetchall()]
    conn.close()
    return stores

@app.get("/producto/{product_id}")
async def product_page_redirect(product_id: int):
    return RedirectResponse(url=f"/?producto={product_id}")

@app.get("/api/products")
async def get_products(category: Optional[str] = None):
    conn = get_connection()
    c = conn.cursor()
    if category and category != "Todos":
        c.execute("SELECT * FROM products WHERE active=1 AND category=? ORDER BY id DESC", (category,))
    else:
        c.execute("SELECT * FROM products WHERE active=1 ORDER BY featured DESC, id DESC")
    products = [dict(row) for row in c.fetchall()]
    conn.close()
    for p in products:
        if p.get("images_json"):
            try:
                p["images"] = json.loads(p["images_json"])
            except Exception:
                p["images"] = [p["image_url"]] if p.get("image_url") else []
        else:
            p["images"] = [p["image_url"]] if p.get("image_url") else []
    return products

@app.get("/api/products/{product_id}")
async def get_product_detail(product_id: int):
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM products WHERE id=? AND active=1", (product_id,))
    row = c.fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    prod = dict(row)
    if prod.get("images_json"):
        try:
            prod["images"] = json.loads(prod["images_json"])
        except Exception:
            prod["images"] = [prod["image_url"]] if prod.get("image_url") else []
    else:
        prod["images"] = [prod["image_url"]] if prod.get("image_url") else []
    return prod

@app.post("/api/checkout")
async def create_checkout(data: CheckoutRequest):
    settings = get_settings()
    conn = get_connection()
    c = conn.cursor()
    
    # Validar productos y calcular totales
    items_detail = []
    subtotal = 0.0
    estimated_profit = 0.0
    
    origins = set()
    for item in data.items:
        c.execute("""
        SELECT id, title, sale_price, cost_price, stock, image_url, supplier_sku,
               supplier_name, shipping_origin, dispatch_time
        FROM products WHERE id=? AND active=1
        """, (item.product_id,))
        prod = c.fetchone()
        if not prod:
            continue
            
        # 1. Blindaje de Stock Pre-Checkout (Zero Overselling)
        available_stock = int(prod["stock"] if prod["stock"] is not None else 0)
        if available_stock < item.quantity:
            conn.close()
            raise HTTPException(
                status_code=400,
                detail=f"Stock insuficiente para '{prod['title']}'. Quedan {available_stock} unidades disponibles."
            )
            
        # 2. Guardián de Margen (Evitar ventas a pérdida por descalce de costo)
        cost_price = float(prod["cost_price"] or 0.0)
        sale_price = float(prod["sale_price"] or 0.0)
        if cost_price > 0 and sale_price < cost_price:
            conn.close()
            logger.error(f"ALERTA MARGEN: Producto {prod['id']} con precio de venta menor al costo.")
            raise HTTPException(
                status_code=400,
                detail=f"El producto '{prod['title']}' se encuentra en actualización de precio. Contactanos por WhatsApp."
            )
        
        line_total = sale_price * item.quantity
        line_cost = cost_price * item.quantity
        line_profit = line_total - line_cost
        
        origin = prod["shipping_origin"] or "CABA / GBA"
        origins.add(origin)
        
        subtotal += line_total
        estimated_profit += line_profit
        
        items_detail.append({
            "product_id": prod["id"],
            "title": prod["title"],
            "unit_price": prod["sale_price"],
            "cost_price": prod["cost_price"],
            "quantity": item.quantity,
            "line_total": line_total,
            "supplier_sku": prod["supplier_sku"],
            "supplier_name": prod["supplier_name"] or "Dropsheable Mayorista",
            "shipping_origin": origin,
            "dispatch_time": prod["dispatch_time"] or "24-48 hs hábiles",
            "image_url": prod["image_url"]
        })
        
    if not items_detail:
        conn.close()
        raise HTTPException(status_code=400, detail="El carrito está vacío o los productos no existen.")
        
    flat_rate = float(settings.get("shipping_flat_rate", 0))
    free_min = float(settings.get("free_shipping_min", 0))
    package_count = max(1, len(origins))
    
    if flat_rate > 0:
        if free_min > 0 and subtotal >= (free_min * package_count):
            shipping_cost = 0.0
        else:
            shipping_cost = flat_rate * package_count
    else:
        shipping_cost = 0.0
        
    total = subtotal + shipping_cost
    
    # Descuento por Transferencia Bancaria Directa (0% comisiones)
    discount_amount = 0.0
    try:
        transfer_discount_pct = float(settings.get("bank_transfer_discount_pct") or 10.0)
    except Exception:
        transfer_discount_pct = 10.0

    if data.payment_method == "transferencia" and transfer_discount_pct > 0:
        discount_amount = round(subtotal * (transfer_discount_pct / 100.0), 2)
        total = max(0.0, round(total - discount_amount, 2))
    
    order_code = f"PED-{uuid.uuid4().hex[:6].upper()}"
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    referral_code = (data.referral_code or "").strip().lower()
    
    c.execute("""
    INSERT INTO orders (
        order_code, customer_name, customer_email, customer_phone,
        shipping_address, shipping_city, shipping_province, shipping_postal_code,
        payment_method, payment_status, order_status, tracking_code,
        items_json, subtotal, shipping_cost, total, estimated_profit, notes, created_at,
        referral_code
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        order_code, data.customer_name, data.customer_email, data.customer_phone,
        data.shipping_address, data.shipping_city, data.shipping_province, data.shipping_postal_code,
        data.payment_method, "pending", "nuevo", "",
        json.dumps(items_detail), subtotal, shipping_cost, total, estimated_profit, data.notes, now_str,
        referral_code
    ))
    order_id = c.lastrowid
    conn.commit()
    conn.close()
    
    # Procesar según método de pago
    response_payload = {
        "order_code": order_code,
        "subtotal": subtotal,
        "discount_amount": discount_amount,
        "total": total,
        "payment_method": data.payment_method
    }
    
    # 1. MERCADO PAGO CHECKOUT
    if data.payment_method == "mercadopago":
        access_token = settings.get("mp_access_token")
        if access_token and access_token.strip():
            # Crear Preferencia real en Mercado Pago
            try:
                mp_items = [{
                    "title": it["title"],
                    "quantity": it["quantity"],
                    "unit_price": float(it["unit_price"]),
                    "currency_id": "ARS"
                } for it in items_detail]
                
                if shipping_cost > 0:
                    mp_items.append({
                        "title": "Costo de Envío",
                        "quantity": 1,
                        "unit_price": shipping_cost,
                        "currency_id": "ARS"
                    })
                    
                mp_body = {
                    "items": mp_items,
                    "payer": {
                        "name": data.customer_name,
                        "phone": {"number": data.customer_phone},
                        "email": data.customer_email or "cliente@tienda.com"
                    },
                    "external_reference": order_code,
                    "back_urls": {
                        "success": f"https://ecomarvex.com/?order_success={order_code}",
                        "failure": f"https://ecomarvex.com/?order_failed={order_code}",
                        "pending": f"https://ecomarvex.com/?order_pending={order_code}"
                    },
                    "auto_return": "approved",
                    "notification_url": "https://ecomarvex.com/api/webhooks/mercadopago"
                }
                
                mp_res = requests.post(
                    "https://api.mercadopago.com/checkout/preferences",
                    headers={
                        "Authorization": f"Bearer {access_token}",
                        "Content-Type": "application/json"
                    },
                    json=mp_body,
                    timeout=10
                )
                if mp_res.status_code == 201:
                    pref_data = mp_res.json()
                    response_payload["mp_init_point"] = pref_data.get("init_point")
            except Exception as e:
                response_payload["mp_error"] = str(e)
                
    # 2. WHATSAPP LINK
    elif data.payment_method == "whatsapp":
        wp_phone = settings.get("whatsapp_phone", "")
        clean_phone = "".join(filter(str.isdigit, wp_phone))
        lines = [f"👋 ¡Hola! Acabo de hacer el pedido *{order_code}* en la tienda:"]
        for it in items_detail:
            lines.append(f"• {it['quantity']}x {it['title']} (${it['line_total']:,.0f})")
        lines.append(f"\n*Total:* ${total:,.0f}")
        lines.append(f"*Cliente:* {data.customer_name}")
        lines.append(f"*Teléfono:* {data.customer_phone}")
        if referral_code:
            lines.append(f"*Recomendado por asociado:* {referral_code}")
        if data.shipping_address:
            lines.append(f"*Dirección:* {data.shipping_address}, {data.shipping_city} ({data.shipping_province})")
        lines.append("\n¿Cómo coordinamos el pago y envío?")
        
        msg_encoded = urllib.parse.quote("\n".join(lines))
        response_payload["whatsapp_url"] = f"https://wa.me/{clean_phone}?text={msg_encoded}"
        
    # 3. TRANSFERENCIA
    elif data.payment_method == "transferencia":
        response_payload["bank_info"] = {
            "bank_name": settings.get("bank_name", "Mercado Pago"),
            "bank_holder": settings.get("bank_holder", "Tomas Reis"),
            "bank_cbu": settings.get("bank_cbu", "0000003100017567089887"),
            "bank_alias": settings.get("bank_alias", "vida.rucula"),
            "discount_pct": transfer_discount_pct,
            "discount_amount": discount_amount,
            "final_amount": total
        }
        
    return response_payload

# ==========================================
# WEBHOOK MERCADO PAGO BLINDADO (PRECISIÓN MILITAR)
# ==========================================
@app.api_route("/api/webhooks/mercadopago", methods=["GET", "POST"])
async def mercadopago_webhook(request: Request):
    """
    Recibe notificaciones automáticas de Mercado Pago con:
    1. Verificación criptográfica HMAC-SHA256 del encabezado x-signature.
    2. Fuente de verdad: Consulta API oficial GET /v1/payments/{id}.
    3. Idempotencia y transacciones SQLite BEGIN IMMEDIATE.
    4. Descuento atómico de stock.
    """
    import mercadopago_precision
    from database import DB_PATH
    
    settings = get_settings()
    secret = settings.get("mp_webhook_secret", "").strip()
    access_token = settings.get("mp_access_token") or settings.get("mercadopago_access_token", "").strip()
    
    # 1. Extraer identificadores del pago y firmas
    topic = request.query_params.get("topic") or request.query_params.get("type")
    data_id = request.query_params.get("id") or request.query_params.get("data.id")
    
    if request.method == "POST":
        try:
            body = await request.json()
            topic = topic or body.get("type") or body.get("action")
            if "data" in body and isinstance(body["data"], dict):
                data_id = data_id or body["data"].get("id")
        except Exception:
            pass

    # Si es un ping o no hay data_id, responder 200 OK inmediatamente
    if not data_id:
        return {"status": "ok", "detail": "ping_acknowledged"}
        
    x_signature = request.headers.get("x-signature")
    x_request_id = request.headers.get("x-request-id")
    
    # 2. Validación Criptográfica HMAC-SHA256
    if secret:
        is_valid = mercadopago_precision.verify_signature(
            x_signature=x_signature,
            x_request_id=x_request_id,
            data_id=data_id,
            secret=secret,
            tolerance_sec=0
        )
        if not is_valid:
            logger.warning(f"Firma HMAC inválida en webhook Mercado Pago para payment_id={data_id}. Rechazado.")
            raise HTTPException(status_code=401, detail="Firma de webhook inválida")

    # 3. Consultar la API oficial de Mercado Pago (Fuente de verdad)
    try:
        pdata = mercadopago_precision.fetch_payment_from_mp(data_id, access_token)
    except Exception as e:
        logger.error(f"Error consultando pago {data_id} en API de Mercado Pago: {e}")
        # Respondemos 503 para que Mercado Pago reintente si hubo una caída transitoria de red
        raise HTTPException(status_code=503, detail="Error consultando API de Mercado Pago")

    # 4. Procesamiento Atómico e Idempotente en SQLite
    result = mercadopago_precision.process_verified_payment(pdata, DB_PATH)
    return {"status": "ok", "result": result}

# ==========================================
# RUTAS DE ADMINISTRACIÓN (/admin)
# ==========================================
@app.get("/admin", response_class=HTMLResponse)
async def admin_page(request: Request):
    return templates.TemplateResponse("admin.html", {
        "request": request
    })

@app.post("/api/admin/login")
async def admin_login(pin: str = Form(...)):
    settings = get_settings()
    configured_pin = settings.get("admin_pin", "2011")
    if pin == configured_pin:
        return {"success": True, "token": "admin-authenticated"}
    raise HTTPException(status_code=401, detail="PIN incorrecto")

@app.get("/api/admin/stats")
async def admin_stats():
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM orders")
    total_orders = c.fetchone()[0]
    
    c.execute("SELECT COUNT(*) FROM orders WHERE order_status='nuevo'")
    pending_orders = c.fetchone()[0]
    
    c.execute("SELECT COALESCE(SUM(total), 0) FROM orders WHERE payment_status='approved' OR order_status='pagado'")
    total_revenue = c.fetchone()[0]
    
    c.execute("SELECT COALESCE(SUM(estimated_profit), 0) FROM orders WHERE payment_status='approved' OR order_status='pagado'")
    total_profit = c.fetchone()[0]
    
    c.execute("SELECT COUNT(*) FROM products WHERE stock <= 3 AND active=1")
    low_stock = c.fetchone()[0]
    
    conn.close()
    return {
        "total_orders": total_orders,
        "pending_orders": pending_orders,
        "total_revenue": total_revenue,
        "total_profit": total_profit,
        "low_stock": low_stock
    }

@app.post("/api/admin/upload-image")
async def admin_upload_image(file: UploadFile = File(...)):
    """Sube fotos directamente desde el celular (cámara o galería) o desde la PC."""
    try:
        raw_ext = os.path.splitext(file.filename or "")[1].lower()
        if raw_ext not in [".jpg", ".jpeg", ".png", ".webp", ".gif"]:
            raw_ext = ".jpg"
        
        safe_filename = f"prod_{int(datetime.now().timestamp())}_{uuid.uuid4().hex[:6]}{raw_ext}"
        filepath = os.path.join(UPLOADS_DIR, safe_filename)
        
        contents = await file.read()
        if len(contents) > 20 * 1024 * 1024:
            raise HTTPException(status_code=400, detail="La foto no puede superar los 20MB.")
        
        with open(filepath, "wb") as f:
            f.write(contents)
            
        public_url = f"/static/uploads/{safe_filename}"
        return {"success": True, "url": public_url, "filename": safe_filename}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error procesando subida de imagen: {e}")
        raise HTTPException(status_code=500, detail=f"Error guardando foto: {str(e)}")

@app.get("/api/admin/products")
async def admin_get_products():
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM products ORDER BY id DESC")
    products = [dict(row) for row in c.fetchall()]
    conn.close()
    return products

@app.post("/api/admin/products")
async def admin_create_product(prod: ProductCreateUpdate):
    conn = get_connection()
    c = conn.cursor()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    img_list = [prod.image_url] if prod.image_url else []
    images_json = json.dumps(img_list)
    c.execute("""
    INSERT INTO products (
        title, description, category, image_url, images_json, cost_price, sale_price,
        discount_price, stock, supplier_sku, supplier_url, supplier_name,
        shipping_origin, dispatch_time, featured, active, created_at
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        prod.title, prod.description or "", prod.category or "Perfumería", prod.image_url or "", images_json,
        prod.cost_price or 0.0, prod.sale_price, prod.discount_price or 0.0, prod.stock if prod.stock is not None else 1,
        prod.supplier_sku or "", prod.supplier_url or "", prod.supplier_name or "EcoMarvex (Stock Propio)",
        prod.shipping_origin or "Buenos Aires (Stock Inmediato)", prod.dispatch_time or "Despacho en 24 hs hábiles",
        prod.featured or 0, prod.active if prod.active is not None else 1, now_str
    ))
    conn.commit()
    prod_id = c.lastrowid
    conn.close()
    return {"success": True, "id": prod_id}

@app.put("/api/admin/products/{prod_id}")
async def admin_update_product(prod_id: int, prod: ProductCreateUpdate):
    conn = get_connection()
    c = conn.cursor()
    c.execute("""
    UPDATE products SET
        title=?, description=?, category=?, image_url=?, images_json=?, cost_price=?, sale_price=?,
        discount_price=?, stock=?, supplier_sku=?, supplier_url=?, supplier_name=?,
        shipping_origin=?, dispatch_time=?, featured=?, active=?
    WHERE id=?
    """, (
        prod.title, prod.description or "", prod.category or "Perfumería", prod.image_url or "", json.dumps([prod.image_url] if prod.image_url else []),
        prod.cost_price or 0.0, prod.sale_price, prod.discount_price or 0.0, prod.stock if prod.stock is not None else 1,
        prod.supplier_sku or "", prod.supplier_url or "", prod.supplier_name or "EcoMarvex (Stock Propio)",
        prod.shipping_origin or "Buenos Aires (Stock Inmediato)", prod.dispatch_time or "Despacho en 24 hs hábiles",
        prod.featured or 0, prod.active if prod.active is not None else 1, prod_id
    ))
    conn.commit()
    conn.close()
    return {"success": True}

@app.delete("/api/admin/products/{prod_id}")
async def admin_delete_product(prod_id: int):
    conn = get_connection()
    c = conn.cursor()
    c.execute("DELETE FROM products WHERE id=?", (prod_id,))
    conn.commit()
    conn.close()
    return {"success": True}

@app.get("/api/admin/orders")
async def admin_get_orders():
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM orders ORDER BY id DESC")
    orders = []
    for row in c.fetchall():
        d = dict(row)
        try:
            d["items"] = json.loads(d["items_json"])
        except Exception:
            d["items"] = []
        orders.append(d)
    conn.close()
    return orders

@app.post("/api/admin/orders/manual")
async def admin_create_manual_order(payload: dict):
    """Registra una venta manual/directa en mano o por WhatsApp, descuenta stock y suma a contabilidad."""
    conn = get_connection()
    c = conn.cursor()
    
    product_id = payload.get("product_id")
    customer_name = payload.get("customer_name") or "Venta Directa / Mano a Mano"
    amount = float(payload.get("amount") or 24900.0)
    payment_method = payload.get("payment_method") or "efectivo"
    notes = payload.get("notes") or "Venta manual registrada desde el panel de control."
    referral_code = (payload.get("referral_code") or "").strip().lower()
    
    order_code = f"DIR-{datetime.now().strftime('%Y%m%d%H%M%S')}"
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    items = []
    if product_id:
        c.execute("SELECT id, title, sale_price, image_url, stock FROM products WHERE id=?", (product_id,))
        p = c.fetchone()
        if p:
            items.append({
                "id": p["id"],
                "title": p["title"],
                "quantity": 1,
                "price": amount,
                "line_total": amount,
                "image_url": p["image_url"]
            })
            new_stock = max(0, (p["stock"] or 1) - 1)
            c.execute("UPDATE products SET stock=? WHERE id=?", (new_stock, product_id))
    
    c.execute("""
    INSERT INTO orders (
        order_code, customer_name, customer_email, customer_phone,
        shipping_address, shipping_city, shipping_province, shipping_postal_code,
        payment_method, payment_status, order_status, items_json,
        subtotal, shipping_cost, total, estimated_profit, notes, created_at,
        referral_code
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        order_code, customer_name, "", "Presencial",
        "Retiro en mano", "CABA / GBA", "Buenos Aires", "",
        payment_method, "approved", "entregado",
        json.dumps(items, ensure_ascii=False),
        amount, 0.0, amount, amount, notes, now_str,
        referral_code
    ))
    
    conn.commit()
    conn.close()
    return {"success": True, "order_code": order_code}

@app.put("/api/admin/orders/{order_id}/status")
async def admin_update_order_status(order_id: int, payload: dict):
    new_status = payload.get("order_status")
    payment_status = payload.get("payment_status")
    tracking_code = payload.get("tracking_code")
    
    conn = get_connection()
    c = conn.cursor()
    
    updates = []
    params = []
    if new_status:
        updates.append("order_status=?")
        params.append(new_status)
    if payment_status:
        updates.append("payment_status=?")
        params.append(payment_status)
    if tracking_code is not None:
        updates.append("tracking_code=?")
        params.append(tracking_code)
        
    if updates:
        params.append(order_id)
        c.execute(f"UPDATE orders SET {', '.join(updates)} WHERE id=?", tuple(params))
        conn.commit()
        
    conn.close()
    return {"success": True}

@app.delete("/api/admin/orders/{order_id}")
async def admin_delete_order(order_id: int):
    conn = get_connection()
    c = conn.cursor()
    c.execute("DELETE FROM orders WHERE id=?", (order_id,))
    conn.commit()
    conn.close()
    return {"success": True}

@app.get("/api/admin/settings")
async def admin_get_settings():
    return get_settings()

@app.post("/api/admin/settings")
async def admin_save_settings(payload: dict):
    for k, v in payload.items():
        update_setting(k, str(v))
    return {"success": True}

from ai_service import (
    generate_social_content, generate_whatsapp_reply, ask_dropshipping_advisor
)

@app.post("/api/admin/generate-content")
async def admin_generate_content(payload: dict):
    product_id = payload.get("product_id")
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM products WHERE id=?", (product_id,))
    prod = c.fetchone()
    settings = get_settings()
    conn.close()
    
    if not prod:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
        
    try:
        return generate_social_content(dict(prod), settings)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

class AssistantChatRequest(BaseModel):
    message: str
    history: Optional[List[dict]] = []

@app.post("/api/assistant/chat")
async def store_assistant_chat(req: AssistantChatRequest):
    message = req.message.strip()
    if not message:
        raise HTTPException(status_code=400, detail="El mensaje no puede estar vacío.")
    
    settings = get_settings()
    
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT id, title, category, sale_price, description, image_url, stock FROM products WHERE active = 1 ORDER BY id DESC")
    catalog = [dict(r) for r in c.fetchall()]
    conn.close()
    
    from ai_service import ask_store_assistant
    return ask_store_assistant(message, req.history or [], settings, catalog)

@app.post("/api/admin/ai/whatsapp-reply")
async def admin_ai_whatsapp(payload: dict):
    # Bot de WhatsApp en segundo plano desactivado permanentemente para proteger contactos personales.
    return {"reply": None, "ignored": True, "reason": "whatsapp_bot_disabled"}

@app.post("/api/admin/ai/whatsapp-human-takeover")
async def admin_whatsapp_human_takeover(payload: dict):
    """Permite registrar que Tomás envió un mensaje manual o pausar el bot para un chat."""
    sender_jid = payload.get("sender_jid", "").strip()
    hours = int(payload.get("hours", 12))
    if sender_jid:
        set_whatsapp_human_pause(sender_jid, hours=hours)
        logger.info(f"Pausa humana activada para {sender_jid} por {hours} horas.")
        return {"status": "success", "sender_jid": sender_jid, "paused_hours": hours}
    return {"status": "error", "detail": "Missing sender_jid"}

@app.post("/api/admin/ai/advisor")
async def admin_ai_advisor(payload: dict):
    question = payload.get("question", "").strip()
    if not question:
        raise HTTPException(status_code=400, detail="La consulta no puede estar vacía.")
        
    settings = get_settings()
    try:
        return ask_dropshipping_advisor(question, settings)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ==========================================
# GESTIÓN DE EMPRENDIMIENTOS ASOCIADOS (MARKETPLACE ECOMARVEX)
# ==========================================

@app.get("/api/admin/associates")
async def admin_get_associates():
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM associates ORDER BY id ASC")
    associates = [dict(row) for row in c.fetchall()]
    
    # Contar productos publicados por cada emprendimiento
    c.execute("SELECT id, title, category, store_slug, sale_price, stock FROM products WHERE active=1")
    all_prods = [dict(r) for r in c.fetchall()]
    
    # Obtener todas las órdenes
    c.execute("""
        SELECT referral_code, payment_status, order_status, order_code, total, items_json 
        FROM orders
    """)
    orders = c.fetchall()
    
    # Obtener liquidaciones registradas
    c.execute("SELECT associate_id, SUM(amount) as total_paid FROM associate_payouts GROUP BY associate_id")
    payouts_by_assoc = {row["associate_id"]: (row["total_paid"] or 0.0) for row in c.fetchall()}
    
    conn.close()
    
    result = []
    for a in associates:
        code_lower = (a["code"] or "").strip().lower()
        cat_focus = (a.get("category_focus") or "").strip().lower()
        
        # Productos propios de este emprendimiento
        store_products = [
            p for p in all_prods
            if (p.get("store_slug") or "").strip().lower() == code_lower
            or (cat_focus and cat_focus in (p.get("category") or "").strip().lower())
        ]
        store_prod_ids = {p["id"] for p in store_products}
        
        matching_orders = []
        total_sales = 0.0
        total_items_sold = 0
        
        for o in orders:
            is_approved = (
                o["payment_status"] == "approved"
                or o["order_status"] in ("pagado", "entregado", "despachado")
                or str(o["order_code"]).startswith("DIR-")
            )
            ref_match = (o["referral_code"] or "").strip().lower() == code_lower
            
            # Verificar si la orden contiene productos de este emprendimiento
            order_store_total = 0.0
            order_store_items = 0
            try:
                items = json.loads(o["items_json"])
                for it in items:
                    pid = it.get("id") or it.get("product_id")
                    if pid in store_prod_ids or ref_match:
                        qty = int(it.get("quantity", 1))
                        line_tot = float(it.get("line_total") or (float(it.get("price") or it.get("unit_price") or 0) * qty))
                        order_store_total += line_tot
                        order_store_items += qty
            except Exception:
                if ref_match:
                    order_store_total = float(o["total"] or 0)
                    order_store_items = 1
                    
            if order_store_total > 0 or ref_match:
                matching_orders.append(o)
                if is_approved:
                    total_sales += (order_store_total if order_store_total > 0 else float(o["total"] or 0))
                    total_items_sold += max(1, order_store_items)
                
        comm_type = a.get("commission_type") or "percentage"
        comm_rate = float(a.get("commission_rate") if a.get("commission_rate") is not None else 7.0)
        fixed_amt = float(a.get("fixed_amount") if a.get("fixed_amount") is not None else 1500.0)
        
        # Comisión que gana la plataforma EcoMarvex por darle tráfico, IA y tienda web
        if comm_type == "fixed":
            platform_fee = total_items_sold * fixed_amt
        else:
            platform_fee = total_sales * (comm_rate / 100.0)
            
        entrepreneur_net = max(0.0, total_sales - platform_fee)
        total_paid = float(payouts_by_assoc.get(a["id"], 0.0))
        pending_balance = max(0.0, platform_fee - total_paid)
        
        a_data = dict(a)
        a_data.update({
            "products_count": len(store_products),
            "total_orders": len(matching_orders),
            "approved_orders_count": len(matching_orders),
            "total_sales": round(total_sales, 2),
            "total_items_sold": total_items_sold,
            "platform_fee": round(platform_fee, 2),
            "entrepreneur_net": round(entrepreneur_net, 2),
            "total_earned": round(platform_fee, 2),
            "total_paid": round(total_paid, 2),
            "pending_balance": round(pending_balance, 2),
            "store_url": f"https://ecomarvex.com/?tienda={code_lower}",
            "referral_url": f"https://ecomarvex.com/?tienda={code_lower}"
        })
        result.append(a_data)
        
    return result

@app.post("/api/admin/associates")
async def admin_save_associate(payload: dict):
    conn = get_connection()
    c = conn.cursor()
    
    assoc_id = payload.get("id")
    name = (payload.get("name") or "").strip()
    owner_name = (payload.get("owner_name") or "").strip()
    phone = (payload.get("phone") or "").strip()
    code = (payload.get("code") or "").strip().lower()
    category_focus = (payload.get("category_focus") or name).strip()
    description = (payload.get("description") or "").strip()
    comm_type = payload.get("commission_type") or "percentage"
    comm_rate = float(payload.get("commission_rate") if payload.get("commission_rate") is not None else 7.0)
    fixed_amt = float(payload.get("fixed_amount") if payload.get("fixed_amount") is not None else 1500.0)
    payment_info = (payload.get("payment_info") or "").strip()
    pin_code = (payload.get("pin_code") or "1234").strip()
    notes = (payload.get("notes") or "").strip()
    status = payload.get("status") or "activo"
    
    if not name or not phone:
        conn.close()
        raise HTTPException(status_code=400, detail="El nombre del emprendimiento y el WhatsApp son obligatorios.")
        
    if not code:
        import re
        code = re.sub(r'[^a-zA-Z0-9]', '', name.lower())[:15] or f"tienda{uuid.uuid4().hex[:4]}"
        
    if assoc_id:
        c.execute("SELECT id FROM associates WHERE code=? AND id!=?", (code, assoc_id))
    else:
        c.execute("SELECT id FROM associates WHERE code=?", (code,))
    if c.fetchone():
        conn.close()
        raise HTTPException(status_code=400, detail=f"El identificador de tienda '{code}' ya está en uso.")
        
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    if assoc_id:
        c.execute("""
            UPDATE associates SET 
                name=?, owner_name=?, phone=?, code=?, category_focus=?, description=?,
                commission_type=?, commission_rate=?, fixed_amount=?, payment_info=?, pin_code=?, notes=?, status=?
            WHERE id=?
        """, (name, owner_name, phone, code, category_focus, description, comm_type, comm_rate, fixed_amt, payment_info, pin_code, notes, status, assoc_id))
    else:
        c.execute("""
            INSERT INTO associates (
                name, owner_name, phone, code, category_focus, description,
                commission_type, commission_rate, fixed_amount, payment_info, pin_code, notes, status, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (name, owner_name, phone, code, category_focus, description, comm_type, comm_rate, fixed_amt, payment_info, pin_code, notes, status, now_str))
        assoc_id = c.lastrowid
        
    conn.commit()
    conn.close()
    return {"success": True, "id": assoc_id, "code": code}

@app.post("/api/associates/publish-ai")
async def associate_publish_product_ai(payload: dict):
    """Recibe el mensaje pre-informado o texto natural de WhatsApp + foto de un emprendedor asociado,
    lo procesa con la IA de la web y publica el producto directo en su vidriera propia de EcoMarvex."""
    store_code = (payload.get("store_code") or "").strip().lower()
    raw_text = (payload.get("raw_text") or "").strip()
    image_url = (payload.get("image_url") or "").strip()
    custom_price = payload.get("sale_price")
    custom_stock = payload.get("stock")
    
    if not store_code or not raw_text:
        raise HTTPException(status_code=400, detail="Seleccioná el emprendimiento y escribí los datos del producto.")
        
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM associates WHERE code=?", (store_code,))
    store_row = c.fetchone()
    if not store_row:
        conn.close()
        raise HTTPException(status_code=404, detail="Emprendimiento no encontrado.")
    store = dict(store_row)
    
    settings = get_settings()
    from ai_service import process_associate_product_ai
    ai_prod = process_associate_product_ai(
        raw_text=raw_text,
        store_name=store["name"],
        category_focus=store.get("category_focus") or store["name"],
        settings=settings
    )
    
    final_price = float(custom_price) if custom_price and float(custom_price) > 0 else float(ai_prod["sale_price"])
    final_stock = int(custom_stock) if custom_stock is not None and str(custom_stock).strip() != "" else int(ai_prod["stock"])
    final_category = store.get("category_focus") or ai_prod["category"]
    final_title = ai_prod["title"]
    final_desc = ai_prod["description"]
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    images_list = [image_url] if image_url else []
    
    c.execute("""
        INSERT INTO products (
            title, description, category, image_url, images_json,
            cost_price, sale_price, discount_price, stock,
            supplier_name, shipping_origin, dispatch_time,
            store_slug, store_name, seller_whatsapp,
            featured, active, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, 1, ?)
    """, (
        final_title,
        final_desc,
        final_category,
        image_url,
        json.dumps(images_list, ensure_ascii=False),
        0.0,
        final_price,
        round(final_price * 1.2, 0),
        final_stock,
        store["name"],
        f"Emprendimiento: {store['name']}",
        ai_prod.get("dispatch_time") or "Coordinación directa con el emprendedor",
        store["code"],
        store["name"],
        store["phone"],
        now_str
    ))
    new_prod_id = c.lastrowid
    conn.commit()
    conn.close()
    
    return {
        "success": True,
        "product_id": new_prod_id,
        "title": final_title,
        "description": final_desc,
        "sale_price": final_price,
        "stock": final_stock,
        "category": final_category,
        "store_name": store["name"],
        "store_url": f"https://ecomarvex.com/?tienda={store['code']}"
    }

@app.delete("/api/admin/associates/{associate_id}")
async def admin_delete_associate(associate_id: int):
    conn = get_connection()
    c = conn.cursor()
    c.execute("DELETE FROM associates WHERE id=?", (associate_id,))
    c.execute("DELETE FROM associate_payouts WHERE associate_id=?", (associate_id,))
    conn.commit()
    conn.close()
    return {"success": True}

@app.post("/api/admin/associates/{associate_id}/payout")
async def admin_payout_associate(associate_id: int, payload: dict):
    conn = get_connection()
    c = conn.cursor()
    
    c.execute("SELECT name, phone, code FROM associates WHERE id=?", (associate_id,))
    assoc = c.fetchone()
    if not assoc:
        conn.close()
        raise HTTPException(status_code=404, detail="Asociado no encontrado.")
        
    amount = float(payload.get("amount") or 0.0)
    notes = (payload.get("notes") or "Liquidación de comisiones").strip()
    
    if amount <= 0:
        conn.close()
        raise HTTPException(status_code=400, detail="El monto de liquidación debe ser mayor a 0.")
        
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    c.execute("""
        INSERT INTO associate_payouts (associate_id, amount, notes, paid_at, created_at)
        VALUES (?, ?, ?, ?, ?)
    """, (associate_id, amount, notes, now_str, now_str))
    
    conn.commit()
    conn.close()
    return {"success": True, "associate_name": assoc["name"], "amount": amount}

@app.get("/api/admin/associates/{associate_id}/payouts")
async def admin_get_associate_payouts(associate_id: int):
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM associate_payouts WHERE associate_id=? ORDER BY id DESC", (associate_id,))
    rows = [dict(r) for r in c.fetchall()]
    conn.close()
    return rows

@app.post("/api/admin/dropsheable/analyze")
async def admin_dropsheable_analyze(payload: dict):
    mode = payload.get("mode", "producto").strip()
    query = payload.get("query", "").strip()
    if not query:
        raise HTTPException(status_code=400, detail="Ingresa el producto o proveedor que deseas analizar.")
        
    settings = get_settings()
    try:
        from ai_service import analyze_dropsheable_query
        return analyze_dropsheable_query(mode, query, settings)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ==========================================
# GESTIÓN EN VIVO DROPSHEABLE API HUB
# ==========================================
@app.get("/api/admin/dropsheable/status")
async def admin_dropsheable_status():
    import dropsheable_service
    return dropsheable_service.check_dropsheable_connection()

@app.get("/api/admin/dropsheable/catalog")
async def admin_dropsheable_catalog(search: Optional[str] = "", category: Optional[str] = "", supplier_id: Optional[int] = None):
    import dropsheable_service
    return dropsheable_service.get_dropsheable_catalog(search=search or "", category=category or "", supplier_id=supplier_id)

@app.post("/api/admin/dropsheable/import")
async def admin_dropsheable_import(payload: dict):
    product = payload.get("product")
    if not product:
        raise HTTPException(status_code=400, detail="Faltan datos del producto a importar.")
    custom_sale_price = payload.get("custom_sale_price")
    import dropsheable_service
    return dropsheable_service.import_product_to_store(product, custom_sale_price)

@app.post("/api/admin/dropsheable/sync-stock")
async def admin_dropsheable_sync_stock():
    import dropsheable_service
    return dropsheable_service.sync_stock_with_dropsheable()

# ==========================================
# GESTIÓN DE BOT WHATSAPP WEB (BAILEYS BRIDGE)
# ==========================================
@app.get("/api/admin/whatsapp/status")
async def admin_whatsapp_status():
    try:
        r = requests.get("http://127.0.0.1:3001/status", timeout=2.0)
        return r.json()
    except Exception:
        return {"connected": False, "has_qr": False, "phone": None, "detail": "Servicio de WhatsApp en espera"}

@app.get("/api/admin/whatsapp/qr")
async def admin_whatsapp_qr():
    try:
        r = requests.get("http://127.0.0.1:3001/qr", timeout=3.0)
        return r.json()
    except Exception:
        return {"connected": False, "qr": None, "detail": "Generando QR en el servidor..."}

@app.post("/api/admin/whatsapp/disconnect")
async def admin_whatsapp_disconnect():
    try:
        r = requests.post("http://127.0.0.1:3001/disconnect", timeout=3.0)
        return r.json()
    except Exception as e:
        return {"success": False, "error": str(e)}


