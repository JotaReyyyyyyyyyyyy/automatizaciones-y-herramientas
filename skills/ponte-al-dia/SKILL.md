---
name: ponte-al-dia
description: Levantar el estado de un curso o tema desde material local, evaluaciones, transcripciones y avances previos antes de preparar un plan, repaso o simulacro.
---

# Ponte al día

Ubica la carpeta del curso que indique el usuario. Confirma las exclusiones de alcance a partir del encargo y lleva las comparaciones a una carpeta de trabajo.

## Reunir fuentes

1. Revisa primero el índice, los avances y las decisiones que el usuario haya incluido.
2. Usa [inventario.py](scripts/inventario.py) para listar el material y detectar posibles duplicados. La lista informa coincidencia de contenido y conserva los originales.

   ~~~sh
   python path/to/inventario.py "/ruta/al/curso" --excluir Controles
   ~~~

   Para extraer texto de PDF, instala pypdf y agrega --texto "/ruta/de/trabajo/material". Si una página es una imagen, revísala con el método disponible para leer esa página.
3. Prioriza evaluaciones reales y pautas para entender el formato. Contrasta fechas con el calendario y los avisos disponibles. Usa transcripciones para aclarar énfasis. Consulta guías y láminas para delimitar materia y variantes.
4. Si el usuario aporta una exportación, usa [buscar_contexto.py](scripts/buscar_contexto.py) con archivos de texto o JSONL seleccionados. Los términos pueden ser el nombre, código y unidades del curso.

   ~~~sh
   python path/to/buscar_contexto.py --archivo "/ruta/de/trabajo/notas.md" --termino "Control de inventario"
   ~~~

## Entregar

- Materia y exclusiones, agrupadas por tema.
- Formato observado de la evaluación, fecha y fuente de los datos.
- Qué material y avance ya existe.
- Qué dato falta confirmar o qué fuente resultó inaccesible.

Si el encargo incluye estudiar, planificar o crear material, continúa desde ese diagnóstico. Conserva la distinción entre el formato confirmado, los supuestos y los ejercicios generados.
