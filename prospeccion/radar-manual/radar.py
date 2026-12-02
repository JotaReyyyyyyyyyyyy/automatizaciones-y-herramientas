"""Prioriza expedientes y prepara una carpeta de revisión. Python 3.10+."""
import argparse
import csv
import hashlib
import json
from datetime import date, timedelta
from email.message import EmailMessage
from pathlib import Path
from urllib.parse import urlsplit


def leer_json(ruta):
    return json.loads(ruta.read_text(encoding="utf-8-sig"))


def fecha(valor):
    return date.fromisoformat(valor)


def sumar_habiles(inicio, dias):
    while dias > 0:
        inicio += timedelta(days=1)
        if inicio.weekday() < 5:
            dias -= 1
    return inicio


def clasificar(aviso, reglas, corte):
    enlace = urlsplit(aviso["fuente"])
    if enlace.scheme != "https" or not enlace.hostname or not aviso["evidencia"].strip():
        return 0, "Falta evidencia verificable"
    antiguedad = (corte - fecha(aviso["fecha"])).days
    if not 0 <= antiguedad <= reglas["vigencia_dias"]:
        return 0, "Fuera de vigencia"
    detalle = aviso["evidencia"].casefold()
    senales = [s for s in reglas["senales"] if s.casefold() in detalle]
    puntos = min(100, 30 + 25 * len(senales) + (15 if antiguedad <= 7 else 0))
    return puntos, ", ".join(senales) or "Sin señal del servicio"


def escribir_csv(ruta, registros, columnas):
    with ruta.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=columnas)
        writer.writeheader()
        writer.writerows(registros)


def ejecutar(entrada, reglas, decisiones, eventos, corte, salida):
    salida.mkdir(parents=True, exist_ok=True)
    if isinstance(entrada, dict):
        entrada = entrada["avisos"]
    casos = {}
    for aviso in entrada:
        clave = aviso["id"]
        if clave in casos and aviso != casos[clave]:
            raise ValueError("Hay dos avisos distintos con el mismo ID: " + clave)
        casos[clave] = aviso
    if set(decisiones) - casos.keys() or any(e["id"] not in casos for e in eventos):
        raise ValueError("Decisión o evento de un expediente desconocido")
    permitidos = {"envio_manual", "respuesta", "baja"}
    if any(e["tipo"] not in permitidos for e in eventos):
        raise ValueError("Tipo de evento desconocido")
    if any(valor not in {"aprobar", "descartar", "pendiente"} for valor in decisiones.values()):
        raise ValueError("Decisión desconocida")
    filas, borradores = [], {}
    for clave, aviso in casos.items():
        puntos, razon = clasificar(aviso, reglas, corte)
        decision = decisiones.get(clave, "pendiente")
        historial = [e for e in eventos if e["id"] == clave and fecha(e["fecha"]) <= corte]
        tipos = {e["tipo"] for e in historial}
        envios = [fecha(e["fecha"]) for e in historial if e["tipo"] == "envio_manual"]
        proxima = ""
        if "baja" in tipos or decision == "descartar":
            estado = "Excluido"
        elif "respuesta" in tipos:
            estado = "Respondido"
        elif envios:
            vencimiento = sumar_habiles(max(envios), reglas["seguimiento_habiles"])
            proxima = vencimiento.isoformat()
            estado = "Revisar seguimiento" if corte >= vencimiento else "En espera"
        elif puntos < reglas["puntaje_minimo"]:
            estado = "Fuera de criterio"
        elif decision == "aprobar":
            estado = "Borrador manual"
            msg = EmailMessage()
            msg["Subject"] = "Consulta sobre " + aviso["titulo"]
            if aviso.get("correo"):
                msg["To"] = aviso["correo"]
            msg.set_content("Hola,\n\nEn el aviso «" + aviso["titulo"] + "» se indica:\n" +
                            aviso["evidencia"] + "\n\n" + reglas["pregunta"] + "\n")
            nombre = hashlib.sha256(clave.encode()).hexdigest()[:16] + ".eml"
            borradores[nombre] = msg.as_bytes()
        else:
            estado = "Pendiente de revisión"
        filas.append({"id": clave, "organizacion": aviso["organizacion"], "aviso": aviso["titulo"],
                      "fecha": aviso["fecha"], "fuente": aviso["fuente"], "evidencia": aviso["evidencia"],
                      "puntos": puntos, "fundamento": razon, "estado": estado, "revisar_el": proxima})
    filas.sort(key=lambda r: (-r["puntos"], r["id"]))
    carpeta = salida / "borradores"
    carpeta.mkdir(exist_ok=True)
    # Esta carpeta pertenece a la herramienta. Retira solo borradores con su nombre generado.
    for nombre in carpeta.glob("*.eml"):
        if len(nombre.stem) == 16 and all(c in "0123456789abcdef" for c in nombre.stem) and nombre.name not in borradores:
            nombre.unlink()
    for nombre, cuerpo in borradores.items():
        (carpeta / nombre).write_bytes(cuerpo)
    escribir_csv(salida / "expedientes.csv", filas, [
        "id", "organizacion", "aviso", "fecha", "fuente", "evidencia", "puntos", "fundamento", "estado", "revisar_el"])
    conteos = {e: sum(r["estado"] == e for r in filas) for e in sorted({r["estado"] for r in filas})}
    informe = {"corte": corte.isoformat(), "expedientes": len(filas), "por_estado": conteos,
               "borradores_disponibles": len(borradores)}
    (salida / "informe.json").write_text(json.dumps(informe, ensure_ascii=False, indent=2), encoding="utf-8")
    return informe


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--avisos", type=Path, default=Path(__file__).with_name("avisos.json"))
    p.add_argument("--reglas", type=Path, default=Path(__file__).with_name("reglas.json"))
    p.add_argument("--decisiones", type=Path, default=Path(__file__).with_name("decisiones.json"))
    p.add_argument("--eventos", type=Path, default=Path(__file__).with_name("eventos.json"))
    p.add_argument("--corte", type=fecha, required=True)
    p.add_argument("--salida", type=Path, required=True)
    a = p.parse_args()
    print(json.dumps(ejecutar(leer_json(a.avisos), leer_json(a.reglas), leer_json(a.decisiones),
                              leer_json(a.eventos), a.corte, a.salida), ensure_ascii=False, indent=2))
