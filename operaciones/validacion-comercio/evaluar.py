"""Evalúa economía por pedido, riesgo de rechazo y caja antes de vender."""
import argparse
import json
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path

IMPORTES = (
    "precio_producto", "despacho_cobrado", "producto_puesto", "despacho_ida", "empaque",
    "comision_fija", "comision_pct", "tributos_netos_entrega", "adquisicion",
    "fijo_asignado", "rechazo_pct", "despacho_retorno", "merma_rechazo",
    "cargo_rechazo", "anticipado_por_pedido", "caja_disponible", "precio_final_comparable",
)
TASAS = {"comision_pct", "rechazo_pct"}
TEXTOS = ("producto", "moneda", "motivo_compra", "origen_costos", "origen_comparable")
CIEN = Decimal(100)


def presentar(valor):
    return format(valor.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP), "f")


def evaluar(datos):
    if not isinstance(datos, dict):
        raise ValueError("Se requiere un objeto JSON.")
    faltan = [k for k in (*IMPORTES, "pedidos_simultaneos", *TEXTOS)
              if datos.get(k) is None or str(datos[k]).strip() == ""]
    if faltan:
        return {"estado": "incompleto", "faltantes": faltan}
    if any(not isinstance(datos[k], str) for k in TEXTOS):
        raise ValueError("Las descripciones y fuentes deben ser texto.")
    valores = {}
    for k in (*IMPORTES, "pedidos_simultaneos"):
        try:
            valor = Decimal(str(datos[k]))
        except InvalidOperation as error:
            raise ValueError(f"{k} debe ser numérico.") from error
        if not valor.is_finite() or valor < 0 or (k in TASAS and valor > CIEN):
            raise ValueError(f"Valor fuera de rango en {k}.")
        valores[k] = valor
    v = valores
    pedidos = v["pedidos_simultaneos"]
    if pedidos < 1 or pedidos != pedidos.to_integral_value():
        raise ValueError("pedidos_simultaneos debe ser un entero positivo.")
    cobro = v["precio_producto"] + v["despacho_cobrado"]
    if cobro <= 0 or v["precio_final_comparable"] <= 0:
        raise ValueError("Se requieren precios finales positivos.")
    if v["merma_rechazo"] > v["producto_puesto"]:
        raise ValueError("La merma de producto no puede superar su costo.")
    comunes = v["despacho_ida"] + v["empaque"] + v["adquisicion"] + v["fijo_asignado"]
    comision = v["comision_fija"] + cobro * v["comision_pct"] / CIEN
    costo_entrega = comunes + v["producto_puesto"] + comision + v["tributos_netos_entrega"]
    margen_entrega = cobro - costo_entrega
    costo_rechazo = comunes + v["despacho_retorno"] + v["merma_rechazo"] + v["cargo_rechazo"]
    r = v["rechazo_pct"] / CIEN
    esperado = (1 - r) * margen_entrega - r * costo_rechazo
    caja = v["anticipado_por_pedido"] * pedidos
    brecha = v["caja_disponible"] - caja
    diferencia = cobro - v["precio_final_comparable"]
    return {
        "estado": "calculado", "producto": datos["producto"], "moneda": datos["moneda"],
        "precio_final_comprador": presentar(cobro), "costo_entregado": presentar(costo_entrega),
        "resultado_por_entrega": presentar(margen_entrega),
        "margen_entrega_pct": presentar(CIEN * margen_entrega / cobro),
        "perdida_por_rechazo": presentar(costo_rechazo), "esperado_por_intento": presentar(esperado),
        "caja_para_pedidos_simultaneos": presentar(caja), "exceso_o_faltante_de_caja": presentar(brecha),
        "diferencia_frente_a_comparable": presentar(diferencia),
        "resultado_esperado_positivo": esperado > 0, "caja_suficiente": brecha >= 0,
        "motivo_compra_declarado": datos["motivo_compra"],
        "origen_costos": datos["origen_costos"], "origen_comparable": datos["origen_comparable"],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("escenario", type=Path)
    args = parser.parse_args()
    try:
        datos = json.loads(args.escenario.read_text(encoding="utf-8-sig"), parse_float=Decimal)
        resultado = evaluar(datos)
        print(json.dumps(resultado, ensure_ascii=False, indent=2))
    except (OSError, ValueError, InvalidOperation) as error:
        parser.exit(2, f"{error}\n")


if __name__ == "__main__":
    main()
