"""Cola local con aprobación editorial y exportación de piezas por canal."""
import argparse
import hashlib
import json
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path


def fecha_utc(valor):
    fecha = datetime.fromisoformat(valor)
    if fecha.tzinfo is None:
        raise ValueError("La fecha necesita zona horaria.")
    return fecha.astimezone(timezone.utc).isoformat(timespec="seconds")


def abrir(ruta):
    db = sqlite3.connect(ruta)
    db.row_factory = sqlite3.Row
    db.executescript("""
        CREATE TABLE IF NOT EXISTS piezas (
            id TEXT PRIMARY KEY, titulo TEXT NOT NULL, texto TEXT NOT NULL,
            canales TEXT NOT NULL, salida TEXT NOT NULL, version INTEGER NOT NULL,
            estado TEXT NOT NULL, revisor TEXT, firma TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS decisiones (
            pieza TEXT, version INTEGER, estado TEXT, revisor TEXT,
            momento TEXT DEFAULT CURRENT_TIMESTAMP
        );
    """)
    return db


def importar(db, piezas):
    if not isinstance(piezas, list):
        raise ValueError("Se espera una lista de piezas.")
    with db:
        for p in piezas:
            if not isinstance(p, dict) or not all(
                isinstance(p.get(k), str) and p[k].strip()
                for k in ("id", "titulo", "texto", "salida")
            ):
                raise ValueError("Cada pieza requiere id, titulo, texto y salida.")
            canales = p.get("canales")
            if not isinstance(canales, list) or not canales or not all(
                isinstance(c, str) and c.strip() for c in canales
            ):
                raise ValueError("Cada pieza requiere al menos un canal.")
            datos = (p["titulo"].strip(), p["texto"].strip(),
                     json.dumps(sorted({c.strip() for c in canales}), ensure_ascii=False),
                     fecha_utc(p["salida"]))
            firma = hashlib.sha256(json.dumps(datos, ensure_ascii=False).encode()).hexdigest()
            db.execute("""
                INSERT INTO piezas VALUES (?,?,?,?,?,1,'revision',NULL,?)
                ON CONFLICT(id) DO UPDATE SET titulo=excluded.titulo, texto=excluded.texto,
                canales=excluded.canales, salida=excluded.salida, firma=excluded.firma,
                version=version+1, estado='revision', revisor=NULL WHERE firma<>excluded.firma
            """, (p["id"].strip(), *datos, firma))


def decidir(db, pieza, version, decision, revisor):
    if decision not in ("aprobada", "rechazada") or not revisor.strip():
        raise ValueError("Se necesita una decisión y un revisor.")
    with db:
        result = db.execute("""UPDATE piezas SET estado=?, revisor=?
            WHERE id=? AND version=? AND estado='revision'""",
            (decision, revisor.strip(), pieza, version))
        if result.rowcount != 1:
            raise ValueError("La revisión ya se resolvió o la versión cambió.")
        db.execute("INSERT INTO decisiones(pieza,version,estado,revisor) VALUES (?,?,?,?)",
                   (pieza, version, decision, revisor.strip()))


def exportar(db, hasta):
    consulta = db.execute("""SELECT * FROM piezas WHERE estado='aprobada' AND salida<=?
        ORDER BY salida,id""", (fecha_utc(hasta),))
    for p in consulta:
        for canal in json.loads(p["canales"]):
            clave = json.dumps([p["id"], p["version"], canal], ensure_ascii=False)
            yield {"clave": clave, "pieza": p["id"], "version": p["version"],
                   "canal": canal, "titulo": p["titulo"], "texto": p["texto"],
                   "salida": p["salida"], "estado": p["estado"], "revisor": p["revisor"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", default="editorial.sqlite")
    sub = parser.add_subparsers(dest="accion", required=True)
    sub.add_parser("importar").add_argument("archivo", type=Path)
    sub.add_parser("listar")
    decidir_cmd = sub.add_parser("decidir")
    decidir_cmd.add_argument("pieza")
    decidir_cmd.add_argument("version", type=int)
    decidir_cmd.add_argument("decision", choices=["aprobada", "rechazada"])
    decidir_cmd.add_argument("revisor")
    sub.add_parser("exportar").add_argument("--hasta", required=True)
    args = parser.parse_args()
    try:
        with closing(abrir(args.db)) as db:
            if args.accion == "importar":
                importar(db, json.loads(args.archivo.read_text(encoding="utf-8-sig")))
            elif args.accion == "decidir":
                decidir(db, args.pieza, args.version, args.decision, args.revisor)
            elif args.accion == "listar":
                filas = db.execute("SELECT id,titulo,version,estado,salida FROM piezas ORDER BY salida,id")
                print(json.dumps([dict(f) for f in filas], ensure_ascii=False, indent=2))
            else:
                print(json.dumps({"salidas": list(exportar(db, args.hasta))}, ensure_ascii=False, indent=2))
    except (ValueError, OSError, sqlite3.Error) as error:
        parser.exit(2, f"{error}\n")


if __name__ == "__main__":
    main()
