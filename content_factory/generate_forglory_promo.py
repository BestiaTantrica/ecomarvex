#!/usr/bin/env python3
"""
🎬 GENERADOR DE VIDEO VIRAL — LATTAFA BADE'E AL OUD FOR GLORY ($124.338)
Formato vertical 9:16 (1080x1920) optimizado para Shorts, TikTok y Reels.
"""

import os
import sys
import subprocess
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
ASSETS_DIR = BASE_DIR / "assets"
OUTPUT_DIR = BASE_DIR / "output"
FONTS_DIR = ASSETS_DIR / "fonts"

ASSETS_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

EDGE_TTS_BIN = "/home/LAB/astrology_factory/venv/bin/edge-tts"
VOICE = "es-AR-TomasNeural"
FONT_ANTON = str(FONTS_DIR / "Anton-Regular.ttf")
FONT_MONTSERRAT = str(FONTS_DIR / "Montserrat-Black.ttf")

def run_cmd(cmd, desc=""):
    print(f"🎬 {desc}...")
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if res.returncode != 0:
        print(f"❌ Error en {desc}:\n{res.stderr}")
        raise Exception(f"Comando falló: {desc}")
    return res.stdout

def get_audio_duration(audio_path):
    cmd = [
        "ffprobe", "-v", "quiet", "-show_entries", "format=duration",
        "-of", "csv=p=0", str(audio_path)
    ]
    out = run_cmd(cmd, f"Midiendo {Path(audio_path).name}").strip()
    return float(out)

def generate_tts(text, output_mp3, rate="+6%"):
    cmd = [
        EDGE_TTS_BIN,
        "--voice", VOICE,
        "--text", text,
        "--write-media", str(output_mp3),
        f"--rate={rate}"
    ]
    run_cmd(cmd, f"Generando voz: {Path(output_mp3).name}")
    return get_audio_duration(output_mp3)

