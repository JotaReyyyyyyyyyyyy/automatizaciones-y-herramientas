# Generador de fichas técnicas

Convierte un catálogo JSON en fichas imprimibles agrupadas por producto. Cada variante conserva sus propias unidades, SKU y referencia a la sección del documento original. Una ficha con campos pendientes indica cuáles faltan. Todas se emiten como **BORRADOR** para revisión humana.

## Probar el ejemplo

Desde esta carpeta, con Python 3.9 o posterior:

```sh
python generar.py ejemplo/catalogo.json --salida salida-demo
```

Abre `salida-demo/fichas.html` en el navegador. El ejemplo reúne dos tamaños de una bandeja en la misma ficha. La carga nominal del segundo aparece como «Sin documentar». Puedes contrastar los valores en [el documento de ensayo](ejemplo/fuente.md).

Para producir el PDF directamente, indica una carpeta nueva y usa Chrome, Chromium o Edge instalado:

```sh
python generar.py ejemplo/catalogo.json --salida salida-pdf --pdf
```

Si el navegador está en una ubicación personalizada, define la variable de entorno `NAVEGADOR_PDF` con la ruta del ejecutable. También puedes imprimir el HTML desde el navegador. Cada familia de variantes empieza en una página nueva al imprimir.

## Preparar un catálogo

1. Registra cada fuente en `fuentes` con un identificador único, título, revisión y referencia legible (nombre de archivo o referencia documental). El programa imprime la referencia como texto. La persona que revisa debe contar con los documentos originales.
2. Agrega un elemento a `productos` por cada ficha. Define el nombre, la familia y los campos obligatorios que deben revisarse. Agrupa en una ficha sólo variantes comparables.
3. Registra cada variante con un SKU único en todo el catálogo, el identificador de su fuente, la ubicación de la evidencia y un mapa de atributos a valores. Escribe unidades junto al valor, por ejemplo `"450 mm"`. Omite un valor o usa `null` cuando falte respaldo.
4. Genera en una carpeta nueva. Los SKU duplicados, referencias desconocidas y estructuras inválidas detienen el proceso. Las ejecuciones conservan las carpetas anteriores.

La entrada de esta versión es la transcripción estructurada del documento de referencia. El ejemplo incluye el JSON y la fuente para que puedas seguir la trazabilidad sin cuentas, servicios externos ni datos de terceros.
