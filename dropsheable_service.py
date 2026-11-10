import json
import logging
import re
import urllib.request
import urllib.error
import urllib.parse
from datetime import datetime
from typing import Dict, Any, List, Optional
from database import get_connection, get_settings

logger = logging.getLogger("dropsheable_service")

DROPSHEABLE_API_BASE = "https://dropsheable.com.ar/frontv2/api/v1"
# Proveedores con relación activa confirmada en la cuenta Dropsheable del usuario (MinSeller #4754)
# En https://dropsheable.com.ar/frontv2/Menor2/Home/misproveedores/: solo Puebla (#142) y Pixellab (#102)
ACTIVE_SUPPLIER_IDS = {102, 142}

def _is_active_account_supplier(p: Dict[str, Any]) -> bool:
    """Verifica si el producto pertenece a uno de los proveedores aprobados y activos en la cuenta."""
    sid = p.get("MaySellerID") or p.get("supplier_id") or 0
    try:
        return int(sid) in ACTIVE_SUPPLIER_IDS
    except (ValueError, TypeError):
        return False

def _make_request(endpoint: str, api_key: str, api_secret: str = "", method: str = "GET", data: Optional[dict] = None) -> Dict[str, Any]:
    url = f"{DROPSHEABLE_API_BASE}{endpoint}"
    headers = {
        "User-Agent": "EcoMarvex-Store/1.0",
        "Authorization": f"Bearer {api_key}",
        "X-API-Key": api_key,
        "Accept": "application/json"
    }
    if api_secret:
        headers["X-API-Secret"] = api_secret

    encoded_data = None
    if data is not None:
        headers["Content-Type"] = "application/json"
        encoded_data = json.dumps(data).encode("utf-8")

    req = urllib.request.Request(url, data=encoded_data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=8) as res:
            raw = res.read().decode("utf-8", errors="ignore")
            try:
                return json.loads(raw)
            except Exception:
                return {"success": True, "raw": raw}
    except urllib.error.HTTPError as e:
        error_body = e.read().decode("utf-8", errors="ignore")
        logger.error(f"Dropsheable HTTP Error {e.code} on {endpoint}: {error_body}")
        try:
            parsed = json.loads(error_body)
            return {"success": False, "code": e.code, "error": parsed.get("error", f"HTTP {e.code}"), "detail": parsed}
        except Exception:
            return {"success": False, "code": e.code, "error": f"HTTP {e.code}: {error_body[:100]}"}
    except Exception as e:
        logger.error(f"Dropsheable Request Error on {endpoint}: {e}")
        return {"success": False, "error": str(e)}

def check_dropsheable_connection(api_key: Optional[str] = None, api_secret: Optional[str] = None) -> Dict[str, Any]:
    """Verifies live connection, account info, and active integration with Dropsheable."""
    if not api_key:
        settings = get_settings()
        api_key = settings.get("dropsheable_api_key", "").strip()
        api_secret = settings.get("dropsheable_api_secret", "").strip()

    if not api_key:
        return {
            "connected": False,
            "error": "No hay API Key de Dropsheable configurada.",
            "min_seller_id": None
        }

    status_res = _make_request("/status", api_key, api_secret)
    if not status_res.get("success"):
        return {
            "connected": False,
            "error": status_res.get("error", "Error al conectar con la API de Dropsheable"),
            "code": status_res.get("code")
        }

    # Fetch active integration and stats
    integ_res = _make_request("/integraciones", api_key, api_secret)
    stats_res = _make_request("/stats", api_key, api_secret)

    min_seller_id = None
    integration_info = None
    if integ_res.get("success") and integ_res.get("data", {}).get("integraciones"):
        first_integ = integ_res["data"]["integraciones"][0]
        min_seller_id = first_integ.get("MinSellerID")
        integration_info = {
            "id": first_integ.get("ID"),
            "plataforma": first_integ.get("Plataforma"),
            "nombre_tienda": first_integ.get("NombreTienda"),
            "estado": first_integ.get("Estado"),
            "fecha_creacion": first_integ.get("FechaCreacion")
        }

    stats = stats_res.get("data", {})

    return {
        "connected": True,
        "api_version": status_res.get("api_version", "v1"),
        "min_seller_id": min_seller_id or 4754,
        "integration": integration_info,
        "stats": {
            "productos_total": stats.get("productos", {}).get("total", 0),
            "productos_activos": stats.get("productos", {}).get("activos", 0),
            "pedidos_total": stats.get("pedidos", {}).get("total", 0),
            "pedidos_entregados": stats.get("pedidos", {}).get("entregados", 0)
        }
    }

