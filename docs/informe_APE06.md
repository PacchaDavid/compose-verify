# Informe APE-06 — Software Engineering Models

## Portada

| Dato | Información |
|---|---|
| Asignatura | Software Engineering Models |
| Ciclo | 7 A |
| Unidad | 2 |
| Título | Desarrollo dirigido por modelos con SDD y asistencia de IA |
| Docente | Wilman Patricio Chamba Zaragocín |
| Estudiante | ______________________________________________ |
| Fecha | ______________________________________________ |

> Completar el nombre y la fecha antes de entregar.

## 1. Objetivo y funcionalidad elegida

El objetivo de esta práctica es documentar cómo se especificó, diseñó, implementó y validó una funcionalidad de software, y contrastar el trabajo realizado con el flujo de desarrollo dirigido por especificaciones (SDD) descrito en la guía.

La funcionalidad elegida es el flujo completo de **ComposeVerify**, una herramienta CLI en Python que recibe un archivo Docker Compose y una especificación OpenAPI, valida las entradas, despliega los servicios, realiza comprobaciones básicas y, si estas pasan, ejecuta pruebas funcionales derivadas de OpenAPI mediante Schemathesis. Finalmente emite un veredicto, códigos de salida y reportes, y limpia el entorno desplegado. El proyecto aún no está terminado.

## 2. Enfoque seguido

Redacté una especificación antes de comenzar a codificar. No seguí el flujo de una herramienta SDD como Kiro, OpenSpec o Spec Kit; el docente permitió realizar la práctica sin esa herramienta. Por tanto, este informe describe una **especificación previa y un desarrollo asistido por IA**, pero no afirma que se haya ejecutado un ciclo SDD con comandos, archivos o fases generados por alguna de esas herramientas.

La confirmación de que la especificación se escribió antes del código proviene de mi relato. El historial Git no permite demostrar el orden: el primer commit que contiene la especificación versionada, el código y las pruebas es `3d0ebec` (“Proyecto en funcionamiento”, 3 de diciembre de 2026, 08:13). El README aparece en `c392b2f` (08:12), y `a1b43cd` (10:36) reorganiza y amplía la documentación, incluyendo arquitectura, plan de implementación, estrategia de pruebas y decisiones. Por ello, esos documentos posteriores sirven como registro del proyecto, pero no prueban por sí solos que diseño y tareas existieran antes de programar. Los archivos iniciales de OpenSpec que el historial muestra como vacíos o de inicialización tampoco prueban que se utilizara esa herramienta.

La guía pide requisitos EARS. La especificación del repositorio (`docs/referencia/especificacion.md`) expresa requisitos en lenguaje natural y criterios verificables, algunos con forma “Dado/entonces”, pero no los presenta con la plantilla EARS. La tabla siguiente es una **conversión propuesta para este informe**, no una modificación de la especificación ni una afirmación de que esos textos fueran los requisitos originales.

| ID | Conversión EARS propuesta |
|---|---|
| RF-03 | **Cuando** una solicitud de verificación contiene entradas válidas, el sistema deberá desplegar el Compose en un proyecto aislado y esperar el resultado dentro del tiempo configurado. |
| RF-04 | **Mientras** el despliegue esté disponible, el sistema deberá comprobar el estado de los contenedores, los healthchecks y los puertos publicados. |
| RF-05 | **Cuando** las comprobaciones básicas pasen y la fase sea `full`, el sistema deberá ejecutar pruebas funcionales derivadas del OpenAPI y registrar sus resultados. |
| RF-07 | **El sistema deberá** asignar uno de los veredictos definidos en la tabla de decisión y devolver el código de salida correspondiente. |

## 3. Parte 1: entorno, principios y requisitos

### Entorno y fuentes consultadas

El repositorio documenta Python 3.11 o superior, Docker Compose y Schemathesis como dependencias relevantes. En esta revisión se confirmó Docker Compose `5.8.1` y que Docker estaba disponible; no se registró la versión exacta de Python ni se volvió a comprobar Schemathesis. La configuración de construcción de `pyproject.toml` ya tenía cambios locales antes de esta revisión y no se modificó como parte del informe.

Fuentes principales del repositorio: `docs/referencia/especificacion.md`, `docs/DECISIONS.md`, `docs/SPIKE.md`, `docs/desarrollo/arquitectura.md`, `docs/desarrollo/plan-implementacion.md`, `docs/desarrollo/pruebas.md`, el README y los módulos de `src/composeverify/`.

### Principios reflejados en la especificación y el código

