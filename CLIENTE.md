# CLIENTE — Comunicación y decisiones operativas

## 3a. Escalamiento de las 7:50 a. m.
**Para:** Dirección de Operaciones de Producto  
**Asunto:** P1 urgente — recuperación de bot de radicación Elite

Solicito priorizar el aumento de memoria de `ec2-prod-rpa-03` y validar la conectividad con la base de datos y RabbitMQ.
El bot Elite de radicación lleva tres ejecuciones fallidas, tiene 1030 mensajes pendientes y el cliente cierra facturación el miércoles 21.
El log evidencia consumo de memoria hasta el 99%, terminación del proceso por falta de memoria y posteriores timeouts de base de datos.
Necesito que nos confirmen el responsable de infraestructura, las acciones autorizadas y una estimación de intervención.
Operaciones no realizará reinicios ni cambios de infraestructura sin su coordinación.
Mantendré el seguimiento y compartiré evidencias y avances.

## 3b. Respuesta a la coordinadora de facturación — 8:00 a. m.

Buenos días. Identificamos una falla en el proceso de radicación que impidió completar las últimas tres ejecuciones.
El equipo técnico está revisando la infraestructura y la conexión con los servicios necesarios para recuperar la operación.
En este momento hay 1030 mensajes pendientes de procesamiento.
Ya escalamos el caso como prioridad alta y estamos coordinando las acciones de recuperación.
Aún no tengo una hora de solución confirmada; prefiero no darle un compromiso que no pueda garantizar.
Le enviaré una nueva actualización cuando tengamos avances verificados.

## 3c. Actualización a la coordinadora — 11:00 a. m.

Buenos días. Le comparto el estado actualizado de la operación.

La Dirección de Operaciones de Producto confirmó que hoy aumentarán la memoria del servidor, aunque todavía no tenemos una hora definida para la intervención.

Sobre la radicación manual, sí podemos evaluar que sus dos colaboradores apoyen la contingencia. Antes de comenzar, debemos identificar las facturas pendientes y cruzarlas con las ya radicadas para evitar duplicados. La actividad debe realizarse con los accesos autorizados, registrar cada factura procesada y conservar la confirmación del portal de la EPS. Propongo iniciar con un lote controlado y validar los resultados antes de continuar con el resto.

Sobre los posibles descuentos en la factura del servicio, no puedo confirmar una decisión comercial o contractual desde Operaciones. Voy a escalar la consulta al responsable de la cuenta y al área correspondiente para que revisen las condiciones del servicio y le den una respuesta formal.

Continuaré monitoreando la recuperación automática y le informaré cualquier cambio confirmado. Entiendo la urgencia por el cierre de facturación y mantendré el seguimiento hasta normalizar el proceso.

### Justificación de decisiones

- **Decidí:** permitir evaluar la contingencia manual mediante un lote controlado, con conciliación previa y trazabilidad, para reducir el represamiento sin generar radicaciones duplicadas.
- **Consulté:** la viabilidad técnica de la recuperación con la Dirección de Operaciones de Producto; la intervención de los colaboradores debe coordinarse con la responsable del proceso del cliente.
- **Por qué:** la memoria será aumentada, pero no hay hora confirmada. La operación manual puede ayudar, siempre que se protejan la integridad de las cuentas y los controles del proceso. La decisión sobre descuentos requiere validación contractual y comercial.