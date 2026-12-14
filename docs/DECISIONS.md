# Decisiones de diseño

> **Estado:** vigente · **Última revisión:** 2026-12-03
> **Fecha de las decisiones:** 15 de noviembre de 2026

Este documento registra las decisiones tomadas durante el desarrollo de ComposeVerify,
basadas en la sección 15 de la especificación y los hallazgos del Spike (Hito 0).

## Estados

- **Cerrada** — la decisión está implementada y no se revisará sin un motivo nuevo.
- **Abierta** — está implementada con el valor por defecto de la especificación, pero
  debe revisarse con la persona responsable (afecta a la medición de la tesis).

## Índice

| ID | Tema | Estado |
|---|---|---|
| [D-01](#d-01-compose-sintácticamente-inválido--inconclusa) | Compose inválido → `INCONCLUSA` | Abierta |
| [D-02](#d-02-aplicación-running-pero-no-responde-http--inconclusa) | App sin respuesta HTTP → `INCONCLUSA` | Abierta |
| [D-03](#d-03-clasificación-de-fallos-de-up-por-patrones-en-stderr) | Clasificación de fallos de `up` por patrones | Abierta |
| [D-04](#d-04-checks-de-schemathesis-conservadores) | Checks de Schemathesis conservadores | Abierta |
| [D-05](#d-05-orden-destrucción--reporte) | Orden destrucción → reporte | Cerrada |
| [D-06](#d-06-puertos-fijos-del-host) | Puertos fijos del host | Cerrada |
| [D-07](#d-07-autenticación) | Autenticación solo con cabeceras estáticas | Cerrada |
| [D-08](#d-08-umbral-de-rendimiento) | Umbral de rendimiento | Abierta |
| [D-09](#d-09---phase-basic-para-mecanismo-a) | `--phase basic` (mecanismo A) | Cerrada |
| [Spike](#decisiones-derivadas-del-spike) | `--seed`, fases disponibles, versión de Compose | Cerrada |

---

## D-01: Compose sintácticamente inválido → `INCONCLUSA`

> **Estado:** Abierta · **Fecha:** 2026-11-15

**Decisión:** Se mantiene `INCONCLUSA` para Compose inválido, siguiendo los modelos de la tesis.

**Razón:** Un Compose inválido indica que la entrada no es procesable; la herramienta no puede
distinguir si fue producido por un agente de IA o manualmente. El veredicto `INCONCLUSA`
refleja que la herramienta no puede emitir juicio sobre la reparación.

**Impacto en tesis:** Las tasas de detección contarán estos casos como inconclusos, no como
reparaciones defectuosas detectadas.

---

## D-02: Aplicación running pero no responde HTTP → `INCONCLUSA`

> **Estado:** Abierta · **Fecha:** 2026-11-15

**Decisión:** Si la sonda HTTP no recibe respuesta después de `readiness_timeout_s`, el veredicto
es `INCONCLUSA` con `ERROR_INFRAESTRUCTURA` en la fase funcional.

**Razón:** La aplicación podría estar cargando datos o inicializando; un timeout no implica
necesariamente una reparación incorrecta. Es conservador evitar falsos positivos.

---

## D-03: Clasificación de fallos de `up` por patrones en stderr

> **Estado:** Abierta · **Fecha:** 2026-11-15

**Decisión:** Se usan patrones configurables en `stderr` para distinguir fallos de entorno de
fallos de reparación.

**Patrones de entorno:**
- `cannot connect to the docker daemon`
- `port is already allocated`
- `address already in use`
- `i/o timeout`
- `no such host`
- `tls handshake timeout`
- `toomanyrequests`

**Cualquier otro fallo** → `RECHAZADA_BASICA` (causa de la reparación).

**Limitación:** Es heurístico; puede clasificarse incorrectamente en casos no previstos.
Los patrones son configurables en el código para ajuste posterior.

---

## D-04: Checks de Schemathesis conservadores

> **Estado:** Abierta · **Fecha:** 2026-11-15

**Decisión:** Los checks por defecto son:
`not_a_server_error, status_code_conformance, content_type_conformance, response_schema_conformance`

**Razón:** Detectan que la aplicación responde conforme al contrato sin incluir checks de
robustez que producen falsos positivos (por ejemplo, `negative_data_rejection` con contratos
incompletos). Solo se usan datos válidos (modo positivo).

**Schemathesis 4.33.4 confirmado:** Todos estos checks existen y están disponibles.

---

## D-05: Orden destrucción → reporte

> **Estado:** Cerrada · **Fecha:** 2026-11-15

**Decisión:** Se destruye el entorno primero y luego se genera el reporte.

**Razón:** Permite registrar `destroyed: true` en el reporte JSON. El reporte se genera
desde los datos ya recopilados en memoria, no desde el entorno vivo.

---

## D-06: Puertos fijos del host

> **Estado:** Cerrada · **Fecha:** 2026-11-15

**Decisión:** Si un puerto fijo del Compose choca con otro servicio, se detecta como error
de entorno (`INCONCLUSA`).

**Razón:** El nombre de proyecto único (`cv-<id>`) no aísla puertos fijos. No se modifica
el Compose para evitar cambios en las entradas (RN-05).

---

## D-07: Autenticación

> **Estado:** Cerrada · **Fecha:** 2026-11-15

**Decisión:** Solo se admiten cabeceras estáticas vía `--header`. No se soporta OAuth2
dinámico ni secuencias de autenticación.

**Razón:** Fuera de alcance de v1. Se documenta como limitación en el README.

---

## D-08: Umbral de rendimiento

> **Estado:** Abierta · **Fecha:** 2026-11-15

**Decisión:** Solo se mide y registra el tiempo de cada fase. No se fija umbral máximo.

**Razón:** El umbral se definirá tras el piloto con los fixtures reales.

---

## D-09: `--phase basic` para mecanismo A

> **Estado:** Cerrada · **Fecha:** 2026-11-15

**Decisión:** Se implementa `--phase basic` como modo de solo comprobaciones básicas.

**Razón:** Necesario para la comparación A/B de la tesis. Con `--phase basic`, el motor
funcional no se invoca, `functional_status = OMITIDO`, y el veredicto es `APROBADA` si
pasa lo básico. El reporte indica `"phase": "basic"` y advierte que no incluye verificación
funcional.

---

## Decisiones derivadas del Spike

> **Estado:** Cerrada · **Fecha:** 2026-11-15

Verificadas contra las herramientas reales; los comandos y salidas están en
[`SPIKE.md`](SPIKE.md).

### Schemathesis: `--seed` en lugar de `--generation-seed`

**Decisión:** Usar `--seed` (flag real de Schemathesis 4.33.4) en lugar de `--generation-seed`
(mencionado en la especificación).

**Razón:** `--generation-seed` no existe en Schemathesis 4.33.4; el flag correcto es `--seed`.
Se documenta en `docs/SPIKE.md`.

### Schemathesis: phases disponibles

**Decisión:** Las fases disponibles son `examples`, `coverage`, `fuzzing`, `stateful`.
El defecto es `examples,coverage,fuzzing` (sin `stateful`).

**Razón:** `stateful` requiere secuencias encadenadas, fuera de alcance (sección 2.2).

### Docker Compose: versión 5.7.1

**Decisión:** El código es compatible con Docker Compose v2+ (comando `docker compose`).
Se verifica con v5.7.1.

**Razón:** La especificación requiere v2; v5 es compatible con v2.
