# Radar manual de expedientes

Para equipos pequeños que ofrecen un servicio a partir de avisos publicados. El radar conserva el extracto y su enlace, asigna puntos a las señales recientes y genera un borrador de correo cuando el operador aprueba el expediente.

## Probar con datos ficticios

Desde esta carpeta, con Python 3.10 o posterior:

~~~sh
python radar.py --corte 2025-05-12 --salida salida
~~~

El resultado contiene cinco expedientes. En `salida/expedientes.csv` queda uno en cada estado: borrador manual, revisar seguimiento, pendiente de revisión, excluido y fuera de criterio. `salida/borradores/` contiene el EML que puedes abrir para revisar; `salida/informe.json` contiene el corte y los totales. Usa una carpeta de salida exclusiva. Al repetir la ejecución se actualiza el informe y se retiran sus borradores que dejaron de estar autorizados.

## Adaptar a los avisos de tu sector

- En `avisos.json`, ingresa un registro por expediente con ID estable, fecha ISO, título, organización, URL HTTPS y cita de la fuente. Puedes omitir el correo si el operador debe buscar el destinatario antes de usar el borrador.
- En `reglas.json`, define señales, vigencia en días corridos, puntaje mínimo, días hábiles antes del seguimiento y pregunta de contacto. El puntaje base es 30, cada señal agrega 25 y los primeros siete días agregan 15, hasta 100. Los días hábiles son lunes a viernes.
- En `decisiones.json` registra `aprobar`, `descartar` o `pendiente` junto al ID. En `eventos.json` conserva el registro cronológico de envíos manuales, respuestas y bajas. Una baja prevalece y una respuesta cierra el seguimiento.
- Los argumentos `--avisos`, `--reglas`, `--decisiones` y `--eventos` permiten usar archivos privados en otra carpeta. Alimenta la demo con los datos de cada corte. Las decisiones no tienen historial temporal propio.

## Importar en n8n

Importa `flujo.n8n.json` en el editor. Ejecuta el disparador manual para ver el cruce de IDs y la validación de fuente, fecha y evidencia. El segundo disparador recibe desde otro flujo un elemento con una propiedad `avisos` o un elemento por expediente. Guarda el objeto de salida del último nodo como JSON y pásalo mediante `--avisos`. La priorización y la generación de archivos se hacen con el comando de Python.

## Registrar un evento procedente de Make

El contrato mínimo es `{"id":"EXP-101","tipo":"respuesta","fecha":"2025-05-08"}`. Un escenario de tu equipo puede obtener el ID por una referencia estable, mapear la fecha a `AAAA-MM-DD` y añadir ese objeto al registro de eventos. Si no puede relacionar el evento con un expediente, debe dejarlo para revisión. Antes de conectar un buzón, comprueba con un evento ficticio que el radar cambia el estado a «Respondido». La demo incluye el ejemplo de datos y su tratamiento local; la conexión y la autorización de Make corresponden a cada instalación.