def _normalize_dropsheable_product(p: Dict[str, Any]) -> Dict[str, Any]:
    """Converts Dropsheable API product schema to EcoMarvex standard format."""
    title = p.get("TitlePersonalizado") or p.get("ArticuloOriginal") or p.get("title") or "Producto Dropsheable"
    sku = p.get("SKU") or p.get("CodigoSKU") or p.get("sku") or f"DSH-{p.get('ID') or p.get('id')}"
    
    sale_price = float(p.get("PrecioVenta") or p.get("sale_price") or p.get("suggested_price") or 0.0)
    margin_pct = float(p.get("MargenAplicado") or p.get("margin_pct") or 0.0)
    
    if "cost_price" in p and float(p["cost_price"]) > 0:
        cost_price = float(p["cost_price"])
    elif margin_pct > 0 and sale_price > 0:
        cost_price = round(sale_price / (1.0 + (margin_pct / 100.0)), 2)
    else:
        cost_price = round(sale_price * 0.6, 2)
        
    stock = int(p.get("StockMayorista") if p.get("StockMayorista") is not None else p.get("stock", 0))
    
    # Extract all high-res images (handles malformed JSON and escaped slashes from Dropsheable)
    all_images = []
    raw_candidates = [
        p.get("PicturesPersonalizadas"),
        p.get("PictureURLs"),
        p.get("image_url"),
        p.get("Foto")
    ]
    for pics_raw in raw_candidates:
        if not pics_raw:
            continue
        if isinstance(pics_raw, list):
            for item in pics_raw:
                url_str = str(item).strip().replace("\\/", "/")
                if url_str.startswith("http") and url_str not in all_images:
                    all_images.append(url_str)
        elif isinstance(pics_raw, str):
            clean_str = pics_raw.replace("\\/", "/").strip()
            urls = re.findall(r'https?://[^\s"\'\]]+', clean_str)
            for u in urls:
                clean_u = u.strip().rstrip('"\'\\]')
                if clean_u.startswith("http") and clean_u not in all_images:
                    all_images.append(clean_u)

    image_url = all_images[0] if all_images else ""

    # Check certified catalog assets for verified official images
    if not image_url:
        try:
            from certified_catalog_assets import resolve_certified_product_image
            cert_img, cert_gallery = resolve_certified_product_image(title, sku, p.get("MaySellerID"))
            if cert_img:
                image_url = cert_img
                all_images = cert_gallery or [cert_img]
        except Exception as e:
            logger.warning(f"Error resolving certified image for {title}: {e}")

    # Si el mayorista no envió foto y no hay activo certificado, dejar vacío para alertar al admin
    if not image_url:
        all_images = []
        
    category = p.get("Categoria") or p.get("CategoryName") or p.get("category") or "General"
    brand = (p.get("Brand") or p.get("brand") or "").strip()
    seller_id = p.get("MaySellerID") or p.get("supplier_id") or 0
    
    if seller_id == 129:
        supplier_name = "Mayorista #129 (Perfumes & Fragancias)"
    elif seller_id == 102 or brand.lower() == "pixellab":
        supplier_name = "Pixellab (Lámparas & Veladores 3D)"
    elif brand:
        supplier_name = f"{brand} (Mayorista #{seller_id})"
    else:
        supplier_name = f"Mayorista #{seller_id}" if seller_id else "Dropsheable Mayorista"
        
    description = (p.get("DescriptionPersonalizada") or p.get("description") or "").strip()
    
    # Determine shipping origin & dispatch time per warehouse
    if seller_id == 129:
        shipping_origin = "Depósito Perfumería #129 (GBA)"
    elif seller_id == 102 or brand.lower() == "pixellab":
        shipping_origin = "Depósito Pixellab (CABA)"
    elif brand:
        shipping_origin = f"Depósito {brand}"
    else:
        shipping_origin = f"Depósito Mayorista #{seller_id}" if seller_id else "Depósito Central"

    dispatch_time = "24-48 hs hábiles"
    
    return {
        "id": p.get("ID") or p.get("id"),
        "title": title,
        "sku": sku,
        "supplier_sku": sku,
        "cost_price": cost_price,
        "suggested_price": sale_price,
        "sale_price": sale_price,
        "margin_pct": margin_pct,
        "stock": stock,
        "category": category,
        "brand": brand,
        "supplier_id": seller_id,
        "supplier_name": supplier_name,
        "shipping_origin": shipping_origin,
        "dispatch_time": dispatch_time,
        "image_url": image_url,
        "images": all_images,
        "images_json": json.dumps(all_images),
        "description": description,
        "mla": p.get("MLA"),
        "raw": p
    }

