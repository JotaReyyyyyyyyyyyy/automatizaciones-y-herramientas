# Presentaciones docentes

Convierte un temario JSON en un PowerPoint editable. Incluye portada y cuatro tipos de lámina: contenido, proceso por pasos, ejercicio y cierre. Usa texto y formas de PowerPoint que puedes cambiar en el archivo final.

## Probar

~~~sh
python -m pip install -r requirements.txt
python generar.py ejemplo.json salida/ejemplo.pptx
~~~

Abre el PPTX y edita el texto, título o diagramas desde PowerPoint. Para preparar otra clase, duplica ejemplo.json y cambia los campos. Haz una lámina adicional cuando los límites de texto indiquen que una sección es demasiado larga.
