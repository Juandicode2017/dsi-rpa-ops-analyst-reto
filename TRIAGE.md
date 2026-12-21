# TRIAGE — Priorización y decisión operativa

## 1. Priorización de hallazgos

| Prioridad | Hallazgo | Justificación | Orden |
|---|---|---|---|
| P1 | `bot_radicacion_eps` — Cliente A, Elite | Bot sin completar ejecuciones durante tres días. Hay 1030 mensajes pendientes y cero consumidores. El cliente tiene cierre de facturación en dos días. | 1 |
| P1 | Exposición de datos de pacientes en logs | Se encontraron nombres, identificadores y diagnósticos sin enmascarar. Requiere contención y escalamiento de seguridad y privacidad. | 2 |
| P1 | `q.facturacion.electronica.dlq` — Cliente B, Critical | Tiene 3200 mensajes acumulados durante más de cuatro días. Todos presentan `BUSINESS_RULE_INVALID_NIT`, por lo que requieren validación del dato maestro antes de reprocesar. | 3 |
| P2 | `bot_autorizaciones` — Cliente A, Elite | Mantiene 100% de éxito, pero su duración promedio pasó de 22 a 44 minutos: aumento del 100%. Hay 268 mensajes pendientes en su cola. | 4 |
| P2 | `bot_facturacion_electronica` — Cliente B, Critical | Registra una ejecución fallida diaria desde el 15 de octubre y una tasa de éxito del 92%. Debe investigarse la causa y vigilar su impacto. | 5 |
| P3 | `bot_informes_internos` — DSI interno, Standard | Presenta fallos recurrentes y 18 mensajes en DLQ por una plantilla no encontrada. Tiene menor impacto externo que los incidentes anteriores. | 6 |

La prioridad considera el nivel contratado (Elite, Critical, Standard y Standby), el impacto actual y la urgencia. No se asignan tiempos de respuesta numéricos porque el reto no proporciona esos SLA.

`bot_kardex_medicamentos` no se considera incidente: el 17 y 18 de octubre no tenía ejecuciones esperadas por tratarse de fin de semana.

## 2. Plan de las primeras dos horas

**07:30–07:40 | Confirmar el estado**
- Revisar el tablero, ejecuciones fallidas y servicios afectados.
- Confirmar que `bot_radicacion_eps` está detenido y que la cola tiene 1030 mensajes pendientes y cero consumidores.
- Registrar el estado inicial de colas, workers, memoria y base de datos.

**07:40–08:00 | Escalar el incidente principal**
- Contactar a la Dirección de Operaciones de Producto para revisar memoria de EC2, estado del broker y conectividad con la base de datos.
- Solicitar diagnóstico de infraestructura y autorización para cualquier escalamiento o reinicio.
- Abrir ticket para RPA Developer con la evidencia del OOM, caída del worker y errores de conexión.
- Informar a la coordinadora de facturación que el incidente está identificado y en atención, sin prometer una hora de solución no confirmada.

**08:00–08:30 | Contener riesgos y revisar colas**
- Solicitar revisión del acceso a los logs que contienen datos de pacientes y escalar el hallazgo al responsable de seguridad y privacidad.
- Investigar los 3200 mensajes de facturación con el equipo responsable de los datos maestros del cliente.
- No reprocesar los mensajes hasta corregir y validar el NIT registrado ante la EPS.
- Confirmar que no se generen radicaciones duplicadas al recuperar el bot.

**08:30–09:00 | Revisar degradaciones**
- Investigar el aumento de duración de `bot_autorizaciones`, aunque sus ejecuciones sigan exitosas.
- Revisar los errores diarios de `bot_facturacion_electronica` y determinar si comparten una causa.
- Abrir ticket para revisar la plantilla `resumen_v2` de informes internos.

**09:00–09:30 | Validar y comunicar**
- Verificar con infraestructura si la memoria, el worker, el broker y la base de datos están estables.
- Confirmar si existe autorización y condiciones para recuperar el bot.
- Revisar el número de mensajes pendientes y la evolución de las ejecuciones.
- Enviar actualización de estado a Operaciones y al cliente, diferenciando lo confirmado de lo que sigue en investigación.

## 3. Qué NO voy a hacer

- No reiniciar EC2, RabbitMQ ni la base de datos por iniciativa propia: estas acciones requieren coordinación con la Dirección de Operaciones de Producto.
- No modificar código ni desplegar cambios: corresponde al RPA Developer mediante ticket.
- No reprocesar masivamente los 3200 mensajes de DLQ mientras el NIT sea inválido.
- No ejecutar nuevamente el lote completo sin verificar idempotencia y facturas ya radicadas.
- No eliminar colas, logs ni evidencias del incidente.
- No prometer al cliente una hora de recuperación sin confirmación técnica.
- No compartir logs con datos de pacientes sin protección ni autorización.

## 4. Escenario de las 3:00 a. m.

Si el bot Elite continúa caído, el workaround del runbook no funciona y llevo 40 minutos sin respuesta del desarrollador, líder técnico ni Dirección de Operaciones:

1. Activaría el procedimiento formal de escalamiento de incidentes críticos y buscaría al responsable de guardia o al siguiente nivel de dirección disponible.
2. Solicitaría un responsable de incidente que coordine la recuperación y mantendría informado al cliente sobre el impacto y las acciones en curso.
3. Evaluaría con el cliente y los responsables autorizados una contingencia manual controlada para proteger el cierre de facturación, verificando permisos, trazabilidad, duplicados y confirmación de cada radicación.
4. Mantendría la evidencia técnica y el registro de cada intento de recuperación, escalamiento, decisión y aprobación.

**Bajo ninguna circunstancia** realizaría cambios no autorizados en producción, modificaría código por mi cuenta, eliminaría mensajes o forzaría reprocesamientos sin controles de duplicidad y validación.

Dejaría registrado: hora de inicio y evolución del incidente, servicios afectados, impacto al cliente, métricas y estado de colas, personas contactadas, intentos de contacto, workaround ejecutado y resultado, decisiones tomadas, aprobaciones recibidas y estado de la contingencia.

**Criterio:** la urgencia del cierre de facturación exige escalar y buscar una alternativa operativa, pero no justifica poner en riesgo la integridad de las cuentas ni la trazabilidad de la operación.