"""Bandeja de prospección B2B con registro de decisiones y eventos en SQLite."""
import argparse
import json
import re
import sqlite3
from datetime import date, timedelta
from email.message import EmailMessage
from pathlib import Path
from urllib.parse import urlsplit


ESQUEMA = """
CREATE TABLE IF NOT EXISTS casos (
    id INTEGER PRIMARY KEY, empresa TEXT NOT NULL, dominio TEXT NOT NULL UNIQUE,
    correo TEXT NOT NULL COLLATE NOCASE UNIQUE, fuente TEXT NOT NULL, cita TEXT NOT NULL,
    senal TEXT NOT NULL, puntos INTEGER NOT NULL, decision TEXT NOT NULL DEFAULT 'pendiente'
);
CREATE TABLE IF NOT EXISTS exclusiones (dominio TEXT PRIMARY KEY);
CREATE TABLE IF NOT EXISTS eventos (
    caso INTEGER NOT NULL REFERENCES casos(id), tipo TEXT NOT NULL, fecha TEXT NOT NULL,
    PRIMARY KEY(caso,tipo,fecha)
);
CREATE TABLE IF NOT EXISTS borradores (
    caso INTEGER NOT NULL REFERENCES casos(id), clase TEXT NOT NULL, cuerpo TEXT NOT NULL,
    PRIMARY KEY(caso,clase)
);
"""


def dominio_de(url):
    partes = urlsplit(url)
    return (partes.hostname or "").lower().removeprefix("www.") if partes.scheme == "https" else ""


def verificar(candidato, reglas):
    dominio = dominio_de(candidato["sitio"])
    fuente = dominio_de(candidato["fuente"])
    correo = candidato["correo"].strip().lower()
    emails_en_cita = {v.lower() for v in re.findall(r"[\w.+%-]+@[\w.-]+\.[a-zA-Z]{2,}", candidato["cita"])}
    if not dominio or fuente != dominio or correo not in emails_en_cita or correo.split("@")[-1] != dominio:
        return None
    texto = candidato["senal"].casefold()
    puntos = min(100, 45 + sum(peso for palabra, peso in reglas["senales"].items() if palabra.casefold() in texto))
    if puntos < reglas["minimo"]:
        return None
    return (candidato["empresa"], dominio, correo, candidato["fuente"], candidato["cita"], candidato["senal"], puntos)


def cargar(db, candidatos, reglas):
    for candidato in candidatos:
        fila = verificar(candidato, reglas)
        if fila and not db.execute("SELECT 1 FROM exclusiones WHERE dominio=?", (fila[1],)).fetchone():
            db.execute("""INSERT INTO casos(empresa,dominio,correo,fuente,cita,senal,puntos)
                          VALUES (?,?,?,?,?,?,?) ON CONFLICT DO NOTHING""", fila)


def resolver(db, dominio, accion):
    fila = db.execute("SELECT id FROM casos WHERE dominio=?", (dominio,)).fetchone()
    if not fila:
        raise ValueError("Empresa desconocida: " + dominio)
    if accion not in {"aprobar", "descartar"}:
        raise ValueError("Decisión inválida")
    if accion == "aprobar" and db.execute("SELECT 1 FROM exclusiones WHERE dominio=?", (dominio,)).fetchone():
        raise ValueError("La empresa ya está excluida")
    db.execute("UPDATE casos SET decision=? WHERE id=?", ("aprobado" if accion == "aprobar" else "descartado", fila["id"]))
    if accion == "descartar":
        db.execute("INSERT OR IGNORE INTO exclusiones VALUES (?)", (dominio,))
        db.execute("DELETE FROM borradores WHERE caso=?", (fila["id"],))


def registrar(db, dominio, tipo, fecha):
    date.fromisoformat(fecha)
    if tipo not in {"enviado_manual", "seguimiento_enviado_manual", "respondido", "baja"}:
        raise ValueError("Evento desconocido")
    caso = db.execute("SELECT id FROM casos WHERE dominio=?", (dominio,)).fetchone()
    if not caso:
        raise ValueError("Empresa desconocida: " + dominio)
    db.execute("INSERT OR IGNORE INTO eventos VALUES (?,?,?)", (caso["id"], tipo, fecha))
    if tipo == "baja":
        resolver(db, dominio, "descartar")
    elif tipo in {"respondido", "seguimiento_enviado_manual"}:
        db.execute("DELETE FROM borradores WHERE caso=?", (caso["id"],))
    else:
        db.execute("DELETE FROM borradores WHERE caso=? AND clase='inicial'", (caso["id"],))


