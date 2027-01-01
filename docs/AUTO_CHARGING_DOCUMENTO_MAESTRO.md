# AUTO CHARGING — DOCUMENTO MAESTRO
**Versión:** 1.0  
**Fecha de corte:** 1 de enero de 2027  
**Propósito:** documento de continuidad para iniciar nuevas sesiones y retomar el proyecto sin perder decisiones, arquitectura, estado conocido ni restricciones.

> **Regla de uso:** este documento es la referencia de continuidad. Los datos de estado son el último estado conocido en el historial disponible, no una lectura en vivo del sistema. Antes de ejecutar cambios, comprobar el estado real del repositorio y de Linux Mint.

## 1. Resumen ejecutivo

Auto Charging es un controlador de carga de baterías basado en enchufes inteligentes y lecturas de porcentaje de batería, diseñado para gestionar varios dispositivos de forma independiente y ampliable.

Dispositivos lógicos actuales:
- `dr_charger`: dispositivo conectado al enchufe DR Charger.
- `nico_charger`: dispositivo conectado al enchufe Nico Charger.
- `laptop`: portátil Windows, identificado lógicamente como `laptop`.

Objetivos principales:
1. Proteger las baterías evitando la carga continua y manteniendo límites configurables.
2. Apagar el enchufe cuando se alcanza el objetivo de batería.
3. Aplicar protección adicional por potencia: cinco lecturas consecutivas por debajo de 2 W antes de considerar que no hay carga/consumo y ejecutar la protección correspondiente.
4. Priorizar la carga nocturna de DR Charger y Nico Charger para que estén lo más cerca posible del 100 % a las 06:00.
5. Excluir el portátil de esa planificación nocturna.
6. Mantener una arquitectura multi-dispositivo extensible y una comunicación remota segura.

## 2. Estado actual conocido

### 2.1 Estado operativo (última revisión registrada)

La última revisión resumida en el historial corresponde al **31/12/2026, aproximadamente 07:58**, dentro de la vigilancia iniciada tras la revisión solicitada desde el **30/12/2026 a las 19:00**.

| Elemento | Último estado conocido | Interpretación |
|---|---|---|
| DR Charger | 80 %, enchufe OFF, 0 W, regla `dr_dia` | Comportamiento esperado en el rango diurno. |
| Nico Charger | `0% (sin_dato)`, enchufe OFF, 0 W, sin dispositivo cargando | Comportamiento esperado; no había dispositivo conectado/cargando. No interpretar el 0 % como una medición real de batería. |
| Laptop | Lectura remota estable; llegó al 80 % y el enchufe quedó OFF | Comportamiento esperado con límite superior diurno. |
| Controladores | DR, Nico y Laptop activos | Los tres servicios/controladores aparecían activos. |
| Logs | Sin warnings ni errores observados en la revisión resumida | Correcto en esa ventana; no demuestra ausencia de errores futuros. |

**Pendiente de confirmación:** un ciclo nocturno completo de DR y Nico hasta las 06:00, así como el comportamiento tras reinicios. No hay evidencia en el contexto recuperado de que el ciclo nocturno completo se haya validado.

### 2.2 Vigilancia acordada

Se aceptó una vigilancia de 72 horas manteniendo el sistema tal como estaba:
- No cambiar reglas, credenciales ni servicios.
- No hacer commits, pushes ni fusiones durante esa vigilancia.
- Observar lecturas remotas `(remoto)`, potencia y estado ON/OFF de enchufes.
- Confirmar estabilidad y comportamiento en funcionamiento real.

La vigilancia fue acordada el 30/12/2026. El estado de finalización de las 72 horas no consta en el contexto disponible; verificarlo en la siguiente sesión.

### 2.3 Emisor de batería de Windows

Último estado conocido:
- Repositorio local Windows: `D:\IA WORKS\AUTO CHARGING\auto-charging-git`.
- Emisor: `windows_battery_sender.py`.
- El proceso se observó encadenado PID 17100 → 28724 (dato histórico, no asumir que esos PID sigan vigentes).
- Tarea programada `AutoCharging-Laptop-BatterySender`: posteriormente confirmada activa.
- La recepción en Linux Mint a través de Tailscale fue confirmada.
- Se recibieron lecturas reales del portátil (por ejemplo, 91 % cada 60 segundos en una comprobación anterior); en otra revisión posterior el portátil llegó al 80 % y el enchufe se apagó.
- El agente obtiene los datos locales de Windows mediante `psutil.sensors_battery()` y envía porcentaje y estado de alimentación.

