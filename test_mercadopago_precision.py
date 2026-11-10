#!/usr/bin/env python3
"""
🧪 BATERÍA DE PRUEBAS DE PRECISIÓN MILITAR (CERO ERROR)
Mercado Pago Webhook, HMAC-SHA256, Idempotencia y Stock Atómico
EcoMarvex E-Commerce
"""

import os
import sys
import time
import json
import sqlite3
import tempfile
import hmac
import hashlib

# Cargar módulo de precisión
sys.path.insert(0, "/home/ecomarvex")
import mercadopago_precision

GREEN = "\033[92m"
RED = "\033[91m"
CYAN = "\033[96m"
BOLD = "\033[1m"
RESET = "\033[0m"

def log_test(name, passed, detail=""):
    if passed:
        print(f" {GREEN}✅ PASS{RESET} {name} {f'({detail})' if detail else ''}")
    else:
        print(f" {RED}❌ FAIL{RESET} {name} - {detail}")
    return passed

def run_tests():
    print(f"\n{BOLD}{CYAN}{'='*65}{RESET}")
    print(f"{BOLD}{CYAN}🛡️ AUDITORÍA DE PRECISIÓN: MERCADO PAGO, HMAC & STOCK ATÓMICO{RESET}")
    print(f"{BOLD}{CYAN}{'='*65}{RESET}\n")

    results = []

    # ----------------------------------------------------------------------
    # TEST 1: Criptografía HMAC-SHA256 (Autenticidad & Anti-Spoofing)
    # ----------------------------------------------------------------------
    secret = "test_webhook_secret_998877665544332211"
    data_id = "9876543210"
    req_id = "req_uuid_abc_123"
    ts = str(int(time.time()))

    # Firma legítima calculada según la norma canónica
    manifest = f"id:{data_id};request-id:{req_id};ts:{ts};"
    valid_hash = hmac.new(secret.encode("utf-8"), manifest.encode("utf-8"), hashlib.sha256).hexdigest()
    valid_sig_header = f"ts={ts},v1={valid_hash}"

    # 1.1 Firma válida
    v1_ok = mercadopago_precision.verify_signature(
        x_signature=valid_sig_header,
        x_request_id=req_id,
        data_id=data_id,
        secret=secret
    )
    results.append(log_test("HMAC-SHA256: Firma canónica legítima aceptada", v1_ok))

    # 1.2 Firma manipulada (1 carácter cambiado)
    tampered_hash = valid_hash[:-1] + ("0" if valid_hash[-1] != "0" else "1")
    tampered_header = f"ts={ts},v1={tampered_hash}"
    v1_bad = mercadopago_precision.verify_signature(
        x_signature=tampered_header,
        x_request_id=req_id,
        data_id=data_id,
        secret=secret
    )
    results.append(log_test("HMAC-SHA256: Firma adulterada rechazada en tiempo constante", not v1_bad))

    # 1.3 Ataque de suplantación de ID (mismo hash, distinto ID de pago)
    v1_spoofed = mercadopago_precision.verify_signature(
        x_signature=valid_sig_header,
        x_request_id=req_id,
        data_id="1112223334",  # ID falso
        secret=secret
    )
    results.append(log_test("HMAC-SHA256: Suplantación de payment_id rechazada", not v1_spoofed))

    # 1.4 Ataque de replay con timestamp vencido
    old_ts = str(int(time.time()) - 1000)
    old_manifest = f"id:{data_id};request-id:{req_id};ts:{old_ts};"
    old_hash = hmac.new(secret.encode("utf-8"), old_manifest.encode("utf-8"), hashlib.sha256).hexdigest()
    old_sig = f"ts={old_ts},v1={old_hash}"
    v1_expired = mercadopago_precision.verify_signature(
        x_signature=old_sig,
        x_request_id=req_id,
        data_id=data_id,
        secret=secret,
        tolerance_sec=300  # máx 5 min
    )
    results.append(log_test("HMAC-SHA256: Replay attack con timestamp antiguo bloqueado", not v1_expired))

    # ----------------------------------------------------------------------
    # TEST 2 & 3: Idempotencia Transaccional & Descuento Atómico de Stock
    # ----------------------------------------------------------------------
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tmp_db:
        test_db_path = tmp_db.name

    try:
        # Inicializar esquema en base temporal
        conn = sqlite3.connect(test_db_path)
        c = conn.cursor()
        c.execute("""
        CREATE TABLE products (
            id INTEGER PRIMARY KEY,
            title TEXT,
            sale_price REAL,
            cost_price REAL,
            stock INTEGER,
            active INTEGER DEFAULT 1
        )
        """)
        c.execute("""
        CREATE TABLE orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_code TEXT UNIQUE,
            customer_name TEXT,
            items_json TEXT,
            total REAL,
            payment_status TEXT DEFAULT 'pending',
            order_status TEXT DEFAULT 'nuevo'
        )
        """)
        conn.commit()
        conn.close()

        mercadopago_precision.init_precision_tables(test_db_path)

        # Cargar producto con 5 unidades de stock
        conn = sqlite3.connect(test_db_path)
        c = conn.cursor()
        c.execute("INSERT INTO products (id, title, sale_price, cost_price, stock) VALUES (1, 'Perfume Árabe Test', 100000, 60000, 5)")
        
        # Cargar orden por 2 unidades de ese producto
        order_code = "PED-PRECISION-001"
        items = [{"product_id": 1, "title": "Perfume Árabe Test", "quantity": 2, "unit_price": 100000}]
        c.execute("INSERT INTO orders (order_code, customer_name, items_json, total) VALUES (?, ?, ?, ?)",
                  (order_code, "Comprador Precision", json.dumps(items), 200000))
        conn.commit()
        conn.close()

        # Simular payload de pago aprobado de Mercado Pago
        mock_payment = {
            "id": 888123456,
            "status": "approved",
            "external_reference": order_code,
            "transaction_amount": 200000.0,
            "currency_id": "ARS",
            "payment_method_id": "visa",
            "payer": {"email": "cliente@test.com"}
        }

        # Evento 1: Procesamiento inicial
        res1 = mercadopago_precision.process_verified_payment(mock_payment, test_db_path)
        results.append(log_test("Webhook: Primer evento 'approved' procesado", res1.get("action") == "processed"))

        # Verificar que el stock se descontó de 5 a 3
        conn = sqlite3.connect(test_db_path)
        c = conn.cursor()
        c.execute("SELECT stock FROM products WHERE id = 1")
        stock_after_1 = c.fetchone()[0]
        c.execute("SELECT payment_status, order_status FROM orders WHERE order_code = ?", (order_code,))
        ord_status = c.fetchone()
        conn.close()

        results.append(log_test("Stock Atómico: Descuento exacto de 5 -> 3 unidades", stock_after_1 == 3, f"Stock actual: {stock_after_1}"))
        results.append(log_test("Transición de Orden: payment_status='approved', order_status='pagado'",
                                ord_status[0] == "approved" and ord_status[1] == "pagado"))

        # Evento 2 (Reintento de Mercado Pago #1)
        res2 = mercadopago_precision.process_verified_payment(mock_payment, test_db_path)
        results.append(log_test("Idempotencia: Reintento #1 responde 'already_approved'", res2.get("action") == "already_approved"))

        # Evento 3 (Reintento de Mercado Pago #2)
        res3 = mercadopago_precision.process_verified_payment(mock_payment, test_db_path)
        results.append(log_test("Idempotencia: Reintento #2 responde 'already_approved'", res3.get("action") == "already_approved"))

        # Verificar que tras los reintentos el stock SIGUE siendo 3 (NO se volvió a descontar)
        conn = sqlite3.connect(test_db_path)
        c = conn.cursor()
        c.execute("SELECT stock FROM products WHERE id = 1")
        stock_after_retries = c.fetchone()[0]
        conn.close()

        results.append(log_test("Cero Doble Descuento: Stock blindado inalterable en 3 tras reintentos", stock_after_retries == 3))

    finally:
        if os.path.exists(test_db_path):
            os.remove(test_db_path)

    # ----------------------------------------------------------------------
    # Resumen Final
    # ----------------------------------------------------------------------
    print(f"\n{BOLD}{CYAN}{'='*65}{RESET}")
    passed = sum(1 for r in results if r)
    total = len(results)
    if passed == total:
        print(f"{BOLD}{GREEN}🎉 TODAS LAS PRUEBAS DE PRECISIÓN MILITAR APROBADAS ({passed}/{total}){RESET}\n")
        return 0
    else:
        print(f"{BOLD}{RED}⚠️ FALLARON {total - passed} PRUEBAS ({passed}/{total}){RESET}\n")
        return 1

if __name__ == "__main__":
    sys.exit(run_tests())
