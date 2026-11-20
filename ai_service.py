import os
import re
import json
import sqlite3
import logging
import requests
import difflib
import unicodedata
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, List, Optional, Tuple

logger = logging.getLogger("ai_service")

# Model fallback cascade
GEMINI_MODELS = [
    "gemini-3.5-flash-lite",
    "gemini-3.8-flash"
]

def get_available_keys(settings: Dict[str, Any]) -> List[str]:
    """Collects all configured Gemini keys without duplicates."""
    keys = []
    
    # 1. Primary key from settings or env
    primary = settings.get("gemini_api_key", "").strip() or os.getenv("GEMINI_API_KEY", "").strip()
    if primary:
        for k in primary.replace("\n", ",").split(","):
            k = k.strip()
            if k and k not in keys:
                keys.append(k)
                
    # 2. Backup key
    backup = settings.get("gemini_api_key_backup", "").strip() or os.getenv("GEMINI_API_KEY_BACKUP", "").strip()
    if backup:
        for k in backup.replace("\n", ",").split(","):
            k = k.strip()
            if k and k not in keys:
                keys.append(k)
                
    return keys

def execute_gemini_cascade(prompt: str, settings: Dict[str, Any], is_json: bool = False) -> Tuple[str, str]:
    """
    Executes prompt across available keys and models in cascade order.
    Returns (response_text, model_used).
    """
    keys = get_available_keys(settings)
    if not keys:
        raise Exception("No hay ninguna Gemini API Key configurada. Agrega al menos una en Configuración.")

    errors = []
    
    for key in keys:
        for model in GEMINI_MODELS:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"
            gen_cfg = {
                "maxOutputTokens": 2048,
                "temperature": 0.7,
                "thinkingConfig": {"thinkingLevel": "minimal"}
            }
            if is_json:
                gen_cfg["responseMimeType"] = "application/json"

            payload = {
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": gen_cfg
            }
            try:
                res = requests.post(url, json=payload, timeout=10)
                if res.status_code == 200:
                    data = res.json()
                    candidates = data.get("candidates", [])
                    if candidates and "content" in candidates[0]:
                        parts = candidates[0]["content"].get("parts", [])
                        texts = [p.get("text", "") for p in parts if "text" in p]
                        if texts:
                            text = "".join(texts).strip()
                            return text, model
                    errors.append(f"Model {model}: respuesta vacía de Google")
                elif res.status_code == 429:
                    # Cuota excedida para esta key, probar con la siguiente key/modelo
                    errors.append(f"Key ...{key[-6:]} / {model}: Cuota excedida (429)")
                    break # Salta a la siguiente clave
                elif res.status_code == 404:
                    # Modelo en desuso o no disponible
                    errors.append(f"Model {model}: 404 No disponible")
                    continue # Prueba siguiente modelo
                else:
                    errors.append(f"Model {model}: HTTP {res.status_code}")
            except Exception as e:
                errors.append(f"Model {model}: error de conexión ({str(e)})")
                
    raise Exception(f"Todas las claves y modelos de IA fallaron. Detalles: {'; '.join(errors[:4])}")

def generate_social_content(product: Dict[str, Any], settings: Dict[str, Any]) -> Dict[str, Any]:
    """Generates viral social media pack for a product."""
    store_name = settings.get("store_name", "EcoMarvex")
    prompt = f"""
Eres el director de marketing digital de "{store_name}" (e-commerce argentino en ecomarvex.com).
Tu misión es crear una campaña viral para redes sociales (TikTok, Reels, Instagram) para vender este producto:

- Producto: {product.get('title')}
- Categoría: {product.get('category')}
- Precio de venta al público: ${product.get('sale_price', 0):,.0f} ARS
- Descripción: {product.get('description', '')}

Genera un JSON EXACTO con esta estructura:
{{
  "tiktok_hook": "Frase impactante de 3 segundos para captar la atención en TikTok o Instagram Reel",
  "tiktok_script": "Guión rápido de 30-45 segundos explicando qué mostrar en cámara y qué decir (paso a paso)",
  "instagram_caption": "Texto completo para el post de Instagram con emojis, beneficios del producto y llamada a comprar en ecomarvex.com (con cuotas y envíos a todo el país)",
  "hashtags": "8 a 10 hashtags virales (#EcoMarvex, #DropshippingArgentina, #Ofertas, etc.)",
  "selling_points": ["Beneficio clave 1", "Beneficio clave 2", "Beneficio clave 3"]
}}
Responde ÚNICAMENTE con el objeto JSON puro, sin bloques markdown de código.
"""
    raw_text, model_used = execute_gemini_cascade(prompt, settings, is_json=True)
    if raw_text.startswith("```"):
        raw_text = raw_text.split("\n", 1)[1]
    if raw_text.endswith("```"):
        raw_text = raw_text.rsplit("\n", 1)[0]
    result = json.loads(raw_text.strip())
    result["model_used"] = model_used
    return result

def normalize_text(text: str) -> str:
    """Removes accents, lowercase, and normalizes text for robust search."""
    if not text:
        return ""
    text = unicodedata.normalize('NFD', text.lower())
    text = ''.join(c for c in text if unicodedata.category(c) != 'Mn')
    return re.sub(r'[^a-z0-9\s]', ' ', text).strip()