## 3. Arquitectura y componentes

### 3.1 Controlador multi-dispositivo

La arquitectura utiliza identificadores lógicos, no nombres físicos rígidos:
- `dr_charger`
- `nico_charger`
- `laptop`

`LOGICAL_DEVICE` selecciona el perfil lógico activo. El objetivo es que la misma lógica sea reutilizable para otros dispositivos en el futuro.

### 3.2 Fuentes de batería

Para el portátil:
- Si el controlador se ejecuta localmente en Windows (`TARGET_DEVICE=local`), la lectura procede de `psutil.sensors_battery()`.
- Si el controlador reside en Linux Mint, el portátil Windows ejecuta el agente/emisor y transmite la lectura al servidor.
- En el controlador, la fuente remota se identifica como `(remoto)`.

La arquitectura acordada contempla la prioridad de fuentes en `_percent()` (entidad Home Assistant, agente remoto y lectura local, según el contexto de ejecución/configuración). Confirmar el orden exacto en el código actual antes de modificarlo; no inferir que el repositorio desplegado coincide con cada cambio de la rama de trabajo.

### 3.3 Protección por potencia

Requisito aprobado:
- La protección por potencia debe aplicarse a los tres dispositivos actuales y ser extensible.
- Se requieren **cinco lecturas consecutivas por debajo de 2 W** antes de activar la condición de protección.
- No debe reaccionar a una única lectura aislada inferior al umbral.
- Mantener esta protección al ampliar a nuevos dispositivos.

### 3.4 Límites de batería y reglas

Reglas acordadas como diseño:
- DR y Nico: durante el día, ventana aproximada 06:00–22:00, rango 20–80 %.
- DR y Nico: durante la noche, 22:00–06:00, estrategia `ready_by` con objetivo de aproximarse al 100 % a las 06:00.
- Se había planteado una banda de espera/retención de 90–95 % durante la estrategia nocturna, con objetivo final 100 % a las 06:00.
- Laptop: rango 20–80 % durante todo el día; sin `ready_by` ni planificación nocturna.
- Apagado normal al alcanzar el 90 % fue aprobado para la lógica general de batería en el controlador previo; los perfiles `rules.toml` descritos posteriormente contemplan 80 % diurno y 100 % como objetivo nocturno de DR/Nico. No mezclar estos objetivos: verificar qué configuración está activa y qué ruta de código prevalece antes de afirmar el límite efectivo de cada dispositivo.

Elementos de configuración mencionados:
- `rules.toml`
- `rules.example.toml`
- `LOGICAL_DEVICE`
- `BATTERY_ABS_MAX`
- fallback `BATTERY_LOW` / `BATTERY_HIGH`

Semántica de reglas descrita:
- Se selecciona la primera regla que coincide con dispositivo, día y hora.
- `range`: enciende por debajo de `low` y apaga al alcanzar `high`.
- `ready_by`: calcula el tramo final de carga según el tiempo aprendido para alcanzar el objetivo antes de la hora indicada.
- `ready_by` no se aplica al portátil.
- `BATTERY_ABS_MAX` actúa como protección absoluta de rango.
- Si no coincide ninguna regla, se recurre a `BATTERY_LOW` / `BATTERY_HIGH`.

**Importante:** la existencia y activación de `rules.toml` en producción no están confirmadas. La decisión registrada era no activarlo durante las pruebas controladas. Tratarlo como no habilitado hasta comprobarlo expresamente.

## 4. Integración remota y seguridad

### 4.1 Tailscale

Datos de red registrados históricamente:
- Servidor Linux Mint: `dr-homeassist-desktop`, `100.119.86.24`.
- Cliente Android `s23plus`: `100.105.2.56`.
- Cliente Android `xiaomi-11-lite-5g-ne`: `100.73.95.112`.
- Se observó Funnel activo en `https://dr-homeassist-desktop.tailfe4270.ts.net`.

Estos datos son referencias históricas. Verificar el estado actual de Tailscale antes de utilizarlos.

### 4.2 Requisitos de seguridad aprobados/propuestos

