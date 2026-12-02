"""Genera un PPTX editable a partir de un programa de clase."""
import argparse
import json
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt


NAVY = RGBColor.from_string("1E3040")
TEAL = RGBColor.from_string("176B72")
WHITE = RGBColor.from_string("FFFFFF")


def texto(valor, limite):
    if not isinstance(valor, str) or not valor.strip() or len(valor) > limite:
        raise ValueError(f"Escribe texto no vacío de hasta {limite} caracteres por campo.")
    return " ".join(valor.split())


def rotulo(slide, texto_rotulo, x, y, ancho, alto, puntos, color=NAVY, centrado=False):
    cuadro = slide.shapes.add_textbox(
        Inches(x), Inches(y), Inches(ancho), Inches(alto)
    )
    marco = cuadro.text_frame
    marco.word_wrap = True
    parrafo = marco.paragraphs[0]
    parrafo.text = texto_rotulo
    parrafo.font.size = Pt(puntos)
    parrafo.font.name = "Aptos"
    parrafo.font.color.rgb = color
    if centrado:
        parrafo.alignment = PP_ALIGN.CENTER
        marco.vertical_anchor = MSO_ANCHOR.MIDDLE


def bloques(slide, lineas):
    for indice, linea in enumerate(lineas):
        rotulo(slide, "• " + texto(linea, 117), 0.95, 2 + indice * 0.8, 11.3, 0.76, 24)


def proceso(slide, lineas):
    paso = 11.1 / len(lineas)
    for indice, linea in enumerate(lineas):
        x = 1 + paso * indice
        caja = slide.shapes.add_shape(
            MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(3), Inches(paso - 0.18), Inches(1.25)
        )
        caja.fill.solid()
        caja.fill.fore_color.rgb = TEAL
        caja.line.fill.background()
        rotulo(slide, texto(linea, 24), x, 3, paso - 0.18, 1.25, 20, WHITE, True)


def crear(programa):
    presentacion = Presentation()
    presentacion.slide_width = Inches(13.333)
    presentacion.slide_height = Inches(7.5)
    vacia = presentacion.slide_layouts[6]
    titulo = texto(programa["titulo"], 64)
    portada = presentacion.slides.add_slide(vacia)
    fondo = portada.background.fill
    fondo.solid()
    fondo.fore_color.rgb = NAVY
    rotulo(portada, titulo, 0.85, 2.0, 11.4, 2.15, 47, WHITE)
    rotulo(portada, texto(programa["subtitulo"], 89), 0.9, 4.25, 11.2, 0.95, 23, WHITE)

    for item in programa["laminas"]:
        slide = presentacion.slides.add_slide(vacia)
        rotulo(slide, texto(item["titulo"], 76), 0.85, 0.55, 11.8, 1.3, 34)
        tipo = item["tipo"]
        if tipo == "ejercicio":
            rotulo(slide, texto(item["enunciado"], 245), 1, 2.1, 11.2, 1.85, 24)
            rotulo(slide, texto(item["pregunta"], 215), 1, 4.35, 11.2, 1.85, 24, TEAL)
            continue

        if tipo not in {"contenido", "proceso", "cierre"}:
            raise ValueError(f"Tipo de lámina desconocido: {tipo}")
        lineas = item["lineas"]
        if not isinstance(lineas, list) or not 1 <= len(lineas) <= 5:
            raise ValueError("Cada lámina de lista debe tener de 1 a 5 líneas.")
        if tipo == "proceso":
            proceso(slide, lineas)
        else:
            bloques(slide, lineas)

    presentacion.core_properties.title = titulo
    presentacion.core_properties.author = ""
    presentacion.core_properties.last_modified_by = ""
    return presentacion


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("programa", type=Path)
    parser.add_argument("salida", type=Path)
    args = parser.parse_args()
    if args.salida.suffix.lower() != ".pptx" or args.salida.exists():
        parser.error("Indica un PPTX de salida nuevo.")
    try:
        presentacion = crear(json.loads(args.programa.read_text(encoding="utf-8-sig")))
        args.salida.parent.mkdir(parents=True, exist_ok=True)
        presentacion.save(args.salida)
    except (TypeError, KeyError, ValueError, OSError) as error:
        parser.error(str(error))
    print(f"{len(presentacion.slides)} láminas guardadas en {args.salida}")


if __name__ == "__main__":
    main()
