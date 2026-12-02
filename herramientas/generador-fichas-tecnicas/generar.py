"""Genera fichas técnicas imprimibles desde un catálogo con fuentes por variante."""
import argparse
import json
import os
import shutil
import subprocess
import tempfile
from html import escape
from pathlib import Path


def texto(valor, campo):
    if not isinstance(valor, str) or not valor.strip():
        raise ValueError(f"{campo} debe tener texto.")
    return valor.strip()


def objeto(valor, campo):
    if not isinstance(valor, dict):
        raise ValueError(f"{campo} debe ser un objeto.")
    return valor


def lista(valor, campo):
    if not isinstance(valor, list) or not valor:
        raise ValueError(f"{campo} debe ser una lista con al menos un elemento.")
    return valor


def sin_duplicados(pares):
    resultado = {}
    for clave, valor in pares:
        if clave in resultado:
            raise ValueError(f"Clave repetida en el JSON: {clave}.")
        resultado[clave] = valor
    return resultado


def validar(datos):
    objeto(datos, "catálogo")
    fuentes = {}
    for registro in lista(datos.get("fuentes"), "fuentes"):
        fuente = objeto(registro, "fuente")
        identificador = texto(fuente.get("id"), "id de la fuente")
        if identificador in fuentes:
            raise ValueError(f"Fuente repetida: {identificador}.")
        fuentes[identificador] = {k: texto(fuente.get(k), k) for k in ("documento", "revision", "referencia")}

    productos = []
    skus = set()
    for registro in lista(datos.get("productos"), "productos"):
        grupo = objeto(registro, "producto")
        nombre = texto(grupo.get("nombre"), "nombre del producto")
        familia = texto(grupo.get("familia"), "familia")
        requeridos = [texto(c, "campo obligatorio") for c in lista(grupo.get("campos_obligatorios"), "campos_obligatorios")]
        if len(set(requeridos)) != len(requeridos):
            raise ValueError(f"{nombre}: hay campos obligatorios repetidos.")
        variantes = []
        for registro_variante in lista(grupo.get("variantes"), "variantes"):
            variante = objeto(registro_variante, "variante")
            sku = texto(variante.get("sku"), "sku")
            if sku.casefold() in skus:
                raise ValueError(f"SKU repetido: {sku}.")
            skus.add(sku.casefold())
            fuente = texto(variante.get("fuente"), "fuente de la variante")
            if fuente not in fuentes:
                raise ValueError(f"{sku}: no existe la fuente {fuente}.")
            ubicacion = texto(variante.get("ubicacion"), "ubicación en la fuente")
            valores = {}
            for etiqueta, valor in objeto(variante.get("valores"), "valores").items():
                campo = texto(etiqueta, "nombre del atributo")
                if campo in valores:
                    raise ValueError(f"{sku}: atributo repetido: {campo}.")
                valores[campo] = None if valor is None else texto(valor, campo)
            falta = [campo for campo in requeridos if not valores.get(campo)]
            variantes.append(dict(sku=sku, fuente=fuente, ubicacion=ubicacion, valores=valores, falta=falta))
        productos.append(dict(nombre=nombre, familia=familia, campos=requeridos, variantes=variantes))
    return fuentes, productos


ESTILO = """
@page {size:A4; margin:16mm}
* {box-sizing:border-box}
body {color:#21332c; background:#edf2ee; font:15px/1.5 system-ui,sans-serif; margin:0}
article {background:#fff; margin:24px auto; max-width:840px; padding:40px; border-top:6px solid #21503e}
h1 {margin:4px 0 16px; font-size:2rem; line-height:1.15}
h2 {margin-top:1.6em; font-size:1.2rem}
h3 {margin:1.4em 0 .3em; font-size:1.05rem; break-after:avoid}
p {margin:.45em 0}.estado {font-weight:700; color:#784917}
table {width:100%; border-collapse:collapse; margin-bottom:8px}
th,td {text-align:left; vertical-align:top; padding:6px 9px; border-bottom:1px solid #d4ded7; overflow-wrap:anywhere}
th {width:38%; background:#f2f6f2} tr {break-inside:avoid}
.ref {color:#42594f; font-size:.9em; overflow-wrap:anywhere}
@media print {body {color:#111; background:white} article {margin:0; padding:0; max-width:none; border:0}
article + article {break-before:page}}
"""