- Priorizar acceso privado mediante Tailscale.
- Receptor remoto desactivado por defecto cuando no se configure expresamente.
- `REMOTE_TOKEN` obligatorio para el receptor.
- Proteger los endpoints de salud/batería y validar peticiones y límites.
- No exponer el puerto del receptor a Internet.
- Revisar el estado y uso de Funnel antes de cualquier cambio; no desactivarlo sin entender su uso y sin autorización.
- No mostrar, copiar ni modificar secretos o credenciales en documentación o chat.

El puerto remoto `8765` se mencionó como propuesta, pero su configuración exacta no quedó verificada en el contexto recuperado.

### 4.3 Android

Directriz aprobada:
- La integración Android debe ser genérica y agnóstica respecto a marca, modelo y versión.
- Evitar dependencias de fabricantes concretos.
- Diseñar con interfaces/protocolos estándar y detección de capacidades.
- Contemplar Android 12 y versiones futuras.
- Tolerar restricciones de segundo plano, pérdida de conectividad y desconexiones de Tailscale.
- El diseño debe seguir funcionando al cambiar de teléfono o tableta.

No consta que esta integración Android esté terminada ni validada en producción.

## 5. Repositorio y trabajo de desarrollo

### 5.1 Ubicación local conocida

Windows:
`D:\IA WORKS\AUTO CHARGING\auto-charging-git`

Linux Mint:
`/home/marian/auto-charging`

No se ha recuperado aquí el URL exacto del repositorio GitHub. Obtenerlo desde `git remote -v` en una revisión autorizada, sin publicar credenciales embebidas en URLs.

### 5.2 Rama de trabajo

Rama mencionada:
`feature/multi-device-battery-controller`

Estado registrado:
- Se aprobaron **60 pruebas superadas** en esa rama.
- El usuario aprobó dejarla en su estado actual como punto de revisión.
- No hacer commit ni push en ese punto.
- No fusionar la rama.
- No desplegar esos cambios ni modificar Linux Mint de producción sin completar primero pruebas controladas.
- El siguiente paso acordado, después de validar en Linux Mint, era guardar el trabajo en una rama nueva de GitHub, sin fusionarla.

No se dispone de una comprobación Git en vivo en este documento. Verificar rama, working tree, commits y remoto antes de cualquier operación.

### 5.3 Elementos de código y comportamiento mencionados

- `controller.py`, con método `_percent()` para resolver la lectura de batería.
- `windows_battery_sender.py`, emisor Windows.
- Agente/CLI `autocharging --send-battery …`.
- Configuración multi-dispositivo mediante `LOGICAL_DEVICE`.
- Reglas TOML como diseño de perfiles.
- Lecturas locales mediante `psutil`.
- Recepción remota autenticada con token y transporte privado Tailscale.

Los nombres de archivo y responsabilidades deben contrastarse con el árbol real del repositorio antes de editar.

### 5.4 Incidencia documental

En un intento de modificar `README.md` se produjo un `SyntaxError: unterminated string literal`. El historial registra que ese intento falló y que no se verificó la actualización del README. En otra intervención posterior se ejecutó una escritura sin error aparente, pero la verificación final quedó pendiente. Por tanto, el contenido actual del README no debe darse por confirmado.

## 6. Decisiones aprobadas y restricciones firmes

1. Mantener tres dispositivos lógicos actuales: `dr_charger`, `nico_charger`, `laptop`.
2. El identificador lógico del portátil es exactamente `laptop`.
3. Aplicar la protección de cinco lecturas consecutivas inferiores a 2 W a los tres dispositivos y permitir ampliación.
4. Priorizar carga nocturna de DR y Nico para aproximarse al 100 % a las 06:00.
5. No aplicar esa planificación nocturna al portátil.
6. Mantener la lectura del portátil mediante `psutil` local y, cuando el controlador esté en Linux Mint, mediante agente remoto.
7. Mantener comunicación remota protegida por token y Tailscale.
8. La integración Android debe ser independiente del fabricante y preparada para Android 12+.
9. No tocar credenciales, tokens ni secretos.
10. No cambiar el entorno Linux Mint de producción durante la fase de vigilancia/pruebas acordada.
11. No activar `rules.toml` en producción sin autorización y validación.
12. No hacer commit, push ni merge mientras esté vigente la restricción de vigilancia/punto de revisión.
13. No fusionar `feature/multi-device-battery-controller`.
14. No desplegar cambios no validados.
15. Cualquier acción que altere servicios, reglas, configuración o producción requiere autorización expresa del usuario.

