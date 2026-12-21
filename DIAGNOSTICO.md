# DIAGNÓSTICO OPERATIVO - RPA OPERATIONS ANALYST

## 1. ¿Qué pasó? Línea de tiempo

**Nota horaria:** En el anexo A utiliza UTC para convertirlo a hora colombia (COT), se restan 5 horas.

| Fecha y hora Colombia | Evento |
|---|---|
| 16/10 – 20:50:02 | Inicio de ejecución 8841 del bot de radicación. |
| 16/10 – 21:09 | Se identifican registros DEBUG con información sensible de pacientes. |
| 16/10 – 21:14 | La memoria alcanza el 91 %. |
| 16/10 – 21:22 | La memoria alcanza el 96 %. |
| 16/10 – 21:24 | El portal EPS presenta latencia de 8,4 segundos, frente a 1,2 segundos habituales. |
| 16/10 – 21:29 | La memoria alcanza el 99 %. |
| 16/10 – 21:31:14 | El kernel termina el proceso Python por falta de memoria (OOM). |
| 16/10 – 21:31:22 | Comienzan los errores de conexión a PostgreSQL. |
| 16/10 – 22:02:49 | Se agotan los cinco intentos de recuperación y la ejecución termina en FAILED. |
| 19/10 – 07:15 | La coordinadora de facturación reporta tres días sin radicación. |
| 19/10 – 07:20 | Se observa la cola de radicación con 1030 mensajes pendientes y cero consumidores. |

La ejecución analizada procesó 812 de las 1842 facturas recibidas. Los registros indican que el patrón de fallo continuó los días 18 y 19 de octubre.

## 2. Causa raíz

**Causa raíz identificada: agotamiento de memoria RAM en la instancia EC2 donde se ejecuta el bot de radicación, provocando la terminación del proceso Python por parte del sistema operativo.**

Evidencias:

- La memoria aumenta progresivamente del 91 % al 96 % y finalmente al 99 %.
- El kernel registra explícitamente el evento `Out of memory`.
- Se confirma la terminación del proceso Python.
- El supervisor intenta recuperar el worker, pero se presentan errores de conexión a PostgreSQL.
- Se agotan los cinco intentos de recuperación y el proceso finaliza con estado FAILED.

Los errores de conexión a PostgreSQL se consideran síntomas posteriores que requieren investigación adicional. No se puede confirmar únicamente con estos registros que sean consecuencia directa del agotamiento de memoria.

Tampoco se puede afirmar que exista una fuga de memoria sin analizar el código y las métricas históricas de consumo.

## 3. Agrupación de hallazgos

### Incidente A: caída del bot de radicación

Incluye:

- Agotamiento de memoria RAM.
- Terminación del proceso Python.
- Errores de conexión a PostgreSQL.
- Reintentos de recuperación agotados.
- Cola de radicación sin consumidores.
- 1030 mensajes pendientes.
- Tres días consecutivos sin completar la ejecución.

Estos hallazgos pertenecen al mismo incidente operativo principal.

### Incidente B: errores de facturación electrónica

La cola `q.facturacion.electronica.dlq` contiene 3200 mensajes, todos asociados al error `BUSINESS_RULE_INVALID_NIT`.

Se trata de un problema de validación de datos del prestador ante la EPS, independiente de la caída del bot de radicación.

### Incidente C: informes internos

La cola `q.informes.internos.dlq` contiene 18 mensajes. La muestra identifica el error `TEMPLATE_RENDER_ERROR` relacionado con la ausencia de la plantilla `resumen_v2`.

Los fallos de ejecución del bot de informes internos y los mensajes de su DLQ son hallazgos relacionados que requieren verificar la correspondencia entre los trabajos fallidos y los mensajes.

### Incidente D: degradación de autorizaciones

El bot mantiene una tasa de éxito del 100 %, pero su duración promedio aumenta considerablemente.

Su comportamiento es independiente de la caída de radicación según la evidencia disponible.

### Incidente E: facturación electrónica y ejecuciones fallidas

El bot de facturación electrónica presenta una tasa de éxito del 92 % durante los días analizados, con una ejecución fallida diaria.

Es necesario investigar la causa de esos fallos sin asumir que corresponden a los mensajes de la DLQ, pues no se dispone de una correlación por identificador de ejecución.

## 4. Hallazgos que pueden resultar engañosos

**Problema aparente que no constituye una falla:**

El bot de kardex presenta cero ejecuciones esperadas y cero ejecuciones realizadas los días 17 y 18 de octubre. Su programación es de lunes a viernes, por lo que no debía ejecutarse durante el fin de semana. El lunes 19 vuelve a ejecutarse correctamente.

**Problema que puede pasar desapercibido:**

El bot de autorizaciones registra un 100 % de éxito, pero su duración promedio pasa de aproximadamente 22 minutos a 44 minutos. Esto representa un incremento del 100 % y evidencia una degradación del rendimiento.

**Otro hallazgo importante:**

Los registros DEBUG del bot de radicación contienen nombres, documentos y diagnósticos de pacientes sin enmascaramiento. Esto representa un riesgo de exposición de información sensible y requiere revisión de la política de logging.

## 5. Comprobación de hipótesis

### Hipótesis 1: agotamiento de memoria como causa de la caída

Se revisaron cronológicamente los registros del host-monitor y los eventos del kernel.

Se identificó un incremento progresivo del consumo de memoria hasta alcanzar el 99 %. Posteriormente, el kernel registró `Out of memory` y la terminación del proceso Python.

**Resultado:** hipótesis confirmada como causa inmediata de la caída del proceso.

Queda pendiente identificar el origen del consumo excesivo mediante revisión de código, métricas y comportamiento de memoria.

### Hipótesis 2: degradación del bot de autorizaciones

Se compararon las duraciones promedio de los primeros tres días con la duración del último día:

Promedio inicial: (22 + 21 + 23) / 3 = 22 minutos.

Último día: 44 minutos.

Incremento: ((44 - 22) / 22) × 100 = 100 %.

**Resultado:** hipótesis confirmada. El bot presenta una degradación del rendimiento, aunque conserva el 100 % de éxito.