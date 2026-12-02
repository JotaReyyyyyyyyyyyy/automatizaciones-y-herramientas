# Validación económica de un producto de comercio electrónico

Compara el precio final con una oferta equivalente y modela costo por entrega, rechazos, margen y necesidad de caja para pedidos simultáneos. Usa una ficha de escenario JSON, funciona localmente y no requiere acceso a tiendas.

## Demo

Requiere Python 3.10 o posterior. Desde esta carpeta:

```sh
python evaluar.py ejemplo.json
python -m unittest -v
```

Para el kit ficticio, el comprador paga 24000 UM, el costo por entrega es 14420 y el resultado por entrega es 9580. Con un rechazo del 10 %, el resultado esperado por intento es 7852. Se requieren 65000 unidades de caja para cinco pedidos y hay un faltante de 5000. El comprador paga 500 más que en la oferta comparable. Al reemplazar un dato por `null` el programa enumera los insumos pendientes.

## Preparar un escenario

Usa una sola moneda, destino y unidad de venta. Registra las fuentes y fechas de los supuestos en los campos de origen.

| Entradas | Definición |
|---|---|
| `precio_producto`, `despacho_cobrado` | Precio y despacho que paga el comprador. Su suma es el total que se compara. |
| `producto_puesto`, `despacho_ida`, `empaque` | Costo de adquisición del producto ya disponible para despachar, flete de salida y embalaje. |
| `comision_fija`, `comision_pct` | Comisión por entrega sobre el total cobrado. Ingresa porcentajes de 0 a 100. |
| `tributos_netos_entrega` | Costo tributario por entrega informado por el operador, neto de créditos acreditados y sin duplicar costos ya ingresados. |
| `adquisicion`, `fijo_asignado` | Captación de un pedido y parte de los gastos fijos asignada por intento. |
| `rechazo_pct`, `despacho_retorno`, `merma_rechazo`, `cargo_rechazo` | Probabilidad de rechazo, flete inverso, costo del producto perdido y cargos específicos de una operación rechazada. |
| `anticipado_por_pedido`, `pedidos_simultaneos`, `caja_disponible` | Dinero que debes adelantar antes de la liquidación por pedido, concurrencia y fondos disponibles. Cotiza este anticipo por separado para reflejar condiciones de pago reales. |
| `precio_final_comparable`, `motivo_compra` | Total de una oferta equivalente puesta en el mismo destino y razón concreta para elegir la tuya. |

Un rechazo no genera ingresos. Absorbe flete de ida, embalaje, captación, fijo asignado y los tres costos específicos del rechazo. El resultado esperado pondera entregas y rechazos por su probabilidad. Modela escenarios separados si cambian el destino, el anticipo o las políticas de devoluciones. Las fuentes se declaran manualmente. La herramienta calcula a partir de esos datos y no certifica una cotización ni demanda real.