- Separación modular entre CLI, configuración, dominio, orquestación, despliegue, comprobaciones, adaptador funcional, veredicto y reportes.
- Uso de modelos de dominio y puertos/adaptadores para aislar integraciones como Docker Compose y Schemathesis.
- Evaluación del veredicto mediante una función separada (`verdict.py`).
- Aislamiento del despliegue mediante un nombre de proyecto Compose único y limpieza al terminar.
- No modificar el Compose ni el código de la aplicación que se verifica.
- Las pruebas funcionales se ejecutan solamente si pasan las comprobaciones básicas y la fase seleccionada es `full`.

Estos principios son visibles en los documentos y el código; no se atribuyen a un archivo `constitution.md` o `steering.md`, que no está en el repositorio.

### Requisitos de la funcionalidad

La especificación define RF-01 a RF-12 y el requisito adicional RF-13. Para el flujo elegido, los requisitos centrales son recibir y validar entradas (RF-01, RF-02), desplegar Compose (RF-03), ejecutar checks básicos y funcionales (RF-04 a RF-06), emitir veredicto y reportes (RF-07, RF-08), limpiar recursos (RF-09), devolver códigos de salida (RF-10) y permitir la fase básica (RF-13). RF-11 trata la configuración; RF-12 requiere que el JSON cumpla un esquema.

### Captura sugerida — entorno e historial

No hay capturas en el repositorio. El marcador indica qué evidencia debe incorporarse; no representa una imagen existente.

![CAPTURA PENDIENTE: terminal con `docker compose version` y el historial de commits de la especificación](capturas/entorno-y-git.png)

Para prepararla, mostrar `docker compose version` y `git log --date=iso --format='%h %ad %s' --name-status`; conservar visibles las fechas y los nombres de los commits, sin presentar ese historial como prueba del orden real de redacción previo al commit.

## 4. Parte 2: diseño, tareas, implementación y pruebas

### Diseño y tareas

La arquitectura documentada divide el flujo entre la CLI y módulos de dominio e infraestructura. La secuencia de uso implementada es: validar entradas, desplegar servicios, realizar comprobaciones básicas, ejecutar Schemathesis cuando corresponde, evaluar el veredicto, generar reportes y limpiar el entorno.

`docs/desarrollo/plan-implementacion.md` organiza el trabajo en nueve hitos. El documento se incorporó con la reorganización de documentación posterior al commit que introdujo código y pruebas, y se describe como registro histórico; por tanto, se utiliza aquí para explicar la organización existente, no como prueba de una lista de tareas SDD previa a la implementación. No hay un `tasks.md` versionado.

### Trazabilidad requisito–tarea–código

| Requisito | Tarea o parte del flujo | Código principal | Evidencia disponible |
|---|---|---|---|
| RF-01, RF-02 | Recibir y validar Compose/OpenAPI | `cli.py`, `input_validation.py`, `infra/compose_cli.py` | Validaciones unitarias; los reportes incluyen rutas y hashes. |
| RF-03, RF-09 | Desplegar en proyecto aislado y limpiar | `deployment.py`, `orchestrator.py`, `infra/compose_cli.py` | Fixtures Docker y verificación de limpieza en integración. |
| RF-04 | Comprobar contenedores, healthchecks y puertos | `basic_checks.py`, `infra/compose_cli.py` | Pruebas unitarias e integración con fixtures. |
| RF-05, RF-06 | Ejecutar Schemathesis solo después de checks básicos aprobados | `functional/schemathesis_adapter.py`, `orchestrator.py` | Adaptador y lógica condicional implementados; ejecución funcional final pendiente de repetir. |
| RF-07 | Calcular veredicto y discrepancia | `verdict.py` | Pruebas unitarias incluidas entre las aprobadas en la ejecución inicial. |
| RF-08, RF-12 | Escribir reporte de texto y JSON | `reporting.py` | Generación presente; falta `report.schema.json` y su prueba. |
| RF-10 | Propagar código de salida según el veredicto | `cli.py`, `orchestrator.py`, `__main__.py` | Se corrigió el flujo durante esta revisión; la validación final está pendiente. |
| RF-11, RF-13 | Resolver opciones y permitir fase `basic` | `cli.py`, `config.py`, `orchestrator.py` | La prueba de fase básica pasó en la última ejecución completa de integración que terminó. |

### Escenario principal y pruebas

Los escenarios de integración previstos en `tests/integration/test_end_to_end.py` son:

| Fixture | Resultado esperado |
|---|---|
| `ok` | `APROBADA`, código `0` |
| `basic_fail` | `RECHAZADA_BASICA`, código `10` |
| `discrepancy`, fase `full` | `RECHAZADA_FUNCIONAL`, discrepancia detectada, código `20` |
| `discrepancy`, fase `basic` | `APROBADA`, código `0` |
| `bad_openapi` | `INCONCLUSA`, código `30` |

