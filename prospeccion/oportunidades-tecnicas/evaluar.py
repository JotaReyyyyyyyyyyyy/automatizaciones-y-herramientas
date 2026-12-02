"""Construye fichas de licitación a partir de avisos y extractos de sus bases."""
import argparse
import csv
import json
import unicodedata
from datetime import date
from pathlib import Path
from urllib.request import HTTPRedirectHandler, Request, build_opener
from urllib.parse import urlsplit


def normalizar(texto):
    return "".join(c for c in unicodedata.normalize("NFD", texto.casefold()) if not unicodedata.combining(c))


def enlace_publicado(url):
    partes = urlsplit(url)
    return partes.scheme == "https" and bool(partes.hostname)


def leer_fuente(url):
    """Lee una exportación JSON publicada por el operador de la fuente."""
    if not enlace_publicado(url):
        raise ValueError("La fuente debe usar HTTPS")

    class RedireccionHTTPS(HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            if not enlace_publicado(newurl):
                raise ValueError("La redirección debe mantener HTTPS")
            return super().redirect_request(req, fp, code, msg, headers, newurl)

    peticion = Request(url, headers={"Accept": "application/json"})
    with build_opener(RedireccionHTTPS()).open(peticion, timeout=15) as respuesta:
        datos = respuesta.read(2_000_001)
    if len(datos) > 2_000_000:
        raise ValueError("La exportación excede 2 MB")
    return json.loads(datos.decode("utf-8-sig"))


def evaluar(avisos, perfil, decisiones, corte):
    fichas = {}
    for aviso in avisos:
        clave = aviso["id"]
        if clave in fichas:
            if fichas[clave][0] != aviso:
                raise ValueError("Dos versiones distintas usan el mismo ID: " + clave)
            continue
        requisitos = []
        for extracto in aviso["extractos"]:
            if not str(extracto["seccion"]).strip() or not enlace_publicado(extracto["url"]) or not extracto["texto"].strip():
                continue
            texto = normalizar(extracto["texto"])
            for servicio, sinonimos in perfil["servicios"].items():
                encontrados = [s for s in sinonimos if normalizar(s) in texto]
                if encontrados:
                    requisitos.append({"servicio": servicio, "coincidencias": encontrados,
                                       "seccion": extracto["seccion"], "cita": extracto["texto"],
                                       "fuente": extracto["url"]})
        servicios = sorted({r["servicio"] for r in requisitos})
        dias = (date.fromisoformat(aviso["cierre"]) - corte).days
        fecha_publicacion = date.fromisoformat(aviso["publicacion"])
        motivos = []
        if fecha_publicacion > corte or dias < 0:
            motivos.append("Convocatoria fuera de plazo")
        if not enlace_publicado(aviso["fuente"]):
            motivos.append("Sin enlace de convocatoria")
        if aviso["region"] not in perfil["regiones"]:
            motivos.append("Fuera del territorio")
        if not servicios:
            motivos.append("Sin requisito documentado para los servicios")
        decision = decisiones.get(clave, "pendiente")
        if decision not in {"pendiente", "preseleccionar", "descartar"}:
            raise ValueError("Decisión inválida")
        puntos = min(100, 40 * len(servicios) + (15 if dias >= perfil["dias_preparacion"] else 0)) if not motivos else 0
        if decision == "descartar":
            estado = "Descartada en revisión"
        elif motivos:
            estado = "Fuera de criterio"
        elif decision == "preseleccionar":
            estado = "Preseleccionada"
        else:
            estado = "Revisar bases"
        fichas[clave] = (aviso, {"id": clave, "entidad": aviso["entidad"], "titulo": aviso["titulo"],
                         "fuente_convocatoria": aviso["fuente"], "publicacion": aviso["publicacion"],
                         "cierre": aviso["cierre"], "dias_al_cierre": dias, "region": aviso["region"],
                         "lineas_de_servicio": servicios, "requisitos": requisitos, "puntos": puntos,
                         "estado": estado, "motivos": motivos})
    if set(decisiones) - fichas.keys():
        raise ValueError("Se revisó un ID que no está en la entrada")
    return sorted((r for _, r in fichas.values()), key=lambda f: (-f["puntos"], f["cierre"], f["id"]))


def exportar(fichas, salida):
    salida.mkdir(parents=True, exist_ok=True)
    (salida / "fichas.json").write_text(json.dumps(fichas, ensure_ascii=False, indent=2), encoding="utf-8")
    with (salida / "prioridad.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["ID", "Convocatoria", "Mandante", "Región", "Cierre", "Puntaje", "Líneas", "Estado", "Motivo", "Enlace"])
        for r in fichas:
            w.writerow([r["id"], r["titulo"], r["entidad"], r["region"], r["cierre"], r["puntos"],
                        " / ".join(r["lineas_de_servicio"]), r["estado"], " / ".join(r["motivos"]), r["fuente_convocatoria"]])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for opcion, archivo in [("avisos", "avisos.json"), ("perfil", "perfil.json"), ("decisiones", "decisiones.json")]:
        p.add_argument("--" + opcion, type=Path, default=Path(__file__).with_name(archivo))
    p.add_argument("--corte", required=True, type=date.fromisoformat)
    p.add_argument("--salida", type=Path, required=True)
    p.add_argument("--url", help="Exportación JSON HTTPS del organismo en el formato de avisos.json")
    a = p.parse_args()
    def leer(ruta):
        return json.loads(ruta.read_text(encoding="utf-8-sig"))

    avisos = leer_fuente(a.url) if a.url else leer(a.avisos)
    if isinstance(avisos, dict):
        avisos = avisos["avisos"]
    fichas = evaluar(avisos, leer(a.perfil), leer(a.decisiones), a.corte)
    exportar(fichas, a.salida)
    print(json.dumps({estado: sum(f["estado"] == estado for f in fichas) for estado in sorted({f["estado"] for f in fichas})}, ensure_ascii=False))
