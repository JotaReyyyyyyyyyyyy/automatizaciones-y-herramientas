# Análisis de encuestas

Resume una validación comercial con dos grupos, por ejemplo dos presentaciones del mismo producto. Informa cantidad de respuestas, primera impresión, disposición a pagar y recomendación por variante.

~~~sh
python analizar.py ejemplo.csv
~~~

Duplica ejemplo.csv para ingresar tus respuestas anónimas. Usa primera impresión de 0 a 100 y recomendación de 0 a 10. Registra la disposición a pagar en una misma moneda, con punto si escribes decimales. Cada combinación de persona y variante debe aparecer una vez. El resumen es descriptivo, conserva los tamaños de muestra al comparar variantes.
