# Evaluación de oportunidades técnicas

Para consultoras que necesitan decidir qué bases leer primero. Cada ficha conserva el organismo, el territorio, el plazo y los requisitos que coinciden con sus líneas de servicio. Cada coincidencia enlaza a la fuente y a la sección exacta que la respalda.

## Probar con una convocatoria ficticia

Desde esta carpeta, con Python 3.10 o posterior:

~~~sh
python evaluar.py --corte 2025-05-12 --salida salida
~~~

De los cinco avisos quedan uno preseleccionado, uno por revisar y tres fuera de criterio. `salida/prioridad.csv` permite ordenar el trabajo. `salida/fichas.json` conserva la evidencia por requisito y los motivos de exclusión. En la muestra del diagnóstico de canales figuran dos especialidades, con numerales separados.

## Conectar otra publicación

- `avisos.json` muestra el formato de entrada. Cada aviso requiere un ID estable, publicación, cierre, región, organismo, título, enlace y lista de extractos de las bases. Cada extracto identifica texto, URL y sección o página. Usa `--avisos archivo.json` para un lote local.
- Si el organismo publica JSON con ese mismo contrato, usa `--url` seguido de la dirección HTTPS de la exportación. Se acepta una lista o un objeto con la propiedad `avisos`. La lectura limita la respuesta a 2 MB y usa un tiempo de espera de 15 segundos. Si la fuente utiliza otro esquema, mapea los campos en n8n antes de procesar el archivo.
- En `perfil.json` define territorios, días disponibles para preparar oferta, servicios y vocabulario. Se comparan expresiones sin distinguir acentos o mayúsculas. El puntaje agrega 40 por especialidad respaldada y 15 si hay suficiente plazo, con tope de 100.
- Registra la decisión humana por ID en `decisiones.json`: `preseleccionar`, `descartar` o `pendiente`. En una cartera nueva, comienza con `{}`. Un aviso vencido, ajeno al territorio o sin requisito respaldado queda fuera de criterio. La lectura humana de las bases determina la admisibilidad y si corresponde preparar oferta.

## Revisar o integrar en n8n

Importa `flujo.n8n.json` y ejecuta el disparador manual. El último nodo entrega el número de avisos con extractos y un lote de avisos que conserva ID, fecha, organismo y enlaces. El disparador de subflujo admite un elemento por aviso o una lista en `avisos`. Guarda su objeto de salida y pásalo al evaluador con `--avisos`. La demo clasifica extractos suministrados: la obtención o lectura de PDFs y la integración con un portal específico requieren un adaptador para esa fuente.
