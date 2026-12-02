# Automatizaciones y herramientas

Proyectos base para organizar trabajo comercial, técnico y operativo. Cada carpeta incluye instrucciones, datos ficticios y el formato para ingresar tus propios datos.

## Prospección

| Proyecto | Qué resuelve | Herramientas |
| --- | --- | --- |
| [Radar manual](prospeccion/radar-manual/) | Prioriza expedientes, prepara borradores y registra respuestas. | Python, n8n, guía para Make |
| [Bandeja B2B](prospeccion/bandeja-b2b/) | Conserva evidencia, decisiones, exclusiones y borradores entre lotes. | SQLite, Python, n8n |
| [Oportunidades técnicas](prospeccion/oportunidades-tecnicas/) | Cruza requisitos de avisos públicos con un perfil de servicios. | Python, n8n |

La [ficha de parametrización](prospeccion/parametrizacion.md) sirve para adaptar los flujos a cada equipo.

## Herramientas de trabajo

| Proyecto | Qué resuelve |
| --- | --- |
| [Ficha de clientes](herramientas/ficha-de-clientes/) | Recibe antecedentes y materiales. Guarda un resumen y una ficha por negocio con Node.js o Apps Script. |
| [Generador de fichas técnicas](herramientas/generador-fichas-tecnicas/) | Agrupa variantes, cita fuentes y genera borradores imprimibles en HTML o PDF. |
| [Análisis de encuestas](herramientas/analisis-de-encuestas/) | Compara disposición a pagar, primera impresión y recomendación por variante. |
| [Costo por receta](herramientas/costo-por-receta/) | Calcula costo del lote, costo por porción y precio objetivo. |
| [Seguimiento de precios](herramientas/seguimiento-de-precios/) | Compara cotizaciones con despacho, historial y metas de precio. |
| [Presentaciones docentes](herramientas/presentaciones-docentes/) | Genera un PowerPoint editable a partir de un temario. |

## Operaciones

| Proyecto | Qué resuelve |
| --- | --- |
| [Cola editorial](operaciones/cola-editorial/) | Guarda versiones en SQLite y exporta a n8n las piezas aprobadas por canal. |
| [Asistente de consultas](operaciones/asistente-consultas/) | Busca respuestas con fuentes y deriva consultas sin cobertura. |
| [Finanzas y compras](operaciones/finanzas-compras/) | Importa movimientos a SQLite, evita duplicados y controla presupuestos. |
| [Validación comercial](operaciones/validacion-comercio/) | Compara precios finales y estima costo, rechazos, margen y caja. |

## Skills

| Skill | Uso |
| --- | --- |
| [Checkpoint portable](skills/checkpoint-portable/SKILL.md) | Guarda y verifica el estado de un proyecto para retomarlo. |
| [Ponte al día](skills/ponte-al-dia/SKILL.md) | Levanta material, evaluaciones y avances de un curso. |

Consulta las [instrucciones de uso de las skills](skills/).

## Primera prueba

Abre la carpeta del proyecto y ejecuta el ejemplo de su README. Python 3.11 cubre las demos de Python. La ficha de clientes usa Node.js 20 o posterior. Los README indican los requisitos adicionales para PDF, PowerPoint y las integraciones opcionales.

Las demos se ejecutan localmente. Los flujos de n8n se importan inactivos. Los borradores y las salidas editoriales pasan por revisión humana. Mantén los datos de trabajo, salidas y credenciales fuera del repositorio.
