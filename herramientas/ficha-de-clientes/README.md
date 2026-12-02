# Ficha de clientes

Un formulario de terminal y un receptor de JSON para reunir los antecedentes de un negocio, el servicio solicitado y su autorización. El resultado queda en una carpeta por negocio, con una versión por cada cambio de datos o materiales. Funciona en tu equipo con Node.js 20 o posterior.

## Probar con el negocio ficticio

Desde esta carpeta:

```sh
node recibir.js --entrada ejemplo/ficha.json --salida salida-demo
```

En la carpeta que imprime el comando encontrarás `ficha.json`, `resumen.txt` y `materiales/guia.txt`. Si repites la demo con los mismos datos y archivos, recuperas la misma carpeta. Puedes abrir el resumen con cualquier editor.

## Registrar un negocio

```sh
node recibir.js --formulario --salida registros
```

El formulario pregunta por el negocio, oferta, responsable, canal profesional, horarios, objetivo, servicios, estilo, materiales y autorización. Usa el mismo código de negocio en futuras revisiones. El registro requiere identificar quién autorizó el uso de la información y con qué alcance. Usa sólo canales profesionales acordados para el encargo.

También puedes llenar una copia de [la ficha JSON](ejemplo/ficha.json) y pasarla por `--entrada`. Los materiales se buscan junto al JSON o en la carpeta indicada con `--materiales`. En el formulario interactivo se buscan en la carpeta actual salvo que especifiques otra. La lista admite hasta once archivos locales de hasta 8 MiB cada uno, en PNG, JPEG, PDF o texto UTF-8. Usa nombres simples de archivos. Una autorización ausente o un material inválido detiene el registro antes de crear la carpeta del negocio.

Las salidas contienen datos del negocio. Selecciona un directorio de uso privado, fuera de cualquier repositorio compartido.

## Opción de Google Sheets

1. Crea una hoja propia y abre **Extensiones → Apps Script**. Copia el contenido de [motor.js](motor.js) en `Motor.gs` y el de [Menu.gs](apps-script/Menu.gs) en otro archivo del proyecto. Usa el entorno V8.
2. Crea una carpeta privada en tu Drive. Agrega una propiedad de script llamada `CARPETA_FICHAS` y guarda allí el ID de esa carpeta. Guarda el proyecto y recarga la hoja.
3. Pega el JSON completo de una ficha en una sola celda de texto. Selecciónala y elige **Fichas → Registrar JSON de la celda**. Google solicitará acceso a la hoja y Drive al ejecutar la opción por primera vez.
4. Revisa el JSON y el resumen en Drive. Esta integración registra los nombres de los materiales como referencias. Para copiar también los archivos físicos usa la CLI local.

El menú es una acción manual dentro de tu propia hoja. El ejemplo y el formulario de terminal funcionan sin Google.