def create_forglory_video():
    print("=" * 60)
    print("👑 ECO-MARVEX — Generando Video Promo Bade'e Al Oud For Glory")
    print("=" * 60)

    product_img = ASSETS_DIR / "product_forglory.jpg"
    if not product_img.exists():
        raise FileNotFoundError(f"Imagen no encontrada en {product_img}")

    # 1. Locución en 3 partes
    t1 = "Si buscás un perfume que transmita poder, misterio y elegancia pura, tenés que conocer For Glory de Lattafa."
    t2 = "Inspirado en Oud for Greatness, tiene notas de madera sagrada de oud, azafrán, nuez moscada y lavanda. Un aroma magnético que dura todo el día."
    t3 = "Compralo cien por ciento seguro en ecomarvex punto com con Mercado Pago o transferencia. Hacemos envíos rápidos a todo el país entrando al perfil."

    a1 = ASSETS_DIR / "forglory_part1.mp3"
    a2 = ASSETS_DIR / "forglory_part2.mp3"
    a3 = ASSETS_DIR / "forglory_part3.mp3"

    dur1 = generate_tts(t1, a1, rate="+6%")
    dur2 = generate_tts(t2, a2, rate="+6%")
    dur3 = generate_tts(t3, a3, rate="+6%")
    total_dur = dur1 + dur2 + dur3

    print(f"⏱️ Duraciones: Parte 1: {dur1:.2f}s | Parte 2: {dur2:.2f}s | Parte 3: {dur3:.2f}s | Total: {total_dur:.2f}s")

    # Unir audios
    concat_list = ASSETS_DIR / "forglory_audio_list.txt"
    with open(concat_list, "w") as f:
        f.write(f"file '{a1}'\n")
        f.write(f"file '{a2}'\n")
        f.write(f"file '{a3}'\n")

    master_audio = ASSETS_DIR / "forglory_master_audio.mp3"
    run_cmd([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0",
        "-i", str(concat_list), "-c", "copy", str(master_audio)
    ], "Uniendo audio master")

    # 2. Clip 1: Gancho Misterio y Lujo
    clip1 = ASSETS_DIR / "forglory_clip1.mp4"
    vf1 = (
        f"scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,"
        f"zoompan=z='min(zoom+0.0012,1.18)':d={int(dur1*30)}:s=1080x1920:fps=30,"
        f"drawbox=y=90:color=black@0.85:width=iw:height=240:t=fill,"
        f"drawtext=fontfile='{FONT_ANTON}':text='BADEE AL OUD FOR GLORY':fontcolor=#FDE047:fontsize=64:x=(w-text_w)/2:y=120,"
        f"drawtext=fontfile='{FONT_MONTSERRAT}':text='PODER, MISTERIO Y LUJO ORIENTAL':fontcolor=#38BDF8:fontsize=36:x=(w-text_w)/2:y=210,"
        f"drawbox=y=ih-340:color=black@0.85:width=iw:height=220:t=fill,"
        f"drawtext=fontfile='{FONT_ANTON}':text='LA JOYA NEGRA DE LATTAFA':fontcolor=white:fontsize=56:x=(w-text_w)/2:y=h-300,"
        f"drawtext=fontfile='{FONT_MONTSERRAT}':text='INSPIRACION OUD FOR GREATNESS':fontcolor=#4ADE80:fontsize=36:x=(w-text_w)/2:y=h-210"
    )
    run_cmd([
        "ffmpeg", "-y", "-loop", "1", "-i", str(product_img),
        "-vf", vf1, "-t", f"{dur1:.3f}",
        "-pix_fmt", "yuv420p", "-r", "30", "-c:v", "libx264", "-preset", "fast", str(clip1)
    ], "Renderizando Clip 1 (Gancho For Glory)")

    # 3. Clip 2: Notas Olfativas y Rendimiento
    clip2 = ASSETS_DIR / "forglory_clip2.mp4"
    vf2 = (
        f"scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,"
        f"zoompan=z='min(zoom+0.0010,1.15)':d={int(dur2*30)}:s=1080x1920:fps=30,"
        f"drawbox=y=110:color=black@0.85:width=iw:height=240:t=fill,"
        f"drawtext=fontfile='{FONT_ANTON}':text='NOTAS SAGRADAS DE OUD':fontcolor=white:fontsize=60:x=(w-text_w)/2:y=140,"
        f"drawtext=fontfile='{FONT_MONTSERRAT}':text='MADERA DE OUD • AZAFRAN • NUEZ MOSCADA • LAVANDA':fontcolor=#FDE047:fontsize=28:x=(w-text_w)/2:y=230,"
        f"drawbox=y=ih-360:color=black@0.88:width=iw:height=240:t=fill,"
        f"drawtext=fontfile='{FONT_ANTON}':text='+12 HORAS EN PIEL':fontcolor=#4ADE80:fontsize=58:x=(w-text_w)/2:y=h-320,"
        f"drawtext=fontfile='{FONT_MONTSERRAT}':text='ESTELA PESADA, ELEGANTE Y MAGNETICA':fontcolor=white:fontsize=32:x=(w-text_w)/2:y=h-230"
    )
    run_cmd([
        "ffmpeg", "-y", "-loop", "1", "-i", str(product_img),
        "-vf", vf2, "-t", f"{dur2:.3f}",
        "-pix_fmt", "yuv420p", "-r", "30", "-c:v", "libx264", "-preset", "fast", str(clip2)
    ], "Renderizando Clip 2 (Notas For Glory)")

    # 4. Clip 3: Confianza y CTA
    clip3 = ASSETS_DIR / "forglory_clip3.mp4"
    vf3 = (
        f"scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,"
        f"zoompan=z='min(zoom+0.0008,1.10)':d={int(dur3*30)}:s=1080x1920:fps=30,"
        f"drawbox=y=100:color=black@0.88:width=iw:height=260:t=fill,"
        f"drawtext=fontfile='{FONT_ANTON}':text='STOCK REAL EN ARGENTINA':fontcolor=white:fontsize=60:x=(w-text_w)/2:y=135,"
        f"drawtext=fontfile='{FONT_MONTSERRAT}':text='PAGA CON MERCADO PAGO O TRANSFERENCIA':fontcolor=#38BDF8:fontsize=34:x=(w-text_w)/2:y=220,"
        f"drawbox=y=ih-520:color=#111827@0.95:width=iw:height=380:t=fill,"
        f"drawtext=fontfile='{FONT_MONTSERRAT}':text='COMPRA DIRECTO EN NUESTRA WEB':fontcolor=#94A3B8:fontsize=32:x=(w-text_w)/2:y=h-470,"
        f"drawtext=fontfile='{FONT_ANTON}':text='ecomarvex.com':fontcolor=#FDE047:fontsize=84:x=(w-text_w)/2:y=h-390,"
        f"drawtext=fontfile='{FONT_MONTSERRAT}':text='ENVIOS A TODO EL PAIS':fontcolor=#4ADE80:fontsize=36:x=(w-text_w)/2:y=h-270,"
        f"drawtext=fontfile='{FONT_MONTSERRAT}':text='TOCA EL ENLACE DEL PERFIL':fontcolor=white:fontsize=30:x=(w-text_w)/2:y=h-200"
    )
    run_cmd([
        "ffmpeg", "-y", "-loop", "1", "-i", str(product_img),
        "-vf", vf3, "-t", f"{dur3:.3f}",
        "-pix_fmt", "yuv420p", "-r", "30", "-c:v", "libx264", "-preset", "fast", str(clip3)
    ], "Renderizando Clip 3 (CTA For Glory)")

    # 5. Unir clips
    video_list = ASSETS_DIR / "forglory_video_list.txt"
    with open(video_list, "w") as f:
        f.write(f"file '{clip1}'\n")
        f.write(f"file '{clip2}'\n")
        f.write(f"file '{clip3}'\n")

    video_concat = ASSETS_DIR / "forglory_video_concat.mp4"
    run_cmd([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0",
        "-i", str(video_list), "-c", "copy", str(video_concat)
    ], "Uniendo clips For Glory")

    # 6. Audio + Video Master
    final_output = OUTPUT_DIR / "promo_badee_al_oud_for_glory_22s.mp4"
    run_cmd([
        "ffmpeg", "-y",
        "-i", str(video_concat),
        "-i", str(master_audio),
        "-c:v", "copy",
        "-c:a", "aac", "-b:a", "192k",
        "-shortest",
        str(final_output)
    ], "Ensamblando Video Final For Glory")

    print("=" * 60)
    print("👑 ¡VIDEO BADE'E AL OUD FOR GLORY GENERADO CON ÉXITO!")
    print(f"📁 Ubicación: {final_output}")
    size_mb = final_output.stat().st_size / (1024 * 1024)
    print(f"📊 Peso: {size_mb:.2f} MB | Duración: {total_dur:.1f} segundos")
    print("=" * 60)
    return str(final_output)

if __name__ == "__main__":
    create_forglory_video()
