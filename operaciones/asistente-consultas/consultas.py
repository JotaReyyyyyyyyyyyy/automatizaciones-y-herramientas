"""Consulta una base aprobada y deriva las preguntas con evidencia insuficiente."""
import argparse
import json
import re
import unicodedata
from pathlib import Path

PALABRAS_COMUNES = frozenset(
    "a al algo como cual cuando de del donde el en es esta estan hay la las lo los me "
    "mi para por puedo que se su sus tienen un una y".split()
)


def normalizar(texto):
    texto = unicodedata.normalize("NFKD", texto.casefold())
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    return set(re.findall(r"[a-z0-9]+", texto)) - PALABRAS_COMUNES


def cargar(ruta):
    datos = json.loads(Path(ruta).read_text(encoding="utf-8-sig"))
    if not isinstance(datos, dict) or not isinstance(datos.get("derivacion"), str) or not datos["derivacion"].strip():
        raise ValueError("Especifica un mensaje de derivación.")
    if not isinstance(datos.get("entradas"), list) or not datos["entradas"]:
        raise ValueError("Se requiere al menos una entrada.")
    ids = set()
    for entrada in datos["entradas"]:
        if not isinstance(entrada, dict) or not all(
            isinstance(entrada.get(k), str) and entrada[k].strip()
            for k in ("id", "respuesta", "fuente")
        ):
            raise ValueError("Cada entrada requiere id, respuesta y fuente.")
        if entrada["id"] in ids:
            raise ValueError("Los identificadores deben ser únicos.")
        ids.add(entrada["id"])
        patrones = entrada.get("ejemplos")
        if not isinstance(patrones, list) or not patrones or not all(
            isinstance(e, str) and normalizar(e) for e in patrones
        ):
            raise ValueError("Cada entrada necesita ejemplos de preguntas reconocibles.")
    return datos


def responder(datos, pregunta):
    consulta = normalizar(pregunta)
    resultado = []
    for entrada in datos["entradas"]:
        puntaje = 0
        for ejemplo in entrada["ejemplos"]:
            patron = normalizar(ejemplo)
            if consulta:
                # Jaccard penaliza conceptos nuevos en preguntas compuestas.
                puntaje = max(puntaje, len(patron & consulta) / len(patron | consulta))
        resultado.append((puntaje, entrada))
    resultado.sort(key=lambda fila: fila[0], reverse=True)
    mejor, entrada = resultado[0]
    diferencia = mejor - (resultado[1][0] if len(resultado) > 1 else 0)
    if mejor >= 0.55 and diferencia >= 0.18:
        return {"accion": "responder", "id": entrada["id"], "respuesta": entrada["respuesta"],
                "fuente": entrada["fuente"]}
    return {"accion": "derivar", "respuesta": datos["derivacion"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pregunta")
    parser.add_argument("--base", type=Path, default=Path(__file__).with_name("base-ejemplo.json"))
    args = parser.parse_args()
    try:
        resultado = responder(cargar(args.base), args.pregunta)
        print(json.dumps(resultado, ensure_ascii=False, indent=2))
    except (ValueError, OSError) as error:
        parser.exit(2, f"{error}\n")


if __name__ == "__main__":
    main()
