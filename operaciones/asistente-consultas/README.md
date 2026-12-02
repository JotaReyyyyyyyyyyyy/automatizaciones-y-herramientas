# Asistente local de consultas frecuentes

Útil para orientar a visitantes con respuestas redactadas y aprobadas por una organización. Cada respuesta muestra su referencia interna. Si falta un tema o compiten dos respuestas, la consulta se deriva al contacto definido en la base. El ejemplo usa una organización ficticia y no necesita web, modelo de lenguaje, cuentas ni claves.

## Uso

Requiere Python 3.10 o posterior. Desde esta carpeta:

```sh
python consultas.py "¿Cuál es el horario?"
python consultas.py "¿Cuál es el precio de restaurar un libro?"
python consultas.py --base base-ejemplo.json "¿Hacen encuadernación?"
python -m unittest -v
```

La primera y tercera consulta devuelven una respuesta con fuente. La segunda devuelve la derivación. Para adaptar la herramienta, copia el JSON, reemplaza el mensaje de derivación y agrega entradas con `id`, `ejemplos`, `respuesta` y `fuente`. Cada fuente debe respaldar el texto completo. Puedes conectar la función `responder` a una interfaz propia.

El método compara palabras normalizadas mediante el índice de Jaccard y exige distancia sobre la segunda coincidencia. Funciona con formulaciones parecidas a las expresiones de ejemplo. Agrega sinónimos como ejemplos adicionales y revisa preguntas ambiguas antes de ponerlo a disposición de terceros. El programa devuelve texto y referencia. No ejecuta órdenes ni registra conversaciones.
