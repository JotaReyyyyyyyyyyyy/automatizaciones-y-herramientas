"""Busca términos en notas o exportaciones elegidas por el usuario."""
import argparse
from pathlib import Path
import re


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archivo", action="append", required=True, type=Path)
    parser.add_argument("--termino", action="append", required=True)
    parser.add_argument("--limite", type=int, default=40)
    args = parser.parse_args()
    if not 1 <= args.limite <= 500 or any(not termino.strip() for termino in args.termino):
        parser.error("Indica términos con texto y un límite entre 1 y 500")
    for ruta in args.archivo:
        if not ruta.is_file() or ruta.suffix.casefold() not in {".md", ".txt", ".jsonl"}:
            parser.error(f"Se esperaban archivos TXT, MD o JSONL: {ruta}")
    patron = re.compile("|".join(re.escape(x) for x in args.termino), re.IGNORECASE)
    contador = 0
    for ruta in args.archivo:
        with ruta.open(encoding="utf-8-sig") as archivo:
            for numero, linea in enumerate(archivo, start=1):
                coincidencia = patron.search(linea)
                if coincidencia:
                    desde = max(0, coincidencia.start() - 95)
                    hasta = coincidencia.end() + 130
                    fragmento = " ".join(linea[desde:hasta].split())
                    print(f"{ruta.name}:{numero} {fragmento}")
                    contador += 1
                    if contador == args.limite:
                        return


if __name__ == "__main__":
    main()
