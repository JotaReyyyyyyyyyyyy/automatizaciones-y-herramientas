"""Compara el precio final por producto y proveedor."""
import argparse
from collections import defaultdict
import csv
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path


def filas(ruta):
    with ruta.open(encoding="utf-8-sig", newline="") as documento:
        yield from csv.DictReader(documento)


def moneda(valor):
    importe = Decimal(valor)
    if not importe.is_finite() or importe < 0:
        raise ValueError(f"Monto inválido: {valor}")
    return importe


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("objetivos", type=Path)
    parser.add_argument("cotizaciones", type=Path)
    args = parser.parse_args()
    try:
        metas = {}
        for fila in filas(args.objetivos):
            producto = fila["producto"].strip()
            if not producto or producto in metas:
                raise ValueError(f"Objetivo sin producto o repetido: {producto}")
            metas[producto] = moneda(fila["objetivo"])

        historial = defaultdict(dict)
        for fila in filas(args.cotizaciones):
            producto = fila["producto"].strip()
            proveedor = fila["proveedor"].strip()
            fecha = date.fromisoformat(fila["fecha"])
            if producto not in metas or not proveedor:
                raise ValueError(f"Revisa producto o proveedor: {producto}, {proveedor}")
            observaciones = historial[producto, proveedor]
            if fecha in observaciones:
                raise ValueError(f"Cotización repetida: {producto}, {proveedor}, {fecha}")
            observaciones[fecha] = moneda(fila["precio"]) + moneda(fila["despacho"])
    except (OSError, KeyError, TypeError, InvalidOperation, ValueError) as error:
        parser.error(str(error))

    sin_cotizacion = metas.keys() - {producto for producto, _ in historial}
    for producto in sorted(sin_cotizacion):
        print(f"{producto} · sin cotizaciones")

    for (producto, proveedor), registros in sorted(historial.items()):
        ultimas = sorted(registros.items(), reverse=True)[:2]
        fecha, total = ultimas[0]
        meta = "dentro del objetivo" if total <= metas[producto] else "sobre el objetivo"
        variacion = f" · variación {total - ultimas[1][1]:+.2f}" if len(ultimas) == 2 else ""
        print(f"{producto} · {proveedor} · {fecha} · {total:.2f} · {meta}{variacion}")


if __name__ == "__main__":
    main()
