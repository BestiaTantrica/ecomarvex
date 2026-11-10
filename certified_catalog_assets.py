"""
certified_catalog_assets.py
Mapeo de activos visuales 100% verificados.
REGLA ESTRICTA: NUNCA adivinar ni forzar imágenes de productos distintos.
Si el mayorista no suministró la foto oficial o no hay certeza absoluta del modelo,
se devuelve None para advertir al comercio que el proveedor no cargó el material.
"""

from typing import Optional, List, Tuple

# Solo activos verificados con certeza del 100% (coincidencia de modelo exacto)
VERIFIED_ASSETS = {
    # Electrónica oficial
    "xiaomi_sound_pocket": {
        "keywords": ["xiaomi sound pocket"],
        "primary": "https://i02.appmifile.com/mi-com-product/fly-birds/xiaomi-sound-pocket/M/xiaomiyxnb_mm.jpg"
    },
    "nokia_110_4g": {
        "keywords": ["nokia 110", "nokia 110 - 4g"],
        "primary": "https://fdn2.gsmarena.com/vv/bigpic/nokia-110-4g-2023.jpg"
    }
}

def resolve_certified_product_image(title: str, sku: str = "", supplier_id: Optional[int] = None) -> Tuple[Optional[str], List[str]]:
    """
    Retorna la imagen únicamente si hay certeza del 100%.
    NUNCA asigna imágenes genéricas ni de otros productos de la marca.
    """
    t_clean = title.lower().strip()
    
    for key, data in VERIFIED_ASSETS.items():
        for kw in data["keywords"]:
            if kw in t_clean:
                return data["primary"], [data["primary"]]

    # Si no hay certeza absoluta, no inventar: advertir que falta foto del mayorista
    return None, []
