# Documentación de ComposeVerify

> **Estado:** vigente · **Última revisión:** 2026-12-03

Este es el índice de toda la documentación del proyecto. Cada tema tiene **una sola fuente
de verdad**: si necesitas cambiar un comportamiento, se cambia en el código y en el
documento que le corresponde, nunca en una copia.

## Empieza aquí

| Soy… | Lee |
|---|---|
| Persona que usa la herramienta | [`guia/instalacion.md`](guia/instalacion.md) → [`guia/uso-cli.md`](guia/uso-cli.md) |
| Persona que configura una ejecución | [`guia/configuracion.md`](guia/configuracion.md) → [`guia/reportes.md`](guia/reportes.md) |
| Persona con un resultado inesperado | [`guia/problemas.md`](guia/problemas.md) |
| Persona que mantiene el código | [`desarrollo/arquitectura.md`](desarrollo/arquitectura.md) → [`desarrollo/pruebas.md`](desarrollo/pruebas.md) |
| Persona que revisa el alcance | [`referencia/especificacion.md`](referencia/especificacion.md) |
| Persona que consulta por qué se decidió algo | [`DECISIONS.md`](DECISIONS.md) |

## Mapa completo

```text
docs/
├── README.md                  # este índice
├── SPIKE.md                   # verificación de herramientas externas (Schemathesis, Docker Compose)
├── DECISIONS.md               # decisiones de diseño D-01..D-09 y supuestos
├── guia/
│   ├── instalacion.md         # requisitos, instalación, comprobación del entorno
│   ├── uso-cli.md             # referencia completa de la CLI
│   ├── configuracion.md       # composeverify.toml, defaults y precedencia
│   ├── reportes.md            # salida de consola y archivos generados
│   └── problemas.md           # diagnóstico de veredictos y errores frecuentes
├── desarrollo/
│   ├── arquitectura.md        # capas, interfaces, flujo del orquestador, tabla de veredicto
│   ├── pruebas.md             # estrategia de pruebas, fixtures, limpieza y determinismo
│   └── plan-implementacion.md # hitos del proyecto y su estado real
└── referencia/
    └── especificacion.md      # especificación de desarrollo (congelada)
```

## Regla de fuentes

| Tema | Documento fuente | Nota |
|---|---|---|
| Qué es la herramienta y quickstart | [`../README.md`](../README.md) | Resumen; no duplica detalles |
| Referencia de la CLI | [`guia/uso-cli.md`](guia/uso-cli.md) | Extraída de `src/composeverify/cli.py` |
| Defaults y precedencia de configuración | [`guia/configuracion.md`](guia/configuracion.md) | Extraída de `src/composeverify/config.py` |
| Formato de los reportes | [`guia/reportes.md`](guia/reportes.md) | Extraída de `src/composeverify/reporting.py` |
| Requisitos y criterios de aceptación | [`referencia/especificacion.md`](referencia/especificacion.md) | Congelada; los cambios se registran en `DECISIONS.md` |
| Motivo de cada decisión | [`DECISIONS.md`](DECISIONS.md) | Una decisión por sección, con estado y fecha |
| Comandos y formatos verificados | [`SPIKE.md`](SPIKE.md) | Histórico: refleja las versiones comprobadas |
| Diseño interno | [`desarrollo/arquitectura.md`](desarrollo/arquitectura.md) | Extraída del código |
| Pruebas y fixtures | [`desarrollo/pruebas.md`](desarrollo/pruebas.md) | Extraída de `tests/` |

## Convenciones

- Todo el contenido está en **español**; los identificadores de código permanecen en inglés.
- Cada documento lleva una cabecera con su **estado** y la **fecha de última revisión**:
  - `vigente` — describe el comportamiento actual.
  - `congelado` — no se edita salvo decisión registrada en `DECISIONS.md`.
  - `histórico` — se conserva como registro de un estado pasado (Hito 0, plan de hitos).
- Los enlaces entre documentos son **relativos**, para que funcionen en GitHub y en el editor.
- Cuando una documentación y el código discrepen, **manda el código** y hay que corregir la
  documentación en la misma revisión.

## Documentos de referencia del proyecto

- [`../README.md`](../README.md) — instalación, uso, códigos de salida y limitaciones.
- [`referencia/especificacion.md`](referencia/especificacion.md) — requisitos, arquitectura y
  trazabilidad `RF` → componente → prueba.
