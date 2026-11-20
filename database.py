import sqlite3
import json
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(__file__), "data", "tienda.db")

def get_connection():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_connection()
    c = conn.cursor()
    
    # Tabla de Productos
    c.execute("""
    CREATE TABLE IF NOT EXISTS products (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        description TEXT,
        category TEXT DEFAULT 'General',
        image_url TEXT,
        cost_price REAL DEFAULT 0.0,
        sale_price REAL NOT NULL,
        discount_price REAL DEFAULT 0.0,
        stock INTEGER DEFAULT 10,
        supplier_sku TEXT,
        supplier_url TEXT,
        supplier_name TEXT DEFAULT 'Dropsheable Mayorista',
        shipping_origin TEXT DEFAULT 'CABA / GBA',
        dispatch_time TEXT DEFAULT '24-48 hs hábiles',
        featured INTEGER DEFAULT 0,
        active INTEGER DEFAULT 1,
        created_at TEXT
    )
    """)
    
    # Migraciones seguras para productos
    for col, col_def in [
        ("supplier_name", "TEXT DEFAULT 'EcoMarvex'"),
        ("shipping_origin", "TEXT DEFAULT 'CABA / GBA'"),
        ("dispatch_time", "TEXT DEFAULT '24-48 hs hábiles'"),
        ("images_json", "TEXT DEFAULT '[]'"),
        ("store_slug", "TEXT DEFAULT 'ecomarvex'"),
        ("store_name", "TEXT DEFAULT 'EcoMarvex Perfumería'"),
        ("seller_whatsapp", "TEXT DEFAULT ''")
    ]:
        try:
            c.execute(f"ALTER TABLE products ADD COLUMN {col} {col_def}")
        except Exception:
            pass
    
    # Tabla de Pedidos
    c.execute("""
    CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_code TEXT UNIQUE NOT NULL,
        customer_name TEXT NOT NULL,
        customer_email TEXT,
        customer_phone TEXT NOT NULL,
        shipping_address TEXT,
        shipping_city TEXT,
        shipping_province TEXT,
        shipping_postal_code TEXT,
        payment_method TEXT DEFAULT 'mercadopago',
        payment_status TEXT DEFAULT 'pending',
        order_status TEXT DEFAULT 'nuevo',
        tracking_code TEXT,
        items_json TEXT NOT NULL,
        subtotal REAL NOT NULL,
        shipping_cost REAL DEFAULT 0.0,
        total REAL NOT NULL,
        estimated_profit REAL DEFAULT 0.0,
        notes TEXT,
        created_at TEXT,
        referral_code TEXT DEFAULT ''
    )
    """)
    
    # Migraciones seguras para orders
    for col, col_def in [
        ("referral_code", "TEXT DEFAULT ''")
    ]:
        try:
            c.execute(f"ALTER TABLE orders ADD COLUMN {col} {col_def}")
        except Exception:
            pass

    # Tabla de Emprendimientos / Tiendas Asociadas (Marketplace EcoMarvex)
    c.execute("""
    CREATE TABLE IF NOT EXISTS associates (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        owner_name TEXT DEFAULT '',
        phone TEXT NOT NULL,
        code TEXT UNIQUE NOT NULL,
        category_focus TEXT DEFAULT 'General',
        description TEXT DEFAULT '',
        commission_type TEXT DEFAULT 'percentage',
        commission_rate REAL DEFAULT 7.0,
        fixed_amount REAL DEFAULT 1500.0,
        payment_info TEXT DEFAULT '',
        pin_code TEXT DEFAULT '1234',
        notes TEXT DEFAULT '',
        status TEXT DEFAULT 'activo',
        created_at TEXT NOT NULL
    )
    """)
    c.execute("CREATE INDEX IF NOT EXISTS idx_associates_code ON associates(code)")

    # Migraciones seguras para associates
    for col, col_def in [
        ("owner_name", "TEXT DEFAULT ''"),
        ("category_focus", "TEXT DEFAULT 'General'"),
        ("description", "TEXT DEFAULT ''"),
        ("pin_code", "TEXT DEFAULT '1234'")
    ]:
        try:
            c.execute(f"ALTER TABLE associates ADD COLUMN {col} {col_def}")
        except Exception:
            pass

    # Semilla inicial de Emprendimientos Familiares Asociados si no existen
    now_seed = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    initial_stores = [
        (
            "Campo: Semillas & Huerta",
            "Tomás (Propio)",
            "5492323331513",
            "campo",
            "🌱 Campo: Semillas & Huerta",
            "Semillas seleccionadas, huerta agroecológica y verduras frescas directo del campo a tu casa.",
            "percentage",
            0.0,
            0.0,
            "vida.rucula",
            "2011",
            "Emprendimiento propio de semillas y campo"
        ),
        (
            "Antigüedades & Colección",
            "Mis Viejos",
            "5492323331513",
            "antiguedades",
            "🏛️ Antigüedades & Colección",
            "Piezas únicas con historia, antigüedades auténticas, sifones antiguos, vajilla y objetos de colección.",
            "percentage",
            5.0,
            1500.0,
            "A definir",
            "1234",
            "Emprendimiento familiar de antigüedades"
        ),
        (
            "Química & Limpieza",
            "Cuñada",
            "5492323331513",
            "quimica",
            "🧪 Química & Limpieza",
            "Productos químicos de limpieza concentrados, jabones líquidos, suavizantes y desinfectantes para el hogar.",
            "percentage",
            7.0,
            1000.0,
            "A definir",
            "1234",
            "Emprendimiento familiar de productos químicos y limpieza"
        )
    ]
    for st in initial_stores:
        c.execute("""
            INSERT OR IGNORE INTO associates (
                name, owner_name, phone, code, category_focus, description,
                commission_type, commission_rate, fixed_amount, payment_info, pin_code, notes, status, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'activo', ?)
        """, (*st, now_seed))

    # Tabla de Liquidaciones / Pagos de Comisiones a Asociados
    c.execute("""
    CREATE TABLE IF NOT EXISTS associate_payouts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        associate_id INTEGER NOT NULL,
        amount REAL NOT NULL,
        notes TEXT DEFAULT '',
        paid_at TEXT NOT NULL,
        created_at TEXT NOT NULL,
        FOREIGN KEY(associate_id) REFERENCES associates(id)
    )
    """)
    
    # Tabla de Configuraciones del Comercio
    c.execute("""
    CREATE TABLE IF NOT EXISTS settings (
        key TEXT PRIMARY KEY,
        value TEXT
    )
    """)
    
    # Valores por defecto de configuración si no existen
    defaults = {
        "store_name": "EcoMarvex",
        "store_description": "Tu tienda online de confianza. Envíos directos a todo el país.",
        "admin_pin": "2011",
        "whatsapp_phone": "5491100000000",
        "mp_public_key": "",
        "mp_access_token": "",
        "mp_webhook_secret": "",
        "bank_cbu": "",
        "bank_alias": "",
        "bank_holder": "",
        "bank_name": "Mercado Pago / Banco",
        "shipping_flat_rate": "0",
        "free_shipping_min": "80000",
        "bank_transfer_discount_pct": "10",
        "shipping_policy_text": "Envío a convenir / a cargo del comprador (Andreani o Correo Argentino a domicilio o sucursal)",
        "currency_symbol": "$",
        "associate_default_commission_pct": "15",
        "associate_default_fixed_commission": "4000",
        "gemini_api_key": os.getenv("GEMINI_API_KEY", ""),
        "gemini_api_key_backup": "",
        "dropsheable_api_token": "",
        "dropsheable_api_key": "",
        "dropsheable_api_secret": "",
        "whatsapp_auto_reply": "1",
        "whatsapp_ignored_numbers": ""
    }
    
    for k, v in defaults.items():
        c.execute("INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)", (k, v))
        
    # Tabla de Historial de WhatsApp (Memoria conversacional y trazabilidad)
    c.execute("""
    CREATE TABLE IF NOT EXISTS whatsapp_messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        sender_jid TEXT NOT NULL,
        role TEXT NOT NULL,
        message TEXT NOT NULL,
        created_at TEXT NOT NULL
    )
    """)
    c.execute("CREATE INDEX IF NOT EXISTS idx_whatsapp_jid ON whatsapp_messages(sender_jid)")
    
    # Tabla de Pausas por Intervención Humana (Tomás toma el control manual)
    c.execute("""
    CREATE TABLE IF NOT EXISTS whatsapp_human_pauses (
        sender_jid TEXT PRIMARY KEY,
        paused_until TEXT NOT NULL,
        updated_at TEXT NOT NULL
    )
    """)
        
    conn.commit()
    conn.close()
    
    try:
        from mercadopago_precision import init_precision_tables
        init_precision_tables(DB_PATH)
    except Exception as e:
        print(f"Aviso al inicializar tablas de precisión: {e}")