En la ejecución inicial de `PYTHONPATH=src pytest -q`, el resultado real fue **57 aprobadas y 5 fallidas**; las cinco fallas eran de integración. Docker estaba activo, por lo que ese resultado no se atribuyó a un daemon apagado. Tras corregir parcialmente el flujo, una ejecución focalizada terminó con **3 aprobadas y 2 fallidas**: las dos restantes eran los escenarios funcionales, que no resolvían la URL base. La salida real de `docker compose ps --format json` mostró que el puerto se informa como `PublishedPort`; además, el fixture `ok` publica más de un puerto, y la especificación indica que en ese caso se debe proporcionar una URL explícita.

Durante esta revisión se ajustaron el objeto devuelto por el orquestador, la propagación del código de salida del punto de entrada, la selección del runner de Compose usado por el despliegue, el código `10` de un despliegue rechazado y la lectura de `PublishedPort`. También se añadió una URL base explícita al helper de integración para sus fixtures. La ejecución de integración solicitada después de estos últimos cambios fue cancelada y no produjo un resultado; por tanto, **no se afirma que la suite pase ni que los cambios finales estén verificados**. No se modificó la especificación.

### Capturas sugeridas — implementación y pruebas

![CAPTURA PENDIENTE: terminal ejecutando el escenario funcional con resultado, código de salida y reporte JSON](capturas/escenario-principal.png)

Cuando se repita la validación, capturar el comando de `python -m composeverify verify` con las rutas Compose/OpenAPI, `--base-url http://127.0.0.1:3000` y `--output-dir`; mostrar la salida real y el veredicto. No sustituir el resultado por uno esperado.

![CAPTURA PENDIENTE: salida completa de las pruebas, incluidas las fallidas](capturas/pruebas-integracion.png)

La captura debe mostrar `PYTHONPATH=src pytest -q` y los contadores reales. Si se usa la prueba focalizada, mostrar también `PYTHONPATH=src pytest -q tests/integration/test_end_to_end.py`. No recortar fallos ni presentar una ejecución cancelada como exitosa.

## 5. Parte 3: coherencia entre requisitos y evidencia

| Requisito | Evidencia en el repositorio / ejecución | Estado observado |
|---|---|---|
| RF-01 | CLI, validación de entradas y hashes en el reporte. | Implementado en código; cubierto parcialmente por pruebas. |
| RF-02 | Validación YAML, configuración Compose y OpenAPI. | Implementado; `bad_openapi` pasó en la última ejecución focalizada que terminó. |
| RF-03 | Despliegue con nombre de proyecto único. | Implementado; escenarios de integración desplegaron servicios. |
| RF-04 | Checks de estado, healthcheck y puertos. | Implementado; `basic_fail` y fase básica pasaron en la última ejecución focalizada terminada. |
| RF-05 | Adaptador Schemathesis y ejecución funcional condicionada. | Código presente; validación completa tras los últimos cambios pendiente. |
| RF-06 | Fase funcional omitida cuando las básicas fallan. | Lógica presente; pruebas unitarias e integración disponibles. |
| RF-07 | Función de veredicto y códigos asociados. | Implementado; las pruebas unitarias iniciales aprobaron. |
| RF-08 | Reportes de texto y JSON. | Implementado; inicialmente la CLI reportaba una instancia vacía, defecto corregido pero sin revalidación final. |
| RF-09 | Limpieza en el flujo de orquestación e integración. | Implementado; pruebas de limpieza presentes. |
| RF-10 | Código de salida de CLI por veredicto. | Defecto de propagación corregido en `__main__.py` y `cli.py`; resultado de la última ejecución pendiente. |
| RF-11 | Parámetros de CLI/configuración. | Implementado según módulos y documentación; validación total pendiente. |
| RF-12 | Esquema y prueba del JSON. | **Pendiente:** falta `report.schema.json` y su prueba. |
| RF-13 | Opción `--phase basic`. | Implementado; su prueba pasó antes de los últimos cambios no revalidados. |

### Discrepancias observadas y correcciones

1. **Reporte y código de proceso:** inicialmente `cli.py` construía un reporte con ID `placeholder`, ejecutaba la verificación por separado y reportaba la instancia vacía. Además, `__main__.py` no propagaba el código retornado. En la primera ejecución las integraciones recibían `result` vacío y código `0`. Se cambió el flujo para que el orquestador devuelva la verificación reportable y el punto de entrada termine con el código de `main()`. Corrección aplicada; falta repetir las pruebas tras el último cambio.
2. **Runner de Compose:** el orquestador consultaba un runner cuyo nombre de proyecto no era el usado por `deployment.py`; por eso no encontraba los contenedores desplegados. Se cambió a reutilizar el runner asociado al entorno desplegado. Con ese ajuste, tres de cinco integraciones focalizadas pasaron.
3. **Código para rechazo de despliegue:** una rama que devolvía `RECHAZADA_BASICA` usaba el código predeterminado `30`; se asignó `10`, coherente con la tabla de códigos y con la prueba de `basic_fail`, que pasó después del cambio.
4. **Puertos y URL base:** el parser buscaba `HostPort`, pero el JSON observado en Compose `5.8.1` usa `PublishedPort`. Se actualizó el parser para aceptar `PublishedPort` y mantener compatibilidad con `HostPort`. Como `ok` publica más de un puerto y la especificación requiere una URL explícita ante esa ambigüedad, se añadió `--base-url http://127.0.0.1:3000` al helper de integración. La repetición de pruebas posterior fue cancelada; ambas correcciones están **sin verificar por ejecución final**.