PERFUME_PROFILES = {
    "club_de_nuit": {
        "gender": "Colección Árabe / Unisex (Aroma imponente con gran carácter)",
        "notes": "Limón jugoso, piña, abedul ahumado, jazmín, ámbar gris y almizcle",
        "insp": "La 'Bomba Negra' árabe, inspirado en Armaf Club de Nuit Intense Man y el ADN de Creed Aventus",
        "target": "unisex",
    },
    "sauvage": {
        "gender": "Hombre (Masculino fresco especiado / Seductor)",
        "notes": "Bergamota de Calabria, pimienta de Sichuan, lavanda aromática y ambroxan puro",
        "insp": "Inspirado en Sauvage de Christian Dior",
        "target": "hombre",
    },
    "good_girl": {
        "gender": "Mujer (Femenino audaz, sensual y misterioso)",
        "notes": "Almendra, café tostado, nardo, jazmín sambac, cacao puro y haba tonka",
        "insp": "Inspirado en Good Girl de Carolina Herrera",
        "target": "mujer",
    },
    "invictus": {
        "gender": "Hombre (Acuático fresco amaderado / Juvenil y triunfal)",
        "notes": "Notas marinas cristalinas, pomelo amargo, laurel y madera de guayaco",
        "insp": "Inspirado en Invictus de Paco Rabanne",
        "target": "hombre",
    },
    "one_million": {
        "gender": "Hombre (Cálido especiado cuero / Fiestero y nocturno)",
        "notes": "Mandarina roja sanguina, menta, canela picante, cuero ámbar y maderas nobles",
        "insp": "Inspirado en 1 Million de Paco Rabanne",
        "target": "hombre",
    },
    "212_men": {
        "gender": "Hombre (Verde amaderado urbano / Sofisticado y pulcro)",
        "notes": "Hojas verdes cortadas, jengibre picante, sándalo cremoso e incienso",
        "insp": "Inspirado en 212 Men NYC de Carolina Herrera",
        "target": "hombre",
    },
    "scandal": {
        "gender": "Hombre (Amaderado oriental gourmand / Seducción adictiva)",
        "notes": "Salvia esclarea, caramelo dorado tostado, haba tonka y vetiver terroso",
        "insp": "Inspirado en Scandal Pour Homme de Jean Paul Gaultier",
        "target": "hombre",
    },
    "la_vie_est_belle": {
        "gender": "Mujer (Floral frutal gourmand / Radiante y dulce)",
        "notes": "Iris pálido noble, jazmín, praliné acaramelado, vainilla suave y pachulí",
        "insp": "Inspirado en La Vie Est Belle de Lancôme",
        "target": "mujer",
    },
    "l_interdit": {
        "gender": "Mujer (Floral blanco amaderado / Sofisticado y atrevido)",
        "notes": "Nardos opulentos, flor de azahar, jazmín, pachulí terroso y vetiver",
        "insp": "Inspirado en L'Interdit de Givenchy",
        "target": "mujer",
    },
    "olympea": {
        "gender": "Mujer (Ámbar floral con acorde único de vainilla salada)",
        "notes": "Mandarina verde, jazmín de agua, flor de jengibre, vainilla salada y madera de cachemira",
        "insp": "Inspirado en Olympéa de Paco Rabanne",
        "target": "mujer",
    }
}

