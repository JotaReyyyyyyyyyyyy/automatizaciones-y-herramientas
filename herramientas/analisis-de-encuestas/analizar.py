"""Resume por variante respuestas de una encuesta comercial."""
import argparse
from collections import defaultdict
import csv
from decimal import Decimal, InvalidOperation
from pathlib import Path
from statistics import mean, median


def valor(campo, maximo=None):
    numero = Decimal(campo)
    if not numero.is_finite() or numero < 0 or (maximo is not None and numero > maximo):
        raise ValueError(f"Valor fuera de rango: {campo}")
    return numero


def analizar(fuente):
    variantes = defaultdict(list)
    observadas = set()
    with fuente.open(encoding="utf-8-sig", newline="") as archivo:
        for fila in csv.DictReader(archivo):
            identificador = fila["respuesta_id"].strip()
            variante = fila["variante"].strip()
            par = (identificador, variante)
            if not all(par) or par in observadas:
                raise ValueError(f"Respuesta sin ID/variante o duplicada: {par}")
            registro = (
                valor(fila["primera_impresion"], 100),
                valor(fila["disposicion_pagar"]),
                valor(fila["recomendacion"], 10),
            )
            observadas.add(par)
            variantes[variante].append(registro)
    if not variantes:
        raise ValueError("La encuesta no tiene respuestas.")
    return variantes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("respuestas", type=Path)
    args = parser.parse_args()
    try:
        datos = analizar(args.respuestas)
    except (OSError, KeyError, TypeError, InvalidOperation, ValueError) as error:
        parser.error(str(error))
    for variante, filas in sorted(datos.items()):
        impresion, pago, recomendacion = zip(*filas)
        print(f"{variante} · n={len(filas)}")
        print(f"  Primera impresión media: {mean(impresion):.1f}/100")
        print(f"  Disposición a pagar mediana: {median(pago):.2f}")
        print(f"  Recomendación media: {mean(recomendacion):.1f}/10")


if __name__ == "__main__":
    main()
