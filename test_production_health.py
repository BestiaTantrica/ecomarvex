#!/usr/bin/env python3
"""
🧪 SUITE DE PRUEBAS DE SALUD EN PRODUCCIÓN (HEALTH CHECK)
EcoMarvex & Portal Tarot Místico
---------------------------------------------------------
Verifica que las webs públicas, APIs críticas, webhooks
y conexiones del bot de WhatsApp respondan correctamente (HTTP 200).
"""

import os
import sys
import time
import json
import urllib.request
import urllib.error
import subprocess

GREEN = "\033[92m"
RED = "\033[91m"
YELLOW = "\033[93m"
CYAN = "\033[96m"
BOLD = "\033[1m"
RESET = "\033[0m"

def print_header(title):
    print(f"\n{BOLD}{CYAN}{'='*65}{RESET}")
    print(f"{BOLD}{CYAN}🔍 {title}{RESET}")
    print(f"{BOLD}{CYAN}{'='*65}{RESET}")

def test_url(name, url, method="GET", expected_code=200, must_contain=None, timeout=10):
    start = time.time()
    try:
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "EcoMarvex-HealthCheck/1.0"},
            method=method
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            elapsed = (time.time() - start) * 1000
            code = resp.getcode()
            body = resp.read().decode("utf-8", errors="ignore")
            
            if code != expected_code:
                print(f" {RED}❌ FAIL{RESET} {name}: Esperado {expected_code}, recibido {code} ({elapsed:.0f}ms)")
                return False
                
            if must_contain and must_contain.lower() not in body.lower():
                print(f" {RED}❌ FAIL{RESET} {name}: No contiene '{must_contain}' ({elapsed:.0f}ms)")
                return False
                
            print(f" {GREEN}✅ PASS{RESET} {name} (HTTP {code} en {elapsed:.0f}ms)")
            return True
    except urllib.error.HTTPError as e:
        elapsed = (time.time() - start) * 1000
        if e.code == expected_code:
            print(f" {GREEN}✅ PASS{RESET} {name} (HTTP {e.code} esperado en {elapsed:.0f}ms)")
            return True
        print(f" {RED}❌ FAIL{RESET} {name}: HTTP {e.code} ({e.reason}) ({elapsed:.0f}ms)")
        return False
    except Exception as e:
        elapsed = (time.time() - start) * 1000
        print(f" {RED}❌ FAIL{RESET} {name}: Error de conexión: {e} ({elapsed:.0f}ms)")
        return False

def test_json_api(name, url, min_items=1):
    start = time.time()
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "EcoMarvex-HealthCheck/1.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            elapsed = (time.time() - start) * 1000
            data = json.loads(resp.read().decode("utf-8"))
            if isinstance(data, list) and len(data) >= min_items:
                print(f" {GREEN}✅ PASS{RESET} {name} ({len(data)} items devueltos en {elapsed:.0f}ms)")
                return True
            elif isinstance(data, dict):
                print(f" {GREEN}✅ PASS{RESET} {name} (JSON válido en {elapsed:.0f}ms)")
                return True
            else:
                print(f" {RED}❌ FAIL{RESET} {name}: Respuesta vacía o insuficiente")
                return False
    except Exception as e:
        print(f" {RED}❌ FAIL{RESET} {name}: Error JSON: {e}")
        return False

def test_whatsapp_bridge_remote():
    key_path = os.environ.get("OCI_KEY_PATH", "/home/tomas2/.ssh/llave_oci")
    cmd = [
        "ssh", "-i", key_path, "-o", "StrictHostKeyChecking=no",
        "ubuntu@129.80.73.248", "curl -s http://127.0.0.1:3001/status"
    ]
    try:
        res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=8)
        if res.returncode == 0 and res.stdout.strip():
            status = json.loads(res.stdout.strip())
            connected = status.get("connected", False)
            phone = status.get("phone", "N/A")
            if connected:
                print(f" {GREEN}✅ PASS{RESET} Bot WhatsApp 24/7 (Conectado como {phone})")
                return True
            else:
                print(f" {YELLOW}⚠️ WARN{RESET} Bot WhatsApp activo pero no conectado (QR pendiente)")
                return False
        else:
            print(f" {RED}❌ FAIL{RESET} No se pudo consultar el servicio WhatsApp en OCI-1")
            return False
    except Exception as e:
        print(f" {RED}❌ FAIL{RESET} Error consultando bot WhatsApp: {e}")
        return False

def main():
    print_header("AUDITORÍA DE SALUD Y SERVICIOS EN VIVO")
    
    results = []
    
    # 1. EcoMarvex Front & Catálogo
    results.append(test_url("EcoMarvex Tienda Principal", "https://ecomarvex.com", must_contain="EcoMarvex"))
    results.append(test_url("EcoMarvex Sponsor Portal Tarot", "https://ecomarvex.com", must_contain="Portal Tarot Místico"))
    results.append(test_json_api("EcoMarvex API /api/products", "https://ecomarvex.com/api/products", min_items=5))
    results.append(test_url("EcoMarvex Panel Admin", "https://ecomarvex.com/admin", must_contain="Administración"))
    
    # 2. Webhook Mercado Pago
    results.append(test_url("Mercado Pago Webhook Endpoint", "https://ecomarvex.com/api/webhooks/mercadopago", expected_code=200, must_contain="ok"))
    
    # 3. Portal Tarot Místico
    results.append(test_url("Portal Tarot Místico Web", "https://portaltarotmistico.com", must_contain="Portal Tarot"))
    results.append(test_url("Portal Tarot Sponsor EcoMarvex", "https://portaltarotmistico.com", must_contain="EcoMarvex"))
    
    # 4. WhatsApp Bot Bridge en OCI-1
    results.append(test_whatsapp_bridge_remote())
    
    print("\n" + "="*65)
    passed = sum(1 for r in results if r)
    total = len(results)
    
    if passed == total:
        print(f"{BOLD}{GREEN}🎉 TODOS LOS SERVICIOS OPERATIVOS AL 100% ({passed}/{total} tests aprobados){RESET}\n")
        return 0
    else:
        print(f"{BOLD}{RED}⚠️ ALERTA: Hubo {total - passed} fallas en los servicios ({passed}/{total} aprobados){RESET}\n")
        return 1

if __name__ == "__main__":
    sys.exit(main())