## 7. Incidencias y observaciones operativas

- Nico Charger apareció sin dispositivo conectado/cargando: `0% (sin_dato)`, OFF y 0 W. Se consideró comportamiento esperado, no fallo de medición.
- DR Charger estaba al 80 %, OFF y 0 W con `dr_dia`, coherente con el rango diurno.
- Laptop comunicó porcentaje remoto y apagó el enchufe al alcanzar el límite observado del 80 %.
- En la revisión resumida no se observaron warnings ni errores en los logs.
- Queda pendiente demostrar el ciclo nocturno completo y recuperación tras reinicio.
- La tarea programada del emisor Windows primero constaba como pendiente y posteriormente se confirmó activa. Usar el estado posterior: activa, pero volver a comprobarlo en vivo.

## 8. Próximos pasos priorizados

### P0 — Continuidad y comprobación de solo lectura
1. Confirmar fecha/hora de la última observación y si concluyó la vigilancia de 72 horas.
2. Comprobar estado de los tres controladores/servicios y últimos logs en Linux Mint.
3. Confirmar lecturas `(remoto)` del portátil, antigüedad de la última lectura, potencia y estado de enchufe.
4. Comprobar tarea programada `AutoCharging-Laptop-BatterySender` en Windows y que el emisor sigue transmitiendo.
5. Comprobar estado de Git: rama actual, cambios sin commit, último commit y remotos. Solo lectura; no hacer fetch/pull si se ha pedido mantener el entorno intacto.

### P1 — Validación controlada en Linux Mint
6. Revisar la rama `feature/multi-device-battery-controller` y preparar un plan de pruebas, sin desplegar aún.
7. Probar de forma controlada los tres dispositivos, incluida la protección de cinco lecturas consecutivas por debajo de 2 W.
8. Validar fuentes de batería, desconexión/reconexión del agente remoto y comportamiento de seguridad ante lecturas ausentes.
9. Validar perfiles horarios y `ready_by` en entorno controlado, sin activar `rules.toml` en producción.
10. Verificar persistencia/recuperación del temporizador o aprendizaje de carga y comportamiento tras reinicio.

### P2 — Guardado del desarrollo
11. Solo después de las pruebas autorizadas en Linux Mint, crear una rama nueva de GitHub y guardar allí el trabajo.
12. No fusionar la rama nueva ni la rama feature con la rama principal sin autorización expresa.

### P3 — Evolución
13. Completar la integración Android genérica.
14. Estudiar una interfaz gráfica sencilla para Windows/Linux que facilite configuración y supervisión, sin comprometer el controlador estable ni la seguridad.

## 9. Protocolo para retomar el proyecto en una nueva sesión

Pegar este documento y dar la siguiente instrucción:

> «Este es el DOCUMENTO MAESTRO de Auto Charging. Úsalo como referencia de continuidad. Primero realiza una revisión de solo lectura del estado actual, separando estado real comprobado de información histórica. No modifiques archivos, reglas, servicios, credenciales ni producción. No hagas commit, push, pull ni merge. Informa de discrepancias con el documento y propón el siguiente paso antes de ejecutar cualquier cambio».

Al retomar:
- No asumir que los PID, IP, procesos, porcentajes o estados históricos siguen vigentes.
- No confundir `0% (sin_dato)` con una lectura real de batería.
- No confundir el límite diurno 80 % de los perfiles con el apagado general al 90 %: inspeccionar la configuración efectiva.
- No considerar `rules.toml` activo sin evidencia.
- No considerar validado el ciclo nocturno hasta observarlo.
- No exponer secretos.

## 10. Glosario breve

- **DR Charger / Nico Charger:** enchufes inteligentes que controlan la alimentación de sus dispositivos.
- **Laptop:** portátil Windows identificado como `laptop`.
- **`ready_by`:** estrategia que programa la carga para alcanzar un objetivo a una hora límite.
- **`(remoto)`:** origen de lectura de batería recibido desde el agente remoto.
- **Tailscale:** red privada utilizada para comunicación segura entre equipos.
- **`REMOTE_TOKEN`:** secreto de autenticación del receptor remoto; nunca documentar su valor.
- **`rules.toml`:** archivo de reglas horarias/perfiles; su activación en producción debe verificarse y autorizarse.

---
**Fin del documento maestro — versión 1.0 — 01/01/2027**