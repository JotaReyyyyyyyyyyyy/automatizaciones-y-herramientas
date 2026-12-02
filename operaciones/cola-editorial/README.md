# Cola editorial con aprobación humana

Permite importar piezas, revisar una versión concreta y generar un archivo JSON que otro proceso puede consumir por canal. Requiere Python 3.10 o posterior. SQLite conserva el estado y las decisiones entre ejecuciones.

## Demo local

Desde esta carpeta, con una base nueva, ejecuta:

```sh
python cola.py --db demo.sqlite importar ejemplo.json
python cola.py --db demo.sqlite listar
python cola.py --db demo.sqlite decidir pieza-feria 1 aprobada editora-demo
python cola.py --db demo.sqlite exportar --hasta 2030-05-19T23:59:59-04:00
```

El resultado incluye dos salidas, boletín y mural, para la pieza aprobada. La segunda pieza sigue en revisión. Puedes guardar el JSON con la redirección de tu terminal. Reimportar un cambio en el texto, los canales, el título o el horario incrementa la versión y requiere una aprobación nueva. Reimportar contenido idéntico conserva la decisión. Cada salida tiene una clave estable por pieza, versión y canal para que el consumidor pueda deduplicar reintentos. El horario debe llevar zona horaria.

## Integración opcional con n8n

Importa `preparar-cola.n8n.json` y llama al subflujo desde otro workflow mediante **Execute Sub-workflow**, con un elemento JSON que contenga el resultado de `exportar`. Devuelve un elemento por salida aprobada, elimina claves repetidas dentro del lote y rechaza registros incompletos. El proceso receptor decide qué hacer con ellos. La CLI y el subflujo funcionan sin cuentas de redes sociales. El nombre del revisor es una etiqueta de auditoría local. La carpeta de la base debe estar bajo el control de quienes revisan.

Ejecuta `python -m unittest -v` para comprobar las reglas con una base temporal.