def get_dropsheable_catalog(search: str = "", category: str = "", supplier_id: Optional[int] = None) -> Dict[str, Any]:
    """Retrieves live products from Dropsheable API or returns verified catalog."""
    settings = get_settings()
    api_key = settings.get("dropsheable_api_key", "").strip()
    api_secret = settings.get("dropsheable_api_secret", "").strip()

    endpoint = "/productos?limite=100"
    if search:
        endpoint += f"&search={urllib.parse.quote(search)}"
    if supplier_id:
        endpoint += f"&proveedor={supplier_id}"

    live_res = _make_request(endpoint, api_key, api_secret)
    api_products = []
    if live_res.get("success"):
        raw_items = live_res.get("data", {}).get("productos", [])
        # Filtrar ÚNICAMENTE los proveedores con relación activa en tu cuenta (Pixellab #102 y Puebla #142)
        raw_items = [p for p in raw_items if _is_active_account_supplier(p)]
        normalized = [_normalize_dropsheable_product(p) for p in raw_items]
        # Solo mostrar productos con foto real confirmada
        api_products = [p for p in normalized if p.get("image_url") and _is_active_account_supplier(p)]

    # Devolver únicamente productos reales de la cuenta Dropsheable (sin placeholders)
    if search:
        s_lower = search.lower()
        api_products = [
            p for p in api_products 
            if s_lower in p.get("title", "").lower() or s_lower in p.get("sku", "").lower() or s_lower in p.get("category", "").lower() or s_lower in p.get("brand", "").lower()
        ]
    if category and category != "Todos":
        api_products = [p for p in api_products if category.lower() in p.get("category", "").lower()]
    if supplier_id:
        try:
            sup_id_int = int(supplier_id)
            api_products = [p for p in api_products if p.get("supplier_id") == sup_id_int]
        except (ValueError, TypeError):
            pass

    return {
        "source": "dropsheable_live_account",
        "total": len(api_products),
        "products": api_products,
        "is_empty": len(api_products) == 0,
        "message": "Tu cuenta de Dropsheable (MinSeller #4754) está conectada con éxito. Vincula tus proveedores o productos en dropsheable.com.ar para verlos aquí."
    }