No se encontró `report.schema.json`, un workflow de CI, evidencia de pruebas multiplataforma ni una prueba de interrupción. El plan histórico también registra que `ruff` y `mypy --strict` no pasaban en una medición del 3 de diciembre de 2026; no se volvieron a ejecutar en esta revisión.

## 6. Conclusiones y lecciones aprendidas — borrador para ajustar

Esta práctica me permitió comprobar que una especificación previa ayuda a organizar una funcionalidad amplia en requisitos, componentes y pruebas. En ComposeVerify, la especificación define tanto el flujo esperado como los veredictos, códigos de salida y limpieza del entorno. Sin embargo, redactar una especificación antes de programar no equivale por sí solo a demostrar un proceso SDD completo: no utilicé Kiro, OpenSpec ni Spec Kit, y el historial de Git tampoco acredita el orden temporal entre la especificación inicial y el código porque ambos se versionaron en el mismo commit.

La revisión de las pruebas mostró el valor de relacionar cada requisito con una comprobación ejecutable. Un reporte vacío ocultaba otros problemas de integración; al corregir la instancia reportada aparecieron fallas de selección del runner, códigos de salida y lectura de puertos. Esto también enseña que una corrección local no debe darse por terminada hasta repetir las pruebas que la verifican. La última ejecución completa de la suite tuvo fallos y la validación posterior a los cambios finales quedó pendiente. Como aprendizaje, debo conservar evidencia de cada fase, mantener trazabilidad explícita desde requisito hasta prueba, documentar qué se hizo antes o después del código y completar los pendientes antes de presentar el proyecto como terminado. Este texto es un borrador y debe ajustarse a mi experiencia personal.

## 7. Preguntas de control

Respuestas basadas en la guía, el repositorio y la información confirmada:

1. **¿Qué archivo se generó como constitución al inicializar una herramienta SDD?** No aplica: no inicialicé el proyecto con una herramienta SDD y no hay `constitution.md` ni `steering.md` en el repositorio. No marco una opción como si hubiera ocurrido.
2. **¿Qué contenía el proyecto al terminar la Parte 2?** La especificación y el código están versionados. El historial no demuestra que el documento de diseño y la lista de tareas existieran al final de esa fase: `arquitectura.md` y `plan-implementacion.md` se añadieron en la reorganización posterior. Con la evidencia Git, marco **a y d**; la especificación previa al código se basa en mi confirmación, no en la secuencia de commits.
3. **¿Cuál fue la discrepancia registrada en el análisis de coherencia?** Las integraciones mostraron reportes sin resultado y códigos de salida incorrectos por el objeto `placeholder` y la falta de propagación del retorno. Al corregirlo aparecieron problemas adicionales en el runner de Compose y en la lectura/resolución de puertos. Parte de las correcciones se aplicó, pero la última repetición de pruebas fue cancelada; no declaro cerrada la validación.
4. **¿Qué secuencia SDD se demostró en video o presentación?** No hay video ni demostración presencial registrados en el repositorio y no se siguió un flujo de herramienta SDD. **[PENDIENTE: confirmar si se realizó una demostración fuera del repositorio; no afirmar la secuencia a sin evidencia.]**

## 8. Declaración de uso de IA

Herramientas de IA declaradas por el estudiante: **Claude, OpenCode y esta asistencia de IA (Junie)**. El propósito concreto de cada herramienta durante el desarrollo previo no quedó especificado en la información disponible.

- Claude: **[PENDIENTE: indicar para qué tareas se utilizó]**.
- OpenCode: **[PENDIENTE: indicar para qué tareas se utilizó]**.
- Junie: en esta revisión se utilizó para inspeccionar el repositorio, analizar y corregir defectos de reporte, propagación del código de salida y parsing de puertos, y redactar este informe. Los cambios finales no se pudieron validar con una nueva ejecución completa de las pruebas.

Completar los usos reales de Claude y OpenCode y ajustar esta declaración a las herramientas y tareas efectivamente utilizadas durante el proyecto.