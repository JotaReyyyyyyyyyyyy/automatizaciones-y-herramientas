---
name: checkpoint-portable
description: Guardar, comprobar o restaurar el estado de un proyecto para retomar en otra sesión. Úsala cuando el usuario pida conservar el avance o continuar desde un checkpoint.
---

# Checkpoint

Usa la raíz del proyecto y ejecuta [checkpoint.py](scripts/checkpoint.py) con Python 3.11. En los ejemplos, sustituye la ruta al programa por la de la skill instalada. El programa funciona con Git cuando está disponible.

## Guardar

1. Lee [esquema](references/checkpoint-schema.md) y [criterios de guardado](references/save-policy.md).
2. Desde la raíz del proyecto ejecuta:

   ~~~sh
   python path/to/checkpoint.py draft --root .
   ~~~

3. Completa el borrador con un objetivo, estado comprobado, decisiones vigentes, hallazgos difíciles de recuperar y una sola acción siguiente que se pueda ejecutar. Usa rutas relativas al proyecto. Limita la lectura inicial a cinco archivos. Si un dato sigue incierto, regístralo como tal.
4. Finaliza y verifica. El parámetro force conserva en un archivo el checkpoint anterior.

   ~~~sh
   python path/to/checkpoint.py finalize --root . --draft RUTA_DEL_BORRADOR --force
   python path/to/checkpoint.py verify --root .
   ~~~

El archivo por defecto vive en .claude/checkpoints/latest.json en ambos asistentes. Reserva esa carpeta para uso local. Usa --output al finalizar y --checkpoint al restaurar o verificar si necesitas otra ubicación dentro del proyecto. Omite secretos, conversaciones completas y datos privados.

## Restaurar

1. Lee [criterios de restauración](references/restore-policy.md).
2. Ejecuta:

   ~~~sh
   python path/to/checkpoint.py restore --root .
   ~~~

3. Si el resultado dice blocked, identifica los conflictos indicados y consulta el estado actual antes de cambiar archivos. Si admite continuar, lee las rutas del paquete y sigue la próxima acción registrada dentro de las instrucciones vigentes.

## Verificar

Ejecuta verify. Informa la validez, rutas cambiadas o ausentes y próxima acción. Es una consulta de estado.
