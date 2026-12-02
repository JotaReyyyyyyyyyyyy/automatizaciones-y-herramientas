# Bandeja B2B con aprobación y seguimiento

Para distribuir lotes de empresas entre quienes buscan contactos y quienes revisan el primer acercamiento. Cada caso conserva la señal comercial, la cita publicada y la fuente del correo. SQLite mantiene las exclusiones, los borradores y los eventos al cargar lotes sucesivos.

## Probar el ciclo

Desde esta carpeta, con Python 3.10 o posterior:

~~~sh
python bandeja.py --base ejemplo.sqlite --corte 2025-05-12
python bandeja.py --base ejemplo.sqlite --corte 2025-05-12 --ver bandeja
python bandeja.py --base ejemplo.sqlite --corte 2025-05-12 --ver borradores
~~~

De siete filas de entrada quedan cuatro empresas. Una se repite, otra no acredita el correo en la cita y otra queda bajo el puntaje mínimo. Hay dos aprobadas, una descartada y una pendiente. Quedan un borrador inicial y uno de seguimiento. El segundo corresponde a un envío manual registrado el 2 de mayo. El reporte distingue borradores disponibles de envíos registrados.

## Cargar un lote propio

1. Exporta un objeto JSON con `candidatos`, `decisiones` y `eventos`. Puedes omitir las listas vacías. Consulta `lote.json` para el formato. Usa `--entrada archivo.json` y, si cambias señales o umbrales, `--reglas archivo.json`.
2. Cada candidato conserva sitio, correo y página fuente. Debe coincidir el dominio del sitio, de la fuente y del correo, y la cita debe contener la dirección completa. La demo comprueba el texto proporcionado; el revisor valida la publicación original antes de decidir. La puntuación combina 45 puntos de evidencia con los pesos de señales configurados.
3. Carga decisiones por dominio con `aprobar` o `descartar`. El descarte bloquea nuevas preparaciones y suprime borradores de ese dominio. Para registrar actividad utiliza `enviado_manual`, `seguimiento_enviado_manual`, `respondido` o `baja`. Cada evento necesita una fecha. La respuesta y la baja cierran los borradores.
4. Usa la vista de borradores para trasladar el mensaje a tu editor de correo y revisarlo. El estado se actualiza cuando aportas un evento. El umbral del seguimiento usa días corridos. Una vez registrado el envío manual del seguimiento, el sistema deja de prepararlo.

Un lote se procesa en una transacción. Una clave repetida de empresa, correo, borrador o evento queda consolidada. Mantén los lotes en orden cronológico. El reporte refleja decisiones actuales y eventos hasta el corte. Para consultar sin volver a aplicar el lote inicial, pasa un JSON vacío `{}` mediante `--entrada`.

## Entrada n8n

Importa `flujo.n8n.json`. El disparador manual procesa el lote ficticio. Un flujo superior puede llamar al segundo disparador con una lista `candidatos`. El último nodo separa candidatos y motivos de omisión, comprueba que el correo esté en la evidencia y deduplica el lote. Guarda su objeto de salida como JSON para procesarlo con `--entrada`. El revisor añade las decisiones después de ver la bandeja. El flujo funciona sin conexión al correo ni claves de terceros.
