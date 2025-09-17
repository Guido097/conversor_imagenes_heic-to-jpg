#!/usr/bin/env python3
"""
heic_to_jpeg.py — Convertir .heic/.heif a JPEG con mínima pérdida.

Características
- Soporta archivo único o carpeta (con opción recursiva).
- Preserva EXIF e ICC por defecto.
- Opción para convertir a sRGB (recomendado para compatibilidad).
- Sin subsampling (4:4:4) por defecto para máxima fidelidad de color.
- Maneja transparencia aplanando sobre un color de fondo.
- Aplica orientación EXIF (auto-rotación).

Uso (ejemplos)
    python heic_to_jpeg.py input/foto.heic --out output --quality 96 --subsampling 0 --progressive --convert-srgb
    python heic_to_jpeg.py input --recursive --out output --quality 96 --subsampling 0 --progressive --convert-srgb

Requisitos
    pip install pillow pillow-heif
"""
from __future__ import annotations

import argparse
import io
import sys
from pathlib import Path
from typing import Iterable, Tuple

from PIL import Image, ImageOps
import pillow_heif

# Color management opcional
try:
    from PIL import ImageCms
    _HAS_IMAGECMS = True
except Exception:
    _HAS_IMAGECMS = False

pillow_heif.register_heif_opener()


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
        description="Convertir HEIC/HEIF a JPEG de alta calidad."
    )
    # input ahora es opcional: por defecto .\input
    p.add_argument("input", nargs="?", default="input",
                   help="Archivo o carpeta de entrada (por defecto: ./input)")
    p.add_argument("--out", type=str, default="output",
                   help="Carpeta de salida (por defecto: ./output)")
    p.add_argument("--quality", type=int, default=96,
                   help="Calidad JPEG (85–100; 92–98 recomendado)")
    p.add_argument("--subsampling", type=int, default=0, choices=(0, 1, 2),
                   help="Submuestreo cromático (0=4:4:4 mejor, 1=4:2:2, 2=4:2:0 más chico)")
    p.add_argument("--progressive", action="store_true",
                   help="Guardar como JPEG progresivo")
    p.add_argument("--convert-srgb", action="store_true",
                   help="Convertir del ICC origen a sRGB (mejor compatibilidad).")
    p.add_argument("--background", type=str, default="#ffffff",
                   help="Color de fondo para aplanar transparencia (hex, ej. #ffffff).")
    p.add_argument("--overwrite", action="store_true",
                   help="Sobrescribir JPG existentes")
    p.add_argument("--recursive", action="store_true",
                   help="Procesar subcarpetas si la entrada es carpeta")
    return p.parse_args()



def is_heic(path: Path) -> bool:
    return path.suffix.lower() in {".heic", ".heif"}


def iter_inputs(root: Path, recursive: bool = False) -> Iterable[Path]:
    if root.is_file():
        yield root
    elif root.is_dir():
        if recursive:
            yield from (p for p in root.rglob("*") if p.is_file() and is_heic(p))
        else:
            yield from (p for p in root.iterdir() if p.is_file() and is_heic(p))
    else:
        raise FileNotFoundError(f"No existe la ruta: {root}")


def parse_hex_color(c: str) -> Tuple[int, int, int]:
    c = c.strip().lstrip("#")
    if len(c) in (3, 4):
        c = "".join(ch * 2 for ch in c[:3])
    if len(c) != 6:
        return (255, 255, 255)
    r = int(c[0:2], 16)
    g = int(c[2:4], 16)
    b = int(c[4:6], 16)
    return (r, g, b)


def convert_one(
    src: Path,
    out_dir: Path | None,
    *,
    quality: int,
    subsampling: int,
    progressive: bool,
    convert_srgb: bool,
    bg_hex: str,
    overwrite: bool,
) -> Path | None:
    out_dir = out_dir or src.parent
    out_dir.mkdir(parents=True, exist_ok=True)
    dst = out_dir / (src.stem + ".jpg")
    if dst.exists() and not overwrite:
        print(f"[skip] {dst} ya existe (usa --overwrite para regenerar)", file=sys.stderr)
        return None

    with Image.open(src) as im:
        # Guardar metadatos disponibles
        exif_bytes = im.info.get("exif", None)
        icc_bytes = im.info.get("icc_profile", None)

        # Corrige orientación según EXIF
        im = ImageOps.exif_transpose(im)

        # Manejo de transparencia (JPEG no soporta alfa)
        has_alpha = ("A" in im.getbands()) or ("transparency" in im.info)
        if has_alpha:
            bg_color = parse_hex_color(bg_hex)
            base = Image.new("RGB", im.size, bg_color)
            if im.mode in ("RGBA", "LA"):
                mask = im.split()[-1]
                base.paste(im.convert("RGB"), mask=mask)
                im = base
            elif im.mode == "P" and "transparency" in im.info:
                im = im.convert("RGBA")
                mask = im.split()[-1]
                base.paste(im.convert("RGB"), mask=mask)
                im = base
            else:
                im = im.convert("RGB")
        else:
            if im.mode != "RGB":
                im = im.convert("RGB")

        # Gestión de color a sRGB si se solicita
        save_icc = icc_bytes  # por defecto preserva el ICC original si existe
        if convert_srgb:
            if not _HAS_IMAGECMS:
                print("[warn] --convert-srgb solicitado, pero PIL.ImageCms no está disponible; se omite.",
                      file=sys.stderr)
            else:
                try:
                    if icc_bytes:
                        src_profile = ImageCms.ImageCmsProfile(io.BytesIO(icc_bytes))
                    else:
                        src_profile = ImageCms.createProfile("sRGB")
                    dst_profile = ImageCms.createProfile("sRGB")
                    im = ImageCms.profileToProfile(im, src_profile, dst_profile, outputMode="RGB")
                    # Muchos visores asumen sRGB por defecto, así que no es crítico embeber el ICC sRGB.
                    # Si querés forzar embeber uno, necesitás un archivo .icc de sRGB y leer sus bytes.
                    save_icc = None
                except Exception as e:
                    print(f"[warn] Falló la conversión ICC ({e}); se conserva el perfil original si existe.",
                          file=sys.stderr)
                    save_icc = icc_bytes

        # Guardado de alta calidad
        save_kwargs = dict(
            format="JPEG",
            quality=quality,
            subsampling=subsampling,
            optimize=True,
            progressive=progressive,
        )
        if exif_bytes:
            save_kwargs["exif"] = exif_bytes
        if save_icc:
            save_kwargs["icc_profile"] = save_icc

        im.save(dst, **save_kwargs)

    print(f"[ok] {src} -> {dst}")
    return dst


def main():
    args = parse_args()
    src_path = Path(args.input)
    out_dir = Path(args.out) if args.out else None

    count = 0
    for p in iter_inputs(src_path, recursive=args.recursive):
        try:
            out = convert_one(
                p,
                out_dir,
                quality=args.quality,
                subsampling=args.subsampling,
                progressive=args.progressive,
                convert_srgb=args.convert_srgb,
                bg_hex=args.background,
                overwrite=args.overwrite,
            )
            if out:
                count += 1
        except Exception as e:
            print(f"[err] {p}: {e}", file=sys.stderr)
    print(f"Listo. Convertidos {count} archivo(s).")


if __name__ == "__main__":
    main()
