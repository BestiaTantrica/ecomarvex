#!/bin/bash
set -euo pipefail

# ==============================================================================
# 🚀 DEPLOY SEGURO DE TIENDA ECOMARVEX A OCI-1 (129.80.73.248)
# ==============================================================================
# IMPORTANTE: OCI-1 comparte su Nginx con otros servicios productivos críticos:
#   - tienda.service         (/                  -> 127.0.0.1:8000)
#   - pulse-analytics        (/pulse/            -> 127.0.0.1:8090)
#   - sellador-apa           (/sellador/         -> 127.0.0.1:8765)
#   - apa-checkout           (/edicion-digital/  -> 127.0.0.1:8766)
# Por seguridad, este script NO modifica /etc/nginx/sites-available/tienda ni
# resetea el stock en vivo salvo que se pase explícitamente --seed-stock.
# ==============================================================================

OCI1_IP="129.80.73.248"
OCI1_USER="ubuntu"
LLAVE="${OCI_KEY_PATH:-/home/tomas2/.ssh/llave_oci}"
LOCAL_DIR="/home/ecomarvex"
REMOTE_DIR="/home/ubuntu/tienda_online"
SEED_STOCK="${1:-}"

if [ ! -f "$LLAVE" ]; then
    echo "❌ ERROR: No se encontró la llave SSH en $LLAVE"
    exit 1
fi

chmod 600 "$LLAVE"

echo "============================================================"
echo "🚀 1. Sincronizando código de EcoMarvex hacia OCI-1 ($OCI1_IP)..."
echo "============================================================"

rsync -avz \
  --exclude 'venv' \
  --exclude '.venv' \
  --exclude '__pycache__' \
  --exclude '*.pyc' \
  --exclude 'data/*.db' \
  --exclude '*.db' \
  --exclude '*.sqlite' \
  --exclude '.env' \
  --exclude '.git' \
  --exclude 'llave_oci' \
  --exclude '*.pem' \
  --exclude '*.key' \
  --exclude 'dropsheable*' \
  --exclude 'proveedores' \
  --exclude 'stock real' \
  --exclude 'scratch' \
  --exclude 'whatsapp_bridge/node_modules' \
  --exclude 'whatsapp_bridge/auth_info' \
  --exclude 'content_factory/output' \
  --exclude 'content_factory/credentials' \
  --exclude 'AGENTS.md' \
  --exclude 'MENSAJE_WHATSAPP_COMPRADORES.txt' \
  --exclude 'OPCIONES_COMPRADORES.md' \
  --exclude 'STOCK_Y_PEDIDOS.md' \
  -e "ssh -i $LLAVE -o StrictHostKeyChecking=no" \
  "$LOCAL_DIR/" "${OCI1_USER}@${OCI1_IP}:${REMOTE_DIR}/"

echo "============================================================"
echo "⚙️ 2. Actualizando entorno y reiniciando tienda.service en OCI-1..."
echo "============================================================"

ssh -i "$LLAVE" -o StrictHostKeyChecking=no "${OCI1_USER}@${OCI1_IP}" "SEED_STOCK='$SEED_STOCK' bash -s" << 'EOF'
set -euo pipefail

cd /home/ubuntu/tienda_online

if [ ! -d "venv" ]; then
    echo "Creando entorno virtual Python..."
    python3 -m venv venv
fi

./venv/bin/pip install -q --upgrade pip
./venv/bin/pip install -q -r requirements.txt

# Migraciones seguras de esquema SQLite (no borra datos existentes)
./venv/bin/python database.py

if [ "${SEED_STOCK:-}" = "--seed-stock" ]; then
    echo "📦 Ejecutando carga/actualización explícita de catálogo (--seed-stock)..."
    ./venv/bin/python populate_real_stock.py
fi

# Mantener WhatsApp Bridge desactivado para no responder contactos personales
sudo systemctl stop whatsapp-bot 2>/dev/null || true
sudo systemctl disable whatsapp-bot 2>/dev/null || true

# Reiniciar únicamente tienda.service (sin tocar Nginx ni otros servicios)
sudo systemctl restart tienda

# Validación de sintaxis Nginx (solo lectura) y estado de todos los servicios
sudo nginx -t
echo "✅ Estado de servicios en OCI-1:"
for svc in tienda pulse-analytics sellador-apa apa-checkout nginx; do
    printf "  - %-18s %s\n" "$svc:" "$(sudo systemctl is-active "$svc")"
done
EOF