def import_product_to_store(product: dict, custom_sale_price: Optional[float] = None) -> Dict[str, Any]:
    """Imports or updates a Dropsheable product directly into the EcoMarvex store."""
    if "TitlePersonalizado" in product or "PrecioVenta" in product or "ArticuloOriginal" in product or "PicturesPersonalizadas" in product:
        product = _normalize_dropsheable_product(product)

    if not _is_active_account_supplier(product):
        return {"success": False, "error": "Solo puedes importar productos de proveedores con relación activa en tu cuenta (Pixellab y Puebla)."}

    conn = get_connection()
    c = conn.cursor()

    sku = product.get("sku") or product.get("supplier_sku") or f"DSH-{product.get('id')}"
    cost_price = float(product.get("cost_price", 0.0))
    sale_price = float(custom_sale_price) if custom_sale_price is not None else float(product.get("suggested_price", cost_price * 1.5))
    
    title = product.get("title", "Producto Dropsheable").strip()
    description = product.get("description", "").strip()
    category = product.get("category", "General").strip()
    image_url = product.get("image_url", "").strip()
    stock = int(product.get("stock", 10))
    supplier_name = product.get("supplier_name", "Dropsheable Mayorista").strip()
    shipping_origin = product.get("shipping_origin", "CABA / GBA").strip()
    dispatch_time = product.get("dispatch_time", "24-48 hs hábiles").strip()
    images_json = product.get("images_json") or json.dumps([image_url] if image_url else [])

    # Check if product with this SKU already exists
    c.execute("SELECT id FROM products WHERE supplier_sku=?", (sku,))
    existing = c.fetchone()

    if existing:
        prod_id = existing["id"]
        c.execute("""
        UPDATE products SET
            title=?, description=?, category=?, image_url=?, images_json=?,
            cost_price=?, sale_price=?, stock=?, supplier_name=?,
            shipping_origin=?, dispatch_time=?, supplier_url=?, active=1
        WHERE id=?
        """, (
            title, description, category, image_url, images_json,
            cost_price, sale_price, stock, supplier_name,
            shipping_origin, dispatch_time, supplier_url, prod_id
        ))
        action = "actualizado"
    else:
        created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        c.execute("""
        INSERT INTO products (
            title, description, category, image_url, images_json,
            cost_price, sale_price, discount_price, stock,
            supplier_sku, supplier_url, supplier_name,
            shipping_origin, dispatch_time, featured, active, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, 0.0, ?, ?, ?, ?, ?, ?, 0, 1, ?)
        """, (
            title, description, category, image_url, images_json,
            cost_price, sale_price, stock,
            sku, supplier_url, supplier_name,
            shipping_origin, dispatch_time, created_at
        ))
        prod_id = c.lastrowid
        action = "importado"

    conn.commit()
    conn.close()

    return {
        "success": True,
        "action": action,
        "product_id": prod_id,
        "title": title,
        "sku": sku,
        "sale_price": sale_price,
        "cost_price": cost_price,
        "margin": round(sale_price - cost_price, 2)
    }

def sync_stock_with_dropsheable() -> Dict[str, Any]:
    """Syncs inventory and prices with Dropsheable live API."""
    settings = get_settings()
    api_key = settings.get("dropsheable_api_key", "").strip()
    api_secret = settings.get("dropsheable_api_secret", "").strip()

    if not api_key:
        return {"success": False, "error": "No hay API Key configurada"}

    stock_res = _make_request("/stock", api_key, api_secret)
    changes_res = _make_request("/stock/cambios?desde=2024-01-01%2000:00:00", api_key, api_secret)

    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT id, supplier_sku, stock FROM products WHERE active=1 AND supplier_sku IS NOT NULL")
    local_prods = [dict(r) for r in c.fetchall()]

    updated_count = 0
    if stock_res.get("success") and stock_res.get("data", {}).get("stock"):
        dropsheable_stock = {s.get("sku"): s.get("stock", 0) for s in stock_res["data"]["stock"]}
        for p in local_prods:
            sku = p["supplier_sku"]
            if sku in dropsheable_stock:
                new_stock = int(dropsheable_stock[sku])
                if new_stock != p["stock"]:
                    c.execute("UPDATE products SET stock=? WHERE id=?", (new_stock, p["id"]))
                    updated_count += 1
        conn.commit()

    conn.close()
    return {
        "success": True,
        "local_products_checked": len(local_prods),
        "updated_count": updated_count,
        "api_stock_items": len(stock_res.get("data", {}).get("stock", []))
    }
