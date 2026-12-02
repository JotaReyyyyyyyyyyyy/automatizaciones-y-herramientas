"""Costeo de un lote de producción y precio por porción."""
import argparse
from decimal import Decimal, InvalidOperation, ROUND_CEILING
import json
from pathlib import Path


def numero(valor, campo, positivo=False):
    cantidad = Decimal(str(valor))
    if not cantidad.is_finite() or cantidad < 0 or (positivo and cantidad == 0):
        raise ValueError(f"Revisa {campo}: {valor}")
    return cantidad


def calcular(config):
    porciones = numero(config["porciones_vendibles"], "porciones", positivo=True)
    if porciones != porciones.to_integral_value():
        raise ValueError("Las porciones vendibles deben ser enteras.")

    margen = numero(config["margen_pct"], "margen_pct") / 100
    comision = numero(config["comision_pct"], "comision_pct") / 100
    if margen + comision >= 1:
        raise ValueError("El margen y la comisión deben sumar menos de 100 %.")

    detalle = []
    for ingrediente in config["ingredientes"]:
        compra = numero(ingrediente["comprada"], "cantidad comprada", positivo=True)
        usada = numero(ingrediente["utilizada"], "cantidad utilizada", positivo=True)
        precio = numero(ingrediente["precio_compra"], "precio de compra")
        detalle.append((ingrediente["nombre"], precio * usada / compra))
    for extra in config.get("extras", []):
        detalle.append((extra["nombre"], numero(extra["total"], "costo extra")))

    if not detalle:
        raise ValueError("Incluye ingredientes o costos extras.")

    total = sum((costo for _, costo in detalle), Decimal(0))
    unitario = total / porciones
    precio_objetivo = (unitario / (1 - margen - comision)).quantize(
        Decimal("1"), rounding=ROUND_CEILING
    )
    return detalle, total, unitario, precio_objetivo


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receta", type=Path)
    args = parser.parse_args()
    try:
        config = json.loads(args.receta.read_text(encoding="utf-8-sig"), parse_float=Decimal)
        detalle, total, unitario, precio = calcular(config)
    except (KeyError, ValueError, TypeError, OSError, InvalidOperation) as error:
        parser.error(str(error))
    print(config.get("nombre", "Receta"))
    for nombre, costo in detalle:
        print(f"  {nombre}: {costo:.2f}")
    print(f"Costo del lote: {total:.2f}")
    print(f"Costo por porción: {unitario:.2f}")
    print(f"Precio objetivo por porción: {precio}")


if __name__ == "__main__":
    main()
