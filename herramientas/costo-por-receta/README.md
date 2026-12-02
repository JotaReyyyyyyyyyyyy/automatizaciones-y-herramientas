# Costo por receta

Calcula el costo del lote, el costo por porción vendible y el precio necesario para un margen objetivo. Usa la misma unidad para la cantidad comprada y la utilizada de cada ingrediente. Puedes elegir gramos, litros o unidades por fila.

## Probar

~~~sh
python receta.py ejemplo.json
~~~

El ejemplo incluye costos de materia prima, envases y mano de obra. Produce un costo de lote de 10.000 y un precio objetivo de 1.343 por porción con 10 unidades vendibles, comisión de 3,5 % y margen de 22 %. Todas las cifras usan la moneda de tu planilla.

## Configurar

Duplica ejemplo.json e ingresa tus rendimientos, precios pagados y extras. El cálculo aplica la comisión y el margen al importe de venta. Considera impuestos, despacho, devoluciones y otros costos en los campos que correspondan a tu operación. El resultado es un cálculo de costos, revisa la demanda por separado.