def generar_html(fuentes, productos):
    bloques = []
    for producto in productos:
        secciones = []
        for variante in producto["variantes"]:
            valores = variante["valores"]
            campos = dict.fromkeys(producto["campos"] + list(valores))
            filas = "".join(f"<tr><th>{escape(campo)}</th><td>{escape(valores.get(campo) or 'Sin documentar')}</td></tr>" for campo in campos)
            fuente = fuentes[variante["fuente"]]
            faltantes = ", ".join(variante["falta"]) or "Ninguno"
            referencia = f'{fuente["documento"]} · revisión {fuente["revision"]} · {fuente["referencia"]} · {variante["ubicacion"]}'
            secciones.append(f'<section><h3>SKU {escape(variante["sku"])}</h3><table><tbody>{filas}</tbody></table>'
                             f'<p class="ref">Campos obligatorios pendientes: {escape(faltantes)}</p>'
                             f'<p class="ref">Fuente: {escape(referencia)}</p></section>')
        bloques.append(f'<article><p>{escape(producto["familia"])}</p><h1>{escape(producto["nombre"])}</h1>'
                       '<p class="estado">BORRADOR · Revisión técnica pendiente</p><h2>Especificaciones por variante</h2>'
                       + "".join(secciones) + "</article>")
    return ('<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>Fichas técnicas</title><style>{ESTILO}</style></head><body>' + "".join(bloques) + "</body></html>\n")


def navegador():
    indicado = os.environ.get("NAVEGADOR_PDF")
    if indicado:
        ruta = shutil.which(indicado)
        if ruta:
            return ruta
        raise ValueError("NAVEGADOR_PDF debe apuntar al ejecutable de Chrome, Chromium o Edge.")
    for nombre in ("google-chrome", "chromium", "chromium-browser", "microsoft-edge", "chrome", "msedge"):
        ruta = shutil.which(nombre)
        if ruta:
            return ruta
    carpetas = [os.environ.get(k) for k in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA")]
    candidatos = [Path(p) / sub for p in carpetas if p for sub in
                  ("Google/Chrome/Application/chrome.exe", "Microsoft/Edge/Application/msedge.exe")]
    candidatos += [Path("/Applications") / f"{app}.app/Contents/MacOS/{app}" for app in ("Google Chrome", "Microsoft Edge", "Chromium")]
    for ruta in candidatos:
        if ruta.is_file():
            return str(ruta)
    raise ValueError("Para --pdf instala Chrome, Chromium o Edge, o configura NAVEGADOR_PDF.")


def escribir(catalogo, destino, pdf):
    datos = json.loads(catalogo.read_text(encoding="utf-8-sig"), object_pairs_hook=sin_duplicados)
    fuentes, productos = validar(datos)
    contenido = generar_html(fuentes, productos)
    motor = navegador() if pdf else None
    # Una carpeta por ejecución evita mezclar catálogos o reemplazar una entrega.
    destino.parent.mkdir(parents=True, exist_ok=True)
    if destino.exists():
        raise ValueError(f"Ya existe {destino}. Elige una carpeta de salida nueva.")
    with tempfile.TemporaryDirectory(dir=destino.parent) as provisional:
        salida = Path(provisional) / "fichas"
        salida.mkdir()
        html = salida / "fichas.html"
        html.write_text(contenido, encoding="utf-8")
        if motor:
            archivo = salida / "fichas.pdf"
            perfil = Path(provisional) / "perfil"
            subprocess.run([motor, "--headless", "--disable-gpu", "--disable-extensions", "--disable-background-networking",
                            "--no-first-run", "--no-pdf-header-footer", f"--user-data-dir={perfil.resolve()}",
                            f"--print-to-pdf={archivo.resolve()}", html.resolve().as_uri()],
                           timeout=45, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
            if not archivo.is_file() or not archivo.read_bytes().startswith(b"%PDF-"):
                raise ValueError("El navegador no produjo un PDF válido.")
        salida.rename(destino)
    print(f"{len(productos)} ficha(s), {sum(len(p['variantes']) for p in productos)} variante(s). Salida: {destino}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("catalogo", type=Path)
    parser.add_argument("--salida", required=True, type=Path, help="Carpeta nueva para los documentos")
    parser.add_argument("--pdf", action="store_true", help="Imprimir además con Chrome, Chromium o Edge instalado")
    args = parser.parse_args()
    try:
        escribir(args.catalogo, args.salida, args.pdf)
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        parser.exit(1, f"Error: {error}\n")


if __name__ == "__main__":
    main()