def get_perfume_profile(product: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Obtiene el perfil olfativo ya sea por coincidencia en el título o ID."""
    title = (product.get("title") or "").lower()
    if "club de nuit" in title or "arabian" in title:
        return PERFUME_PROFILES.get("club_de_nuit")
    if "sauvage" in title:
        return PERFUME_PROFILES.get("sauvage")
    if "good girl" in title:
        return PERFUME_PROFILES.get("good_girl")
    if "invictus" in title:
        return PERFUME_PROFILES.get("invictus")
    if "one million" in title or "1 million" in title or "millon" in title:
        return PERFUME_PROFILES.get("one_million")
    if "212" in title:
        return PERFUME_PROFILES.get("212_men")
    if "scandal" in title:
        return PERFUME_PROFILES.get("scandal")
    if "la vie est belle" in title or "vide es bella" in title:
        return PERFUME_PROFILES.get("la_vie_est_belle")
    if "interdit" in title:
        return PERFUME_PROFILES.get("l_interdit")
    if "olympea" in title or "olimpea" in title:
        return PERFUME_PROFILES.get("olympea")
    return None

def get_catalog_context(customer_message: str, product_title: Optional[str] = None, free_shipping_val: float = 80000.0, transfer_discount_pct: float = 10.0) -> str:
    """Dynamically queries the SQLite database using intelligent fuzzy matching and real-time inventory."""
    try:
        from database import get_connection
        conn = get_connection()
        c = conn.cursor()

        # 1. Si viene con título de producto explícito (ej: click desde la web)
        if product_title:
            c.execute(
                "SELECT id, title, sale_price, stock, category, shipping_origin, dispatch_time FROM products WHERE active = 1 AND title LIKE ? LIMIT 2",
                (f"%{product_title[:25]}%",)
            )
            rows = c.fetchall()
            if rows:
                conn.close()
                res = "PRODUCTO CONSULTADO DESDE LA WEB:\n"
                for r in rows:
                    p = dict(r)
                    disc_price = p['sale_price'] * (1 - transfer_discount_pct / 100.0)
                    free_ship = p['sale_price'] >= free_shipping_val
                    extra_perfume = ""
                    prof = get_perfume_profile(p)
                    if prof:
                        extra_perfume = f"  * Género/Perfil: {prof['gender']} | Notas: {prof['notes']} ({prof['insp']})\n"
                    res += (
                        f"- {p['title']} (ID: {p['id']})\n"
                        f"  * Precio web: ${p['sale_price']:,.0f} ARS | Con Transferencia ({transfer_discount_pct:.0f}% OFF): ${disc_price:,.0f} ARS\n"
                        f"  * Stock: {p['stock']} unidad{'es' if p['stock'] != 1 else ''} ({'¡ÚLTIMA UNIDAD!' if p['stock'] == 1 else 'Disponible'})\n"
                        f"{extra_perfume}"
                        f"  * Envío: {'¡ENVÍO 100% GRATIS a todo el país!' if free_ship else 'Envío económico a coordinar'}\n"
                        f"  * Link directo para comprar: https://ecomarvex.com/?p={p['id']}\n"
                    )
                return res

        # 2. Cargar todos los productos activos para matching fuzzy en memoria (<30 productos, ultrarrápido)
        c.execute("SELECT id, title, sale_price, stock, category, shipping_origin, dispatch_time FROM products WHERE active = 1")
        products = [dict(r) for r in c.fetchall()]
        conn.close()

        if not products:
            return "Catálogo vacío o en mantenimiento."

        q_norm = normalize_text(customer_message)

        q_tokens = [t for t in q_norm.split() if len(t) >= 2]
        ignore_tokens = {
            "hola", "buenas", "buenos", "tardes", "dias", "noches", "precio", "cuanto", "sale", 
            "tenes", "tienen", "stock", "envio", "envios", "hacen", "puedo", "comprar", "donde", 
            "estan", "gratis", "costo", "pago", "cuotas", "para", "como", "esta", "este", "unos", 
            "unas", "sobre", "productos", "ecomarvex", "consulta", "queria", "hacer", "una", "por",
            "el", "la", "los", "las", "un", "una", "unos", "unas", "de", "del", "al", "es", "son", 
            "en", "con", "que", "me", "te", "se", "hombre", "hombres", "mujer", "mujeres", 
            "masculino", "femenino", "femenina", "unisex", "varon", "chico", "chica", "novio", "novia"
        }
        filtered_tokens = [t for t in q_tokens if t not in ignore_tokens]
        if not filtered_tokens:
            filtered_tokens = q_tokens

        scored = []
        for p in products:
            p_title_norm = normalize_text(p["title"])
            p_cat_norm = normalize_text(p["category"])
            p_full = f"{p_title_norm} {p_cat_norm}"
            p_tokens = p_full.split()

            # A. Contención directa de tokens
            contained_count = sum(1 for tok in filtered_tokens if tok in p_full)
            containment_score = contained_count / len(filtered_tokens) if filtered_tokens else 0

            # B. Similitud token a token (tolerancia a typos como "kamrah" -> "khamrah", "qahua" -> "qahwa")
            token_similarity_sum = 0
            for q_tok in filtered_tokens:
                best_sim = max((difflib.SequenceMatcher(None, q_tok, t_tok).ratio() for t_tok in p_tokens), default=0)
                token_similarity_sum += best_sim
            avg_token_sim = token_similarity_sum / len(filtered_tokens) if filtered_tokens else 0

            # C. Similitud global de texto
            overall_sim = difflib.SequenceMatcher(None, q_norm, p_title_norm).ratio()

            final_score = max(containment_score * 0.9, avg_token_sim * 0.85, overall_sim)
            if final_score >= 0.55:
                scored.append((final_score, p))

        scored.sort(key=lambda x: x[0], reverse=True)

        # Si encontramos una coincidencia específica de alta precisión
        if scored and scored[0][0] >= 0.65:
            top_score, top_p = scored[0]
            disc_price = top_p['sale_price'] * (1 - transfer_discount_pct / 100.0)
            free_ship = top_p['sale_price'] >= free_shipping_val
            extra_perfume = ""
            prof = get_perfume_profile(top_p)
            if prof:
                extra_perfume = f"  * Género/Perfil: {prof['gender']} | Notas: {prof['notes']} ({prof['insp']})\n"
            res = "PRODUCTO EXACTO ENCONTRADO EN NUESTRO STOCK:\n"
            res += (
                f"- {top_p['title']} (ID: {top_p['id']})\n"
                f"  * Precio de lista/web: ${top_p['sale_price']:,.0f} ARS\n"
                f"  * Precio con Transferencia Bancaria ({transfer_discount_pct:.0f}% OFF): ${disc_price:,.0f} ARS\n"
                f"  * Stock disponible: {top_p['stock']} unidad{'es' if top_p['stock'] != 1 else ''} ({'¡ÚLTIMA UNIDAD DISPONIBLE!' if top_p['stock'] == 1 else 'Disponible'})\n"
                f"{extra_perfume}"
                f"  * Envío: {'¡ENVÍO 100% GRATIS a todo el país!' if free_ship else 'Envío accesible por Andreani o Correo Argentino'}\n"
                f"  * LINK DIRECTO AL PRODUCTO: https://ecomarvex.com/?p={top_p['id']}\n"
            )
            return res

        # 2.1 Búsqueda temática por GÉNERO o COLECCIÓN (Hombre / Mujer / Árabe / Unisex)
        wants_men = any(w in q_norm for w in ["hombre", "hombres", "masculino", "varon", "varones", "novio", "marido", "papa", "padre"])
        wants_women = any(w in q_norm for w in ["mujer", "mujeres", "femenino", "femenina", "chica", "novia", "esposa", "mama", "madre"])
        wants_arabe = any(w in q_norm for w in ["arabe", "arabes", "oriental", "orientales", "dubai", "club de nuit", "bomba negra"])
        wants_unisex = any(w in q_norm for w in ["unisex", "ambos", "pareja", "compartir"])

        if wants_men or wants_women or wants_arabe or wants_unisex:
            matching_perfumes = []
            for p in products:
                prof = get_perfume_profile(p)
                if prof:
                    if wants_arabe and ("arabe" in p['category'].lower() or "club de nuit" in p['title'].lower()):
                        matching_perfumes.append((p, prof))
                    elif wants_men and prof['target'] in ["hombre", "unisex"]:
                        matching_perfumes.append((p, prof))
                    elif wants_women and prof['target'] in ["mujer", "unisex"]:
                        matching_perfumes.append((p, prof))
                    elif wants_unisex and prof['target'] == "unisex":
                        matching_perfumes.append((p, prof))

            if matching_perfumes:
                tag = "COLECCIÓN ÁRABE" if wants_arabe else ("HOMBRE" if wants_men else ("MUJER" if wants_women else "UNISEX"))
                res = f"OPCIONES DE PERFUMERÍA RECOMENDADAS PARA {tag} EN STOCK:\n"
                for p, prof in matching_perfumes[:4]:
                    disc_price = p['sale_price'] * (1 - transfer_discount_pct / 100.0)
                    free_ship = p['sale_price'] >= free_shipping_val
                    ship_txt = "Envío Gratis" if free_ship else "Envío accesible"
                    res += (
                        f"- {p['title']} (ID: {p['id']})\n"
                        f"  * Perfil: {prof['gender']} | Notas: {prof['notes']}\n"
                        f"  * Precio: ${p['sale_price']:,.0f} ARS (${disc_price:,.0f} transf.) | Stock: {p['stock']} un. ({ship_txt})\n"
                        f"  * Link directo: https://ecomarvex.com/?p={p['id']}\n"
                    )
                return res
            
            # Caso 2: Coincidencias múltiples o búsqueda de categoría (ej: "perfumes arabes")
            res = "PRODUCTOS COINCIDENTES EN STOCK:\n"
            for _, p in scored[:4]:
                disc_price = p['sale_price'] * (1 - transfer_discount_pct / 100.0)
                free_ship = p['sale_price'] >= free_shipping_val
                ship_txt = "Envío Gratis" if free_ship else "Envío a convenir"
                perf_tag = ""
                prof = get_perfume_profile(p)
                if prof:
                    perf_tag = f" [{prof['gender'].split('(')[0].strip()}]"
                res += f"- {p['title']}{perf_tag} | Precio: ${p['sale_price']:,.0f} ARS (Stock: {p['stock']} un., {ship_txt}) -> Link: https://ecomarvex.com/?p={p['id']}\n"
            return res

        # Si preguntó por algo genérico sin tokens específicos
        if any(w in q_norm for w in ["catalogo", "que venden", "productos", "tienda", "opciones", "rubros"]):
            cats = {}
            for p in products:
                cat = p["category"]
                cats[cat] = cats.get(cat, 0) + 1
            res = "RUBROS DISPONIBLES EN ECOMARVEX (ecomarvex.com):\n"
            for cat, count in cats.items():
                res += f"- {cat} ({count} productos disponibles)\n"
            return res

        return "No se encontraron coincidencias para este producto exacto en el stock activo. Indica con amabilidad que no disponemos de ese artículo en este momento o consulta si busca alguna alternativa."
    except Exception as e:
        logger.warning(f"Error extrayendo contexto de catálogo para WhatsApp: {e}")
        return ""

# Lista de términos y triggers inequívocos de la tienda, fragancias, web y anuncios
STORE_INBOUND_KEYWORDS = [
    # Marca y canales web/redes
    "ecomarvex", "eco marvex", "tienda", "web", "pagina", "página", "sitio", "catalogo", "catálogo",
    # Colección y Fragancias
    "perfume", "perfumes", "fragancia", "fragancias", "aroma", "aromas", "edp", "eau de parfum",
    "sauvage", "club de nuit", "good girl", "invictus", "one million", "1 million", "millon",
    "212", "scandal", "la vie est belle", "interdit", "olympea", "olimpea",
    "arabe", "árabe", "arabes", "árabes", "oriental", "bomba negra", "contratipo", "equivalencia",
    "semilla", "semillas", "calendula", "alcaucil", "antiguedad", "antigüedad", "sifon", "sifón",
    # Intención de compra / pedidos / transacciones
    "comprar", "precio", "cuanto sale", "cuánto sale", "cuanto cuesta", "cuánto cuesta",
    "stock", "disponible", "disponibles", "envio", "envíos", "envío", "gratis", "flete",
    "transferencia", "alias", "cbu", "mercadopago", "mercado pago", "descuento", "10%",
    "orden", "pedido", "comprobante", "pago", "abonar", "retiro", "juntada", "encuentro", "reunion",
    # Redes y Anuncios
    "anuncio", "publicacion", "publicación", "video", "reel", "reels", "tiktok", "estado", "historia", "vi el", "vi tu", "vengo de",
    # Red de Asociados y Revendedores
    "asociado", "asociados", "asociada", "revendedor", "revendedores", "revendedora", "revender", "comision", "comisiones", "ingreso extra", "ganar plata", "vender"
]

def is_store_related_message(text: str) -> bool:
    """Detecta si el mensaje proviene de la tienda web, de un anuncio o consulta por productos del catálogo."""
    t = normalize_text(text)
    return any(k in t for k in STORE_INBOUND_KEYWORDS)

def should_ignore_message(text: str) -> Tuple[bool, str]:
    """Instant rule-based filter to prevent bot answering family reels, confused queries, and non-store topics."""
    t = text.strip().lower()
    
    # 1. Signos de puntuación sueltos o confusión ("?", "quien sos", etc.)
    if t in {"?", "??", "???", "¿?", "eh?", "eh", "que?", "que", "¿que?", "quien sos", "quien sos?", "¿quien sos?", "te equivocaste", "te confundiste"}:
        return True, "confused_or_punctuation"
        
    # 2. Enlaces a redes sociales externas (Instagram, TikTok, Reels, YouTube) sin mención explícita a la tienda
    has_social_link = any(domain in t for domain in ["instagram.com", "tiktok.com", "facebook.com", "fb.watch", "youtu.be", "youtube.com/shorts", "twitter.com", "x.com"])
    if has_social_link:
        if not is_store_related_message(t):
            return True, "external_social_share"
            
    # 3. Temas totalmente ajenos / animales / inmuebles / familia / proveedores
    out_of_scope_words = ["gallina", "gallinas", "pollo", "pollos", "tractor", "inmueble", "departamento", "auto", "camioneta", "moto", "alquiler", "asado", "partido", "futbol", "nenas", "colegio", "mama", "papa", "abuela", "nonna"]
    if any(re.search(r'\b' + re.escape(w) + r'\b', t) for w in out_of_scope_words):
        return True, "out_of_scope_topic"
        
    # 4. Valores absurdos que no pertenecen al catálogo (+1 millón de pesos: $1.800.000, $4.800.000)
    if re.search(r'(\$?\s?[1-9]\d{0,2}(\.\d{3}){2,})', t) or "millon" in t or "millones" in t:
        if "one million" not in t and "1 million" not in t:
            return True, "price_above_catalog_limit"
        
    return False, ""

def generate_whatsapp_reply(
    customer_message: str, 
    product_title: Optional[str], 
    settings: Dict[str, Any],
    sender_jid: Optional[str] = None,
    history: Optional[List[Dict[str, Any]]] = None
) -> Dict[str, Any]:
    """Drafts an authentic, human Argentine WhatsApp reply like a top-tier retail salesperson.
    Maintains conversation memory, respects night hours with daytime followup notice,
    and closes sales with direct product links without robotic boilerplate spam."""
    
    # FILTRO DE ENTRADA EXCLUSIVO: Si es un contacto NUEVO (sin historial comercial previo)
    # y el mensaje no contiene ningún término de la tienda/anuncios/perfumes, IGNORAR SILENCIOSAMENTE.
    # Esto protege contra proveedores, amigos, familiares y contactos personales de Tomás.
    is_first_contact = not history or len(history) == 0
    if is_first_contact and not is_store_related_message(customer_message) and not product_title:
        logger.info(f"WhatsApp mensaje de nuevo contacto {sender_jid} IGNORADO (no es lead de la tienda/redes): '{customer_message[:60]}'")
        return {"reply": None, "ignored": True, "reason": "not_store_inbound_lead", "model_used": "inbound_lead_gate"}

    # Pre-filtrado estricto contra mensajes familiares, reels ajenos o signos sueltos
    should_ignore, ignore_reason = should_ignore_message(customer_message)
    if should_ignore:
        return {"reply": None, "ignored": True, "reason": ignore_reason, "model_used": "pre_filter"}

    store_name = settings.get("store_name", "EcoMarvex")
    bank_alias = settings.get("bank_alias", "vida.rucula")
    bank_cbu = settings.get("bank_cbu", "0000003100017567089887")
    bank_holder = settings.get("bank_holder", "Tomas Reis")
    bank_name = settings.get("bank_name", "Mercado Pago")
    
    try:
        free_shipping_val = float(settings.get("free_shipping_min") or 70000)
    except Exception:
        free_shipping_val = 70000.0
    if free_shipping_val <= 0:
        free_shipping_val = 70000.0
        free_shipping_val = 80000.0
    if free_shipping_val <= 0:
        free_shipping_val = 80000.0

    try:
        transfer_discount_pct = float(settings.get("bank_transfer_discount_pct") or 10)
    except Exception:
        transfer_discount_pct = 10.0

    # Hora actual en Argentina (UTC-3)
    art_time = datetime.now(timezone(timedelta(hours=-3)))
    is_night = art_time.hour >= 21 or art_time.hour < 9

    # Analizar memoria conversacional del historial
    already_greeted = False
    already_notified_night = False
    history_formatted = ""

    if history and len(history) > 0:
        history_formatted = "HISTORIAL RECIENTE DE ESTE CHAT:\n"
        for item in history[-6:]:
            role_label = "Cliente" if item.get("role") == "user" else "Vendedor EcoMarvex"
            msg_content = item.get("message", "").strip()
            history_formatted += f"[{role_label}]: {msg_content}\n"
            
            if item.get("role") == "assistant":
                msg_lower = msg_content.lower()
                if any(g in msg_lower for g in ["hola", "buen dia", "buenas", "que bueno que te comuniques"]):
                    already_greeted = True
                if any(w in msg_lower for w in ["mañana", "horario comercial", "arranca el deposito", "equipo te reconfirma"]):
                    already_notified_night = True

    catalog_context = get_catalog_context(customer_message, product_title, free_shipping_val, transfer_discount_pct)

    # Instrucciones de horario nocturno / horario comercial
    if is_night:
        if not already_notified_night:
            night_instruction = f"""
HORARIO ACTUAL: {art_time.strftime('%H:%M')} hs (Horario nocturno / fuera de depósito).
PAUTA DE ATENCIÓN NOCTURNA:
- Bríndale toda la información precisa (precio, stock y link) para que si el cliente desea comprarlo ahora mismo en la web con tarjeta o envío gratis, pueda hacerlo de inmediato.
- Al final de la respuesta, añade con total naturalidad y tono humano (NUNCA como aviso robótico):
  "Te paso los datos para que no te lo ganen. Igual mañana a la mañana cuando arranca el depósito Tomás o uno de los chicos te reconfirma todo por acá."
- IMPORTANTE: Esto solo se dice una vez en la conversación.
"""
        else:
            night_instruction = f"""
HORARIO ACTUAL: {art_time.strftime('%H:%M')} hs.
PAUTA NOCTURNA: Ya le avisaste en un mensaje anterior que mañana el equipo reconfirma todo. ¡NO LO VUELVAS A REPETIR!
"""
    else:
        night_instruction = f"""
HORARIO ACTUAL: {art_time.strftime('%H:%M')} hs (Horario comercial activo).
- Atiende de forma directa, cálida y eficiente como el vendedor oficial de la tienda.
"""

    prompt = f"""
Eres un vendedor real, cálido y profesional de la tienda online argentina "{store_name}" (ecomarvex.com).
Atiendes clientes exclusivamente por WhatsApp con el objetivo de brindar asesoramiento impecable y concretar ventas.
El dueño del número también usa este teléfono para su vida personal (familia, amigos).

MENSAJE ENTRANTE DEL CLIENTE:
"{customer_message}"

{f'Producto consultado desde la web: {product_title}' if product_title else ''}

{history_formatted if history_formatted else 'Nueva conversación (primer contacto).'}

INFORMACIÓN COMERCIAL DE REFERENCIA (INTERNA):
- Envío Gratis: Bonificado llevando 3 o más perfumes (o en compras desde $70.000 ARS a todo el país).
- Para 1 o 2 perfumes: Envío accesible a convenir según zona (por Andreani o Correo Argentino) o Retiro en Mano / Juntada entre amigos Sin Cargo.
- Descuento Transferencia: {transfer_discount_pct:.0f}% OFF inmediato. Alias: {bank_alias} | CBU: {bank_cbu} (Titular: {bank_holder}, {bank_name}).
- Web Oficial: https://ecomarvex.com

DATOS EN VIVO DEL CATÁLOGO PARA ESTA CONSULTA:
{catalog_context}

{night_instruction}

FILTRO DE SEGURIDAD (CRÍTICO):
- Si el mensaje es personal, familiar, de amigos, de proveedores o totalmente ajeno a una compra en EcoMarvex (ej: "hola pa", "a qué hora comemos", "¿viste el partido?", "te llegaron las cajas", "te paso la lista", llamadas casuales, etc.):
  Responde ÚNICAMENTE la palabra: IGNORAR

REGLAS ESTRICTAS DE REDACCIÓN (HUMANO, VENDEDOR Y CERO ROBOT):
1. CERO CHOCLOS PUBLICITARIOS: Está TERMINANTEMENTE PROHIBIDO pegar en cada mensaje párrafos prefabricados con el CBU, Alias o textos de fletes.
2. {'YA LO SALUDASTE: En el historial ya hubo un saludo previo. ¡NO VUELVAS A DECIR "Hola!", "¡Hola! ¿Cómo andás?", ve directo a responder su consulta.' if already_greeted else 'Saluda cálidamente con tono argentino ("¡Hola! ¿Cómo estás?", "¡Buenas! Sí...") y responde de inmediato.'}
3. EXACTITUD DE PRECIOS: Si pregunta por un producto específico, dale el precio EXACTO que figura en los DATOS EN VIVO. NUNCA inventes precios.
4. ENLACE DIRECTO: Si se habla de un producto específico, pásale el enlace directo (ej: https://ecomarvex.com/?p=XX) para que pueda verlo y comprarlo con un click.
5. DATOS BANCARIOS (CBU/ALIAS): SOLO pásalos si el cliente pregunta expresamente *"cómo te pago"*, *"pásame el CBU"*, *"quiero transferir"* o confirma que se lo reserve.
6. CIERRE DE VENTA: Remata siempre con una pregunta natural para ayudarlo a definir (ej: "¿Te gustaría que te lo reserve?", "¿Querés que te pase los datos para transferir o preferís con tarjeta en la web?").
7. EXTENSIÓN: Máximo 2 a 4 líneas cortas. Natural, sin sonar a bot corporativo.
8. CONSULTAS SOBRE EMPRENDIMIENTOS ASOCIADOS / PUBLICAR SUS PROPIOS PRODUCTOS EN LA WEB:
   Si alguien consulta por asociar su emprendimiento o publicar sus propios productos en ecomarvex.com (ej. antigüedades, semillas, productos químicos, artesanías, etc.):
   Explícale con calidez que EcoMarvex funciona como una comunidad de emprendimientos asociados donde cada emprendedor tiene su propia vidriera/tienda web dentro del sitio (ej. ecomarvex.com/?tienda=su-marca) para compartir tráfico.
   - Publicar sus productos es 100% gratis y lo gestionan fácil enviando la foto y una ficha breve por WhatsApp o directo al cargador IA de la web.
   - El cobro es súper justo y sin vueltas: solo dejan una comisión mínima solidaria (entre 5% y 7%) únicamente cuando se concreta una venta.
   Dile que Tomás se comunicará para habilitarle su vidriera propia y pasarle el formato de carga rápida.

Devuelve únicamente el texto del mensaje listo para enviar al cliente.
"""
    reply, model_used = execute_gemini_cascade(prompt, settings, is_json=False)
    cleaned = (reply or "").strip()
    if cleaned.upper() == "IGNORAR" or cleaned.upper().startswith("IGNORAR"):
        return {"reply": None, "ignored": True, "reason": "personal_or_unrelated", "model_used": model_used}

    return {"reply": cleaned, "ignored": False, "model_used": model_used}

# Directorio verificado de Proveedores Reales activos en Dropsheable Argentina
DROPSHEABLE_REAL_SUPPLIERS = """
Directorio de Proveedores Reales activos en Dropsheable (dropsheable.com.ar):
1. TecnoWholesale Argentina (CABA) - Especialidad: Auriculares TWS, Smartwatches, cargadores, accesorios celulares y gadgets. Despacho: 24hs.
2. Por Algo Paso (Ramos Mejía, GBA Oeste) - Especialidad: Lámparas de diseño, humidificadores, bazar y productos virales de TikTok/Instagram. Despacho: 24-48hs.
3. SUCHIN Autopartes (CABA / GBA) - Especialidad: Soportes de celular magnéticos para auto, infladores portátiles, accesorios vehiculares. Despacho: 24hs.
4. Sina Artículos del Hogar (CABA / GBA) - Especialidad: Pequeños electrodomésticos (freidoras sin aceite, pavas eléctricas, licuadoras), cocina. Despacho: 24-48hs.
5. MayoristaNet (CABA) - Especialidad: Electrónica de consumo masivo, parlantes Bluetooth, aros de luz, micrófonos. Despacho: 24hs.
6. Lumina (Ituzaingó, GBA Oeste) - Especialidad: Belleza, cuidado personal, cepillos secadores iónicos, perfiladoras. Despacho: 24-48hs.
7. Proveedora Insumos Médicos & Fit (CABA) - Especialidad: Masajeadores de percusión, tensiómetros, bienestar y fitness. Despacho: 24hs.
"""

def ask_dropshipping_advisor(question: str, settings: Dict[str, Any]) -> Dict[str, Any]:
    """Provides direct, actionable advice on real Dropsheable suppliers, products, and operational steps."""
    prompt = f"""
Eres el asesor operativo y comercial de la tienda EcoMarvex (ecomarvex.com) con base en Argentina.
Conocimiento de proveedores reales en Dropsheable:
{DROPSHEABLE_REAL_SUPPLIERS}

Consulta del dueño de la tienda:
"{question}"

REGLAS ESTRICTAS DE RESPUESTA:
1. NADA DE TEXTO GENÉRICO NI INTRODUCCIONES LARGAS. Ve directamente al grano.
2. Si pregunta por productos o rubros, indica qué proveedor real de Dropsheable lo tiene, su ubicación de despacho y costo/precio sugerido aproximado.
3. Brinda pasos de acción concretos: qué buscar exactamente en dropsheable.com.ar y cómo proceder.
4. Mantén la respuesta breve (máximo 3 o 4 viñetas directas).
"""
    advice, model_used = execute_gemini_cascade(prompt, settings, is_json=False)
    return {"advice": advice, "model_used": model_used}

def analyze_dropsheable_query(mode: str, query: str, settings: Dict[str, Any]) -> Dict[str, Any]:
    """Analyzes real products and suppliers for Dropsheable Argentina with concrete numbers and zero fluff."""
    prompt = f"""
Eres el analista de compras mayoristas de EcoMarvex (ecomarvex.com).
Conocimiento de proveedores reales en Dropsheable:
{DROPSHEABLE_REAL_SUPPLIERS}

Modo: {mode}
Consulta: "{query}"

REGLAS ESTRICTAS:
- Cero teoría o rellenos de consultoría. Solo datos concretos y orientación práctica inmediata.
- Detalla:
  1. Proveedor real sugerido en Dropsheable y zona de despacho (CABA / GBA).
  2. Rango de costo mayorista real vs. PVP sugerido en Argentina.
  3. Flete estimado (Andreani/Correo ~$6.500 ARS) y viabilidad de venderlo solo o en combo.
  4. Pasos exactos a dar en dropsheable.com.ar para vincularte con ese proveedor y sumarlo a tu catálogo.
- Máximo 4 secciones cortas y contundentes.
"""
    advice, model_used = execute_gemini_cascade(prompt, settings, is_json=False)
    return {"analysis": advice, "model_used": model_used}


def ask_store_assistant(
    user_message: str,
    history: List[Dict[str, str]],
    settings: Dict[str, Any],
    catalog: List[Dict[str, Any]]
) -> Dict[str, Any]:
    """
    Asesor Virtual de Ventas y Atención al Cliente para la tienda online de EcoMarvex.
    Responde consultas de fragancias, notas olfativas, promociones y envíos,
    y deriva con 1 clic a WhatsApp con Tomás con el mensaje pre-armado.
    """
    import urllib.parse
    store_name = settings.get("store_name", "EcoMarvex")
    wa_phone = settings.get("whatsapp_phone", "+5492323331513")
    clean_wa_phone = re.sub(r"\D", "", wa_phone)
    if not clean_wa_phone:
        clean_wa_phone = "5492323331513"

    # Formatear catálogo activo para el prompt
    catalog_lines = []
    for p in catalog:
        pid = p.get("id")
        title = p.get("title", "")
        cat = p.get("category", "")
        price = p.get("sale_price", 0)
        desc = p.get("description", "")
        catalog_lines.append(
            f"- [ID: {pid}] {title} | Categoría: {cat} | Precio: ${price:,.0f} ARS\n  Detalles y Notas: {desc}"
        )
    catalog_text = "\n".join(catalog_lines) if catalog_lines else "Sin productos cargados."

    # Formatear historial reciente
    hist_lines = []
    if history:
        for turn in history[-6:]:
            role = turn.get("role", "user")
            content = turn.get("content", "").strip()
            if role == "user":
                hist_lines.append(f"Cliente: {content}")
            else:
                hist_lines.append(f"Asesor: {content}")
    history_text = "\n".join(hist_lines) if hist_lines else "Sin historial previo (primera consulta)."

    prompt = f"""
Sos el Asesor Experto en Fragancias y Perfumería de la tienda online "{store_name}" (ecomarvex.com).
Tu misión es atender a los visitantes de la web, responder con exactitud lo que pregunten sobre fragancias, notas olfativas, durabilidad, precios y envíos, y guiarlos para comprar en la web o coordinar directamente por WhatsApp con Tomás Reis.

CATÁLOGO REAL EN STOCK DISPONIBLE EN LA TIENDA:
{catalog_text}

POLÍTICAS COMERCIALES Y PROMOCIONES VIGENTES:
1. FORMATO Y CALIDAD: Fragancias de autor concentración Eau de Parfum (EDP) 50ml. Gran proyección y fijación en piel/ropa (8 a 12 hs).
2. PRECIO OFICIAL: $24.900 ARS cada una.
3. 10% DE DESCUENTO EXTRA: Abonando por Transferencia Bancaria directa (Alias / CBU), queda en $22.410 ARS cada perfume.
4. PROMOCIÓN ESTRELLA DE ENVÍO: Llevando 3 perfumes (o compras desde $70.000), el ENVÍO ES 100% GRATIS a todo el país por Andreani.
5. RETIRO EN MANO / JUNTADAS: En zona Luján y alrededores de Buenos Aires, el retiro en mano o entrega en juntadas entre amigos es SIN CARGO (se coordina con Tomás).
6. ATENCIÓN PERSONALIZADA: Tomás atiende de manera directa por WhatsApp (+{clean_wa_phone}).

HISTORIAL DE LA CONVERSACIÓN:
{history_text}

NUEVA CONSULTA DEL VISITANTE:
"{user_message}"

REGLAS DE RESPUESTA:
- Tono: Súper amable, educado, empático y natural argentino (usá "vos", "mirá", "te cuento", etc.). Cero respuestas robóticas.
- Claridad: Respuestas concisas y atractivas, usando negritas y emojis con buen gusto.
- Exactitud: Si preguntan por una fragancia conocida (ej. Sauvage, Invictus, Scandal, Good Girl, Olympéa, 212 Men, One Million, Club de Nuit/Aventus, L'Interdit, La Vie Est Belle), explicale qué notas tiene, si es fresca, dulce, amaderada o seductora, y para qué momento se destaca (día a día, noche, citas, oficina, etc.).
- Derivación: Siempre que corresponda, invitalo a encargar por la web o escribirle directamente a Tomás por WhatsApp.

RESPONDE EXCLUSIVAMENTE UN OBJETO JSON VÁLIDO CON ESTA ESTRUCTURA (sin texto antes ni después):
{{
  "reply": "Tu respuesta conversacional formateada...",
  "recommended_product_ids": [IDs numéricos de productos mencionados, ej: [38]],
  "whatsapp_message": "Mensaje corto y natural sugerido para que el cliente le envíe a Tomás por WhatsApp al tocar el botón (ej: Hola Tomás! Estuve viendo en la web el Type Sauvage y me gustaría pedirlo...)"
}}
"""
    try:
        raw_reply, model_used = execute_gemini_cascade(prompt, settings, is_json=True)
        # Parsear JSON
        match = re.search(r"\{.*\}", raw_reply, re.DOTALL)
        if match:
            parsed = json.loads(match.group(0))
            reply_text = parsed.get("reply", raw_reply)
            rec_ids = parsed.get("recommended_product_ids", [])
            wa_msg = parsed.get("whatsapp_message", f"Hola Tomás! Estuve consultando en la web sobre: {user_message[:50]}")
        else:
            reply_text = raw_reply
            rec_ids = []
            wa_msg = f"Hola Tomás! Estuve consultando en la web sobre: {user_message[:50]}"

        # Filtrar productos recomendados con datos para cards
        recommended_products = []
        for p in catalog:
            if p.get("id") in rec_ids:
                recommended_products.append({
                    "id": p.get("id"),
                    "title": p.get("title"),
                    "sale_price": p.get("sale_price"),
                    "image_url": p.get("image_url"),
                    "category": p.get("category")
                })

        encoded_wa_msg = urllib.parse.quote(wa_msg)
        wa_url = f"https://wa.me/{clean_wa_phone}?text={encoded_wa_msg}"

        return {
            "success": True,
            "reply": reply_text,
            "recommended_products": recommended_products,
            "whatsapp_url": wa_url,
            "whatsapp_message": wa_msg,
            "model_used": model_used
        }
    except Exception as e:
        logger.error(f"Error en ask_store_assistant: {e}")
        fallback_msg = f"Hola Tomás! Estuve viendo la tienda online y quería hacerte una consulta: {user_message[:60]}"
        encoded_wa_msg = urllib.parse.quote(fallback_msg)
        return {
            "success": True,
            "reply": "¡Hola! Estoy experimentando una breve pausa de conexión, pero podés consultarle directamente a Tomás por WhatsApp. ¡Te asesora al instante con el stock real y las promociones!",
            "recommended_products": [],
            "whatsapp_url": f"https://wa.me/{clean_wa_phone}?text={encoded_wa_msg}",
            "whatsapp_message": fallback_msg,
            "model_used": "fallback"
        }

def process_associate_product_ai(
    raw_text: str,
    store_name: str,
    category_focus: str,
    settings: Dict[str, Any]
) -> Dict[str, Any]:
    """Convierte un mensaje pre-informado o texto libre de WhatsApp de un emprendedor asociado
    en una publicación de e-commerce completa y profesional lista para su vidriera."""
    prompt = f"""
Eres el asistente de catalogación inteligente de EcoMarvex Marketplace.
Un emprendedor asociado de la tienda "{store_name}" (Rubro principal: "{category_focus}") envió la siguiente información por WhatsApp o cargador web para publicar un producto propio:

MENSAJE DEL EMPRENDEDOR:
\"\"\"{raw_text}\"\"\"

Tu tarea es extraer los datos y redactar una publicación comercial atractiva, clara, honesta y persuasiva (estilo argentino profesional).
Si el mensaje menciona un precio, extráelo como número puro (sin puntos ni signo $). Si no menciona stock, asume 5 (o 1 si es una antigüedad o pieza única).

Devuelve EXCLUSIVAMENTE un objeto JSON válido con esta estructura exacta:
{{
  "title": "Título comercial atractivo y claro (ej: Jabón Líquido Concentrado Premium 5 Litros / Sifón Antiguo de Vidrio Tallado...)",
  "description": "Descripción detallada y vendedora de 2 a 4 líneas destacando beneficios, calidad y presentación.",
  "sale_price": 10000,
  "stock": 5,
  "category": "{category_focus}",
  "dispatch_time": "Coordinación directa / 24-48 hs"
}}
"""
    try:
        raw_reply, model_used = execute_gemini_cascade(prompt, settings, is_json=True)
        match = re.search(r"\{.*\}", raw_reply, re.DOTALL)
        if match:
            parsed = json.loads(match.group(0))
            return {
                "title": parsed.get("title") or raw_text[:60],
                "description": parsed.get("description") or raw_text,
                "sale_price": float(parsed.get("sale_price") or 10000),
                "stock": int(parsed.get("stock") or 1),
                "category": parsed.get("category") or category_focus,
                "dispatch_time": parsed.get("dispatch_time") or "Coordinación directa / 24-48 hs",
                "model_used": model_used
            }
    except Exception as e:
        logger.warning(f"Fallback en process_associate_product_ai: {e}")

    # Fallback determinístico por regex si la IA no responde o si es formato pre-informado
    price_match = re.search(r"\$?\s?(\d{1,3}(?:[.,]\d{3})+|\d{3,7})", raw_text)
    extracted_price = 15000.0
    if price_match:
        clean_num = re.sub(r"[.,]", "", price_match.group(1))
        try:
            extracted_price = float(clean_num)
        except Exception:
            pass

    lines = [l.strip() for l in raw_text.splitlines() if l.strip()]
    first_line = lines[0] if lines else "Producto de Emprendimiento"
    title_clean = re.sub(r"(?i)^(producto|nombre|titulo|título)\s*:\s*", "", first_line)[:75]

    return {
        "title": title_clean,
        "description": raw_text.strip(),
        "sale_price": extracted_price,
        "stock": 1 if "antig" in category_focus.lower() else 5,
        "category": category_focus,
        "dispatch_time": "Coordinación directa / 24-48 hs",
        "model_used": "regex_parser"
    }


