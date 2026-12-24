# Guía de Trabajo Seguro en EcoMarvex (Luca + Tomás + Agentes IA)

Este repositorio contiene la tienda **EcoMarvex** (`ecomarvex.com`). Para que Luca pueda aprender, probar cambios en vivo y crear herramientas/campañas de marketing sin riesgo para producción, seguí estas reglas:

## 1. Cómo probar cambios en local (Preview seguro)
- Trabajá siempre en una **rama propia** (ej. `luca/marketing-ui`), **nunca** directo sobre `main`.
- Levantá un servidor local de prueba en un puerto separado (ej. `8001`):
  ```bash
  ./venv/bin/uvicorn main:app --host 127.0.0.1 --port 8001 --reload
  ```
- Abrí `http://127.0.0.1:8001` y `http://127.0.0.1:8001/admin` para ver cada cambio reflejado al instante antes de subir nada.

## 2. Qué áreas podés editar y experimentar libremente
- `templates/` y `static/` (diseño visual, banners, tarjetas, textos, panel).
- `content_factory/` (guiones, promos, imágenes/videos de campañas — **correr siempre en local**, nunca en el servidor OCI-1).
- Nuevas herramientas personales de IA o utilidades de stock/marketing probadas en local.

## 3. Zonas protegidas (NO tocar ni ejecutar sin autorización de Tomás)
- **NO ejecutar `deploy_to_oci1.sh`** ni conectarse a producción (`OCI-1` / `129.80.73.248`).
  - OCI-1 tiene **954 MiB de RAM** y comparte su Nginx con otros servicios productivos críticos (`/pulse/`, `/sellador/`, `/edicion-digital/`).
- **NO borrar ni modificar** `<script defer src="https://ecomarvex.com/pulse/tracker.js" data-site="ecomarvex"></script>` en `templates/index.html`.
- **NO modificar sin revisión previa:** `mercadopago_precision.py`, webhooks de pago en `main.py`, ni `data/tienda.db` de producción.
- **NO commitear nunca** archivos `.db`, `.env`, llaves SSH (`.pem`, `.key`, `llave_oci`) ni credenciales.

## 4. Cómo pasan los cambios a la web pública (`ecomarvex.com`)
1. Probás el cambio en local (`localhost:8001`) y corrés los tests (`./venv/bin/python test_mercadopago_precision.py`).
2. Hacés `git add` / `git commit` en tu rama y `git push` a GitHub.
3. Tomás revisa el diff (Pull Request), aprueba, hace merge a `main` y despliega a OCI-1.

## 5. Optimización de cuota en Antigravity Gratis (Gemini 4 Hydrogen)
- **Digerir ideas afuera:** usá Drive + NotebookLM / Gemini Web para definir el objetivo y los archivos antes de pedirle cambios al agente.
- **Prompts acotados:** nombrá los archivos exactos (`templates/index.html`, `static/css/style.css`) para que el agente no lea todo el repo en cada consulta.
- **Un chat por tarea:** abrí conversación nueva al cambiar de tema y usá `Tab` / edición inline para ajustes chicos.