def get_settings():
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT key, value FROM settings")
    rows = c.fetchall()
    conn.close()
    return {r["key"]: r["value"] for r in rows}

def update_setting(key, value):
    conn = get_connection()
    c = conn.cursor()
    c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (key, value))
    conn.commit()
    conn.close()

def save_whatsapp_message(sender_jid: str, role: str, message: str):
    """Guarda un mensaje del cliente o del asistente para dar memoria conversacional."""
    try:
        conn = get_connection()
        c = conn.cursor()
        c.execute(
            "INSERT INTO whatsapp_messages (sender_jid, role, message, created_at) VALUES (?, ?, ?, ?)",
            (sender_jid, role, message, datetime.now().isoformat())
        )
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"Error guardando mensaje en whatsapp_messages: {e}")

def get_whatsapp_history(sender_jid: str, limit: int = 8):
    """Recupera los últimos mensajes de un contacto en orden cronológico."""
    try:
        conn = get_connection()
        c = conn.cursor()
        c.execute(
            "SELECT role, message, created_at FROM whatsapp_messages WHERE sender_jid = ? ORDER BY id DESC LIMIT ?",
            (sender_jid, limit)
        )
        rows = c.fetchall()
        conn.close()
        return [dict(r) for r in reversed(rows)]
    except Exception as e:
        print(f"Error recuperando historial de WhatsApp: {e}")
        return []

