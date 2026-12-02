# Skills

| Skill | Uso |
| --- | --- |
| [Checkpoint](checkpoint-portable/SKILL.md) | Guardar el punto de trabajo y comprobar cambios antes de seguir. |
| [Ponte al día](ponte-al-dia/SKILL.md) | Inventariar el material de un curso y recuperar contexto desde archivos seleccionados. |

Para usar una skill, coloca su carpeta completa en el directorio de skills de tu asistente. Conserva los scripts y referencias junto a SKILL.md.

- En Codex, invoca $checkpoint-portable o $ponte-al-dia.
- En Claude Code, invoca /checkpoint-portable o /ponte-al-dia.

Las dos incluyen scripts que también se pueden ejecutar directamente con Python 3.11. La extracción de texto de PDFs requiere pypdf. Corre primero sobre un curso de ejemplo o un repositorio de prueba.
