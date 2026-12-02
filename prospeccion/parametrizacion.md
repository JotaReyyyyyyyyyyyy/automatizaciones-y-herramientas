# Ficha de levantamiento y configuración

Completar una copia privada por implementación. Los secretos se cargan en el gestor de credenciales de la organización.

| Tema de entrevista | Dato que debe aportar la organización | Dónde aplicarlo |
| --- | --- | --- |
| Servicio | ¿Qué resuelve y qué encargo concreto interesa captar? | Pregunta de contacto, señales y líneas de servicio |
| Cliente ideal | Rubro, tamaño, región, cargo y condiciones mínimas | Reglas de calificación y exclusiones |
| Origen de los casos | ¿Qué registro publica las oportunidades? ¿Qué ID, fecha y enlace conserva entre versiones? | Entrada n8n o adaptación de la exportación |
| Señales | Palabras, eventos recientes, pruebas aceptables y motivos suficientes de descarte | Archivos de reglas y perfil |
| Revisión | Quién puede aprobar, rechazar o levantar observaciones | El operador entrega las decisiones por ID o dominio |
| Contacto | ¿El buzón está disponible sólo para redacción local o tiene una integración aprobada? | EML manual o exportación privada de borradores |
| Seguimiento | Qué acredita un envío, quién registra bajas y respuestas, días corridos o hábiles | Eventos y plazo por proyecto |
| Volumen e informe | Lote esperado, corte, destinatario interno e indicadores que utilizará | Frecuencia y lectura operativa del informe |
| Accesos | Responsable de cada plataforma, rol e instrucciones para obtener autorización | Configuración privada tras instalar; evitar secretos en esta ficha |
| Aceptación | Acordar casos de prueba y persona que valida cada resultado | Registrar resultados y diferencias antes de pasar a datos reales |

## Parámetros de instalación

| Decisión | Configuración |
| --- | --- |
| Modalidad sin lectura del correo | El operador abre el EML y registra el evento. Puede transformar avisos de Make mediante el ejemplo de eventos del radar. |
| Modalidad con buzón conectado | Un adaptador autorizado debería leer sólo los estados acordados, preservar un ID estable y traducirlos al contrato de eventos. La bandeja pública trabaja con esas entradas y deja el envío en manos de la persona. |
| Lote externo | Definir formato, zona horaria, mapeo de campos, límite de tamaño y procedimiento de reintento. Revisar los enlaces de evidencia en su fuente. |
| Comparación de resultados | Comprobar que dos entradas repetidas no crean dos oportunidades, que una baja impide preparar material posterior y que una señal sin respaldo queda fuera. |
| Recuperación | Definir copia de seguridad de SQLite o del registro de eventos, directorio de salidas, permisos y responsable de restauración. |