def set_whatsapp_human_pause(sender_jid: str, hours: int = 12):
    """Pausa la auto-respuesta cuando Tomás responde manualmente a un cliente."""
    try:
        from datetime import timedelta
        until = (datetime.now() + timedelta(hours=hours)).isoformat()
        conn = get_connection()
        c = conn.cursor()
        c.execute(
            "INSERT OR REPLACE INTO whatsapp_human_pauses (sender_jid, paused_until, updated_at) VALUES (?, ?, ?)",
            (sender_jid, until, datetime.now().isoformat())
        )
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"Error seteando pausa humana de WhatsApp: {e}")

def is_whatsapp_human_paused(sender_jid: str) -> bool:
    """Verifica si la conversación está pausada por intervención de Tomás."""
    try:
        conn = get_connection()
        c = conn.cursor()
        c.execute("SELECT paused_until FROM whatsapp_human_pauses WHERE sender_jid = ?", (sender_jid,))
        row = c.fetchone()
        conn.close()
        if not row:
            return False
        until = datetime.fromisoformat(row["paused_until"])
        return datetime.now() < until
    except Exception as e:
        print(f"Error verificando pausa humana de WhatsApp: {e}")
        return False

if __name__ == "__main__":
    init_db()
    print("Base de datos inicializada correctamente.")

