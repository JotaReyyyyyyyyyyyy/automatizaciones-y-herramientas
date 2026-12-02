"""Control local de compras y presupuesto, en unidades monetarias enteras."""
import argparse
import csv
import json
import sqlite3
from contextlib import closing
from datetime import date
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path

CAMPOS = ("id", "fecha", "tipo", "categoria", "concepto", "monto")
TIPOS = {"presupuesto", "ingreso", "compra", "traspaso"}


def abrir(ruta):
    db = sqlite3.connect(ruta)
    db.execute("""CREATE TABLE IF NOT EXISTS movimientos(
        id TEXT PRIMARY KEY, fecha TEXT NOT NULL, tipo TEXT NOT NULL, categoria TEXT NOT NULL,
        concepto TEXT NOT NULL, monto INTEGER NOT NULL CHECK(monto>0))""")
    return db


def normalizar(fila):
    if not set(CAMPOS) <= set(fila) or any(not (fila[c] or "").strip() for c in CAMPOS):
        raise ValueError("Fila incompleta.")
    identificador, fecha, tipo, categoria, concepto, monto = (fila[c].strip() for c in CAMPOS)
    fecha = date.fromisoformat(fecha).isoformat()
    tipo, categoria = tipo.casefold(), categoria.casefold()
    if tipo not in TIPOS:
        raise ValueError(f"Tipo desconocido: {tipo}")
    valor = int(monto)
    if valor <= 0:
        raise ValueError("El monto debe ser un entero positivo.")
    return identificador, fecha, tipo, categoria, concepto, valor


def importar(db, filas):
    nuevos = repetidos = 0
    with db:
        for numero, fila in enumerate(filas, start=2):
            try:
                datos = normalizar(fila)
            except (TypeError, ValueError) as error:
                raise ValueError(f"Fila {numero}: {error}") from error
            existe = db.execute("""INSERT INTO movimientos VALUES (?,?,?,?,?,?)
                ON CONFLICT(id) DO NOTHING""", datos).rowcount == 0
            if existe:
                anterior = db.execute("SELECT * FROM movimientos WHERE id=?", (datos[0],)).fetchone()
                if anterior != datos:
                    raise ValueError(f"Fila {numero}: ID con datos distintos: {datos[0]}")
                repetidos += 1
            else:
                nuevos += 1
    return {"nuevos": nuevos, "repetidos": repetidos}


def resumen(db, inicio, fin):
    inicio, fin = date.fromisoformat(inicio), date.fromisoformat(fin)
    if fin < inicio:
        raise ValueError("El término precede al inicio.")
    parametros = (inicio.isoformat(), fin.isoformat())
    grupos = db.execute("""SELECT categoria,
        SUM(CASE WHEN tipo='presupuesto' THEN monto ELSE 0 END),
        SUM(CASE WHEN tipo='compra' THEN monto ELSE 0 END)
        FROM movimientos WHERE fecha BETWEEN ? AND ? AND tipo IN ('presupuesto','compra')
        GROUP BY categoria ORDER BY categoria""", parametros)
    categorias = [{"categoria": c, "presupuesto": p, "compras": g, "disponible": p-g}
                  for c, p, g in grupos]
    caja = db.execute("""SELECT COALESCE(SUM(CASE tipo WHEN 'ingreso' THEN monto
        WHEN 'compra' THEN -monto ELSE 0 END),0) FROM movimientos WHERE fecha BETWEEN ? AND ?""",
        parametros).fetchone()[0]
    return {"desde": parametros[0], "hasta": parametros[1],
            "variacion_caja": caja, "categorias": categorias}


def boleta(liquido, tasa):
    tasa = Decimal(tasa)
    if not tasa.is_finite() or not 0 <= tasa < 100 or liquido <= 0:
        raise ValueError("Usa un líquido positivo y una retención entre 0 y menos de 100.")
    bruto = int((Decimal(liquido) / (1 - tasa / 100)).quantize(Decimal(1), rounding=ROUND_HALF_UP))
    return {"liquido": liquido, "bruto_estimado": bruto, "retencion_estimada": bruto-liquido}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", default="finanzas.sqlite")
    cmd = parser.add_subparsers(dest="accion", required=True)
    cmd.add_parser("importar").add_argument("csv", type=Path)
    periodo = cmd.add_parser("resumen")
    periodo.add_argument("desde")
    periodo.add_argument("hasta")
    calculo = cmd.add_parser("boleta")
    calculo.add_argument("--liquido", type=int, required=True)
    calculo.add_argument("--tasa", required=True)
    args = parser.parse_args()
    try:
        if args.accion == "boleta":
            salida = boleta(args.liquido, args.tasa)
        else:
            with closing(abrir(args.db)) as db:
                if args.accion == "importar":
                    with args.csv.open(encoding="utf-8-sig", newline="") as archivo:
                        lector = csv.DictReader(archivo)
                        if not set(CAMPOS) <= set(lector.fieldnames or []):
                            raise ValueError("Faltan columnas del CSV.")
                        salida = importar(db, lector)
                else:
                    salida = resumen(db, args.desde, args.hasta)
        print(json.dumps(salida, ensure_ascii=False, indent=2))
    except (InvalidOperation, ValueError, OverflowError, OSError, sqlite3.Error) as error:
        parser.exit(2, f"{error}\n")


if __name__ == "__main__":
    main()
