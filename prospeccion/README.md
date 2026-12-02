# Herramientas de prospección

| Proyecto | Cuándo usarlo | Resultado de la demo |
| --- | --- | --- |
| [Radar manual](radar-manual/) | Una persona revisa avisos y prepara el contacto desde su correo | Expedientes priorizados, borrador EML, vencimientos e informe |
| [Bandeja B2B](bandeja-b2b/) | El equipo necesita preservar decisiones entre lotes y evitar contactos repetidos | Bandeja SQLite, exclusiones, registro de actividad y borradores consultables |
| [Oportunidades técnicas](oportunidades-tecnicas/) | Una consultora necesita encontrar requisitos que coincidan con sus especialidades | Fichas de convocatorias con citas, fuentes, fechas y clasificación |

Cada carpeta se puede copiar por separado. Sus archivos de ejemplo usan organizaciones, contactos, extractos y dominios ficticios. Las demos funcionan con Python 3.10+ y su biblioteca estándar. Los archivos `flujo.n8n.json` se importan en n8n para recibir, normalizar y revisar lotes sin credenciales. Las fechas ilustran un corte histórico fijo para que los resultados sean reproducibles.

La [ficha de parametrización](parametrizacion.md) sirve para levantar la operación antes de adaptar cualquiera de los tres proyectos.
