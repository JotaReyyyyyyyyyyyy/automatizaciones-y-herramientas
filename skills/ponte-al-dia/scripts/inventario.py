"""Inventario local con SHA-256 y extracción opcional de PDF."""
from __future__ import annotations

import argparse
from datetime import datetime
import hashlib
import os
from pathlib import Path
import sys


def digest(path: Path) -> bytes:
    with path.open("rb") as archivo:
        return hashlib.file_digest(archivo, "sha256").digest()


def listar(raiz: Path, exclusiones: set[str]):
    for directorio, subcarpetas, nombres in os.walk(raiz):
        base = Path(directorio)
        subcarpetas[:] = sorted(
            nombre for nombre in subcarpetas
            if not nombre.startswith(".")
            and nombre.casefold() not in exclusiones
            and not (base / nombre).is_symlink()
        )
        for nombre in sorted(nombres):
            ruta = base / nombre
            if not nombre.startswith(".") and not ruta.is_symlink():
                yield ruta


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("carpeta", type=Path)
    parser.add_argument("--excluir", nargs="+", default=[])
    parser.add_argument("--texto", type=Path, help="Destino externo para extraer PDFs")
    args = parser.parse_args()
    raiz = args.carpeta.resolve()
    if not raiz.is_dir():
        parser.error(f"Carpeta inexistente: {raiz}")
    salida = args.texto.resolve() if args.texto else None
    if salida and salida.is_relative_to(raiz):
        parser.error("--texto debe estar fuera de la carpeta de origen")
    if salida:
        try:
            from pypdf import PdfReader
            from pypdf.errors import PdfReadError
        except ImportError:
            parser.error("Para leer PDFs, instala pypdf: python -m pip install pypdf")

    print("archivo\tmodificado\tbytes\tduplicado_de")
    originales: dict[bytes, Path] = {}
    fallos = 0
    for ruta in listar(raiz, {nombre.casefold() for nombre in args.excluir}):
        relativa = ruta.relative_to(raiz)
        try:
            datos = ruta.stat()
            huella = digest(ruta)
            repetido = originales.get(huella)
            originales.setdefault(huella, relativa)
            fecha = datetime.fromtimestamp(datos.st_mtime).isoformat(timespec="minutes")
            print(f"{relativa.as_posix()}\t{fecha}\t{datos.st_size}\t{repetido or ''}")
            if salida and ruta.suffix.casefold() == ".pdf" and repetido is None:
                destino = salida / relativa.parent / (relativa.name + ".txt")
                paginas = []
                try:
                    for indice, pagina in enumerate(PdfReader(ruta).pages, start=1):
                        texto = pagina.extract_text() or "[Página sin texto extraíble]"
                        paginas.append(f"=== Página {indice} ===\n{texto}")
                except PdfReadError as error:
                    raise ValueError(f"PDF ilegible: {error}") from error
                destino.parent.mkdir(parents=True, exist_ok=True)
                destino.write_text("\n\n".join(paginas), encoding="utf-8")
        except (OSError, ValueError, RuntimeError, KeyError) as error:
            fallos += 1
            print(f"{relativa}: {error}", file=sys.stderr)
    return int(fallos > 0)


if __name__ == "__main__":
    raise SystemExit(main())
