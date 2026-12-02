# Control de finanzas y compras

Registra compras pagadas, ingresos y asignaciones de presupuesto desde un CSV. Permite detectar importaciones repetidas, calcular cuánto queda por categoría y estimar el bruto de una boleta a partir del líquido y una tasa elegida.

## Demo

Requiere Python 3.10 o posterior. Desde esta carpeta:

```sh
python finanzas.py --db demo.sqlite importar ejemplo.csv
python finanzas.py --db demo.sqlite resumen 2030-06-01 2030-06-30
python finanzas.py boleta --liquido 90000 --tasa 10
python -m unittest -v
```

La primera importación registra cuatro movimientos únicos y reconoce una fila repetida. La variación de caja es 104000 unidades. El disponible para materiales es 134000. La boleta del ejemplo estima 100000 brutos y 10000 retenidos con una tasa ilustrativa del 10 %. Introduce la tasa aplicable a tu situación. La estimación no genera un documento tributario ni registra un pago.

## Formato y conciliación

El CSV es UTF-8 con encabezado `id,fecha,tipo,categoria,concepto,monto`. El identificador debe mantenerse entre exportaciones y ser único dentro de la base. Si importas de varias fuentes, normaliza eventos coincidentes al mismo ID y separa los ID independientes por origen. Dos compras de igual monto pueden ser operaciones distintas. Si un ID existente trae datos diferentes, el lote se revierte completo para que se pueda revisar sin perder la historia.

Usa fechas ISO y montos positivos enteros en una sola moneda por base. `presupuesto` asigna dinero a una categoría, `ingreso` suma caja y `compra` descuenta tanto caja como presupuesto. `traspaso` conserva evidencia de movimiento entre cuentas propias y tiene efecto cero en el consolidado. Selecciona un período que contenga las asignaciones que quieres comparar con las compras. La variación de caja abarca sólo los ingresos y pagos del período. El programa no infiere el saldo bancario inicial.