def preparar(db, corte, reglas):
    sel = """SELECT c.* FROM casos c LEFT JOIN exclusiones e ON e.dominio=c.dominio
             WHERE decision='aprobado' AND e.dominio IS NULL ORDER BY puntos DESC,id"""
    for caso in db.execute(sel):
        eventos = list(db.execute("SELECT tipo,fecha FROM eventos WHERE caso=? AND fecha<=? ORDER BY fecha", (caso["id"], corte.isoformat())))
        if any(e["tipo"] in {"respondido", "baja", "seguimiento_enviado_manual"} for e in eventos):
            continue
        envios = [date.fromisoformat(e["fecha"]) for e in eventos if e["tipo"] == "enviado_manual"]
        if envios and corte < max(envios) + timedelta(days=reglas["seguimiento_dias"]):
            continue
        clase = "seguimiento" if envios else "inicial"
        mensaje = EmailMessage()
        mensaje["To"] = caso["correo"]
        mensaje["Subject"] = ("Seguimiento" if envios else "Consulta") + " sobre " + caso["empresa"]
        mensaje.set_content("Hola,\n\n" + caso["senal"] + "\n\n" + reglas["pregunta"] + "\n")
        db.execute("INSERT OR IGNORE INTO borradores VALUES (?,?,?)", (caso["id"], clase, mensaje.as_string()))


def informe(db, corte):
    return {"corte": corte.isoformat(), "empresas": db.execute("SELECT count(*) FROM casos").fetchone()[0],
            "decisiones": dict(db.execute("SELECT decision,count(*) FROM casos GROUP BY decision")),
            "borradores_disponibles": dict(db.execute("SELECT clase,count(*) FROM borradores GROUP BY clase")),
            "eventos_hasta_el_corte": dict(db.execute("SELECT tipo,count(*) FROM eventos WHERE fecha<=? GROUP BY tipo", (corte.isoformat(),))),
            "dominios_excluidos": db.execute("SELECT count(*) FROM exclusiones").fetchone()[0]}


def proceso(db, entrada, reglas, corte):
    with db:
        cargar(db, entrada.get("candidatos", []), reglas)
        for d in entrada.get("decisiones", []):
            resolver(db, d["dominio"], d["accion"])
        for e in entrada.get("eventos", []):
            if date.fromisoformat(e["fecha"]) > corte:
                raise ValueError("Un evento supera la fecha de corte")
            registrar(db, e["dominio"], e["tipo"], e["fecha"])
        preparar(db, corte, reglas)
    return informe(db, corte)


def conectar(ruta):
    db = sqlite3.connect(ruta, timeout=15)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    db.executescript(ESQUEMA)
    return db


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--base", type=Path, required=True)
    p.add_argument("--entrada", type=Path, default=Path(__file__).with_name("lote.json"))
    p.add_argument("--reglas", type=Path, default=Path(__file__).with_name("reglas.json"))
    p.add_argument("--corte", type=date.fromisoformat, required=True)
    p.add_argument("--ver", choices=["bandeja", "borradores", "resumen"], default="resumen")
    a = p.parse_args()
    db = conectar(a.base)
    try:
        resumen = proceso(db, json.loads(a.entrada.read_text(encoding="utf-8-sig")),
                          json.loads(a.reglas.read_text(encoding="utf-8-sig")), a.corte)
        if a.ver == "bandeja":
            salida = [dict(r) for r in db.execute("SELECT empresa,dominio,correo,fuente,cita,senal,puntos,decision FROM casos ORDER BY puntos DESC,id")]
        elif a.ver == "borradores":
            salida = [dict(r) for r in db.execute("SELECT c.empresa,b.clase,b.cuerpo FROM borradores b JOIN casos c ON c.id=b.caso ORDER BY c.id")]
        else:
            salida = resumen
        print(json.dumps(salida, indent=2, ensure_ascii=False))
    finally:
        db.close()


if __name__ == "__main__":
    main()
