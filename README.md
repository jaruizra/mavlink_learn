---
banner: images/mavlink.png
banner-x: 52
banner-y: 53
banner-height: 180
content-start: 91
banner-radius: 5
---
> Repo for my self learning journey in learning mavlink in python

# PyMavlink

Se trata de una implementación de mavlink para python. Que ya tiene las librerías y  mensajes comunes de ardupilot y todo eso. 
Lo uso para conectarme al bicho

La idea es tener #MavlinkProxy que va a mandar lo que reciba desde el puerto Mavlink Uart de la fc a la conexión MANET montada para el testeo. Al mismo tiempor #MavlinkProxy  va a mandar todo lo demás por la red de control principal como puede ser la red de MANET 900 MHz.

```bash
# Install mavproxy module and everything else needed
pip3 install mavproxy
```

## Modos de conexión

Tiene los modos de udpout, este crea un socket de salida, luego udpin y udp existe por cosas históricas pero es lo mismo que udpin.

Luego el modo udpbcast: Hace un broadcast y hace un lock al primer cliente que responda. Aunque no maneja el tema de varios users.
- Parece que busca en /24, si hago  IP `192.168.1.255` all devices from `192.168.1.1` to `192.168.1.255` will receive the data

### Velocidad de transmisión
Según la guía de ardupilot, MissionPlanner cada vez que se conecta pide los elementos con un determinado rate, aunque luego pueda variar dada la calidad del enlace de telemetría. Este se puede ajustar en la GUI y puedo tomar los valores de ahí:
![](images/mission_planner_hz.png)
- Si los pongo a -1 se pone el por defecto del AP.

#### Para hacer un request de Data del Autopilot:
Puedo usar uno de los siguientes métodos:
1. Set the `SRx_` parameters to cause the autopilot to pro-actively send groups of messages on start-up. This method is easy to set-up for a small number of drones but is not recommended for most applications
2. Send [REQUEST_DATA_STREAM](https://mavlink.io/en/messages/common.html#REQUEST_DATA_STREAM) messages to set the rate for groups of messages
3. Send a [SET_MESSAGE_INTERVAL](https://mavlink.io/en/messages/common.html#MAV_CMD_SET_MESSAGE_INTERVAL) command (within a [COMMAND_LONG](https://mavlink.io/en/messages/common.html#COMMAND_LONG) message) to precisely control the rate of an individual message. Note this is only supported on ArduPilot 4.0 and higher
4. Send a [REQUEST_MESSAGE](https://mavlink.io/en/messages/common.html#MAV_CMD_REQUEST_MESSAGE) command (within a [COMMAND_LONG](https://mavlink.io/en/messages/common.html#COMMAND_LONG) message) to request a single instance of a message. Note this is only supported on ArduPilot 4.0 and higher
5. Create configuration files stored on the SD card or in ROMFS specifying message stream rates on a per-channel basis

> Note that the stream rates will temporarily be 4 or more times slower than requested while parameters and waypoints are being sent.

#### 2. `REQUEST_DATA_STREAM` ID 66
Most ground stations including the Mission Planner use this method.
Puedo ver los grupos de streams aquí: [Grupos de Mensajes en Ardupilot - `MAV_DATA_STREAM`](README.md#Grupos%20de%20Mensajes%20en%20Ardupilot%20-%20`MAV_DATA_STREAM`)

**Send a [REQUEST_DATA_STREAM](https://mavlink.io/en/messages/common.html#REQUEST_DATA_STREAM) message with the following fields**
- target_system : the MAVLink system id of the vehicle (normally “1”)
- target_components : normally “0”
- req_stream_id : 0 to 12 corresponding to the group of messages (see [MAV_DATA_STREAM](https://mavlink.io/en/messages/common.html#MAV_DATA_STREAM)). See the “Using SRx Parameters” section above to determine exactly which messages are in each group
- req_message_rate : the rate (in hz) of the message
- start_stop : “1” to start sending, “0” to stop

#### 3. `MAV_CMD_SET_MESSAGE_INTERVAL` ID 511
Se puede usar para por X mensajes pedir que se manden con un rate o que se manden 1 vez solo o paren de mandarse, ese tipo de cosas.

This method provides the most precise control and reduces bandwidth requirements (because unnecessary messages are not sent) but requires knowing exactly which messages you require.
**Send a [COMMAND_LONG](https://mavlink.io/en/messages/common.html#COMMAND_LONG) with the following fields**
- target_system : the MAVLink system id of the vehicle (normally “1”)
- target_components : normally “0”
- command: 511 (for [MAV_CMD_SET_MESSAGE_INTERVAL](https://mavlink.io/en/messages/common.html#MAV_CMD_SET_MESSAGE_INTERVAL))
- confirmation: 0
- param1: desired MAVLink message’s id (i.e. 33 for [GLOBAL_POSITION_INT](https://mavlink.io/en/messages/common.html#GLOBAL_POSITION_INT))
- param2: time interval between messages in microseconds (i.e. 100000 for 10hz, 1000000 for 1hz)
- param3 to param7: 0 (not used)

#### 4. `MAV_CMD_REQUEST_MESSAGE` ID 512
Lo puedo usar para pedir para sólo un mensaje una sóla vez
**Send a [COMMAND_LONG](https://mavlink.io/en/messages/common.html#COMMAND_LONG) with the following fields**
- target_system : the MAVLink system id of the vehicle (normally “1”)
- target_components : normally “0”
- command: 512 (for [MAV_CMD_REQUEST_MESSAGE](https://mavlink.io/en/messages/common.html#MAV_CMD_REQUEST_MESSAGE))
- confirmation: 0
- param1: desired MAVLink message’s id (i.e. 33 for [GLOBAL_POSITION_INT](https://mavlink.io/en/messages/common.html#GLOBAL_POSITION_INT))
- param2: depends on message requested; see that message’s definition for details.
- param3 to param7: 0 (not used)

## Tipos de mensajes en mavlink

Hay varios tipo, pero  principalmente se pueden dividir en La web oficial (Formato Humano). Es la mejor visualización. Busca aquí primero.
- **Mensajes Comunes:** [mavlink.io/en/messages/common.html](https://mavlink.io/en/messages/common.html) 
- **Dialecto ArduPilot:** [mavlink.io/en/messages/ardupilotmega.html](https://mavlink.io/en/messages/ardupilotmega.html)
	- Estos son de la página de Mavlink, pero puede que estén desactualizados, dado que hay muchos cambios en ardupilot.
A las malas también puedo mirar dentro del código de Mavlink pero ya es un poco overkill, porque lo que más me suele interesar son los mensajes de ArdupilotMega que es el formato de nombres que se ha sacado ardupilot para sus comunicaciones.
#### Mensajes de estado 
Son los típicos mensajes de telemetría y son los que no tienen ningún tipo de QoS, sino que lo que se hace es mandarlos con una frecuencia (X Hz) todo el rato y si uno se pierde no pasa nada.
De este modo se pueden mandar muchos mensajes y no pasa nada.
- **Ejemplos:** `ATTITUDE` (giroscopios), `GLOBAL_POSITION_INT` (GPS), `SYS_STATUS` (batería), `VFR_HUD`.
#### Mensajes de comando
Este tipo de mensaje es crítico, dado que si se pierde uno es un problema y además estos cambian el comportamiento del dron-
- **Ejemplos:** `COMMAND_LONG` (la navaja suiza), `COMMAND_INT` (igual pero con coordenadas enteras para más precisión), `SET_MODE`.

En el caso de estos comandos, el tipo de mensaje como el `COMMAND_LONG` no cambia, pero depende de lo que quiera mandar de ardupilot tengo que cambiar algunas cosas o no. Por ejemplo
Esta es la parte que más confunde. Un `COMMAND_LONG` siempre tiene 7 parámetros (`param1` a `param7`), pero su significado cambia según el **Command ID**.

**Paso 1:** Buscas el comando que quieres ejecutar en la lista de [MAV_CMD](https://www.google.com/search?q=https://mavlink.io/en/messages/common.html%23mav_commands).

**Ejemplo:** Queremos hacer un **Despegue** (`MAV_CMD_NAV_TAKEOFF`).
**Paso 2:** Miras la tabla de definición de ese comando específico.

|**Parámetro**|**Significado para TAKEOFF**|
|---|---|
|**Param 1**|Pitch mínimo (si aplica, sino 0)|
|**Param 2**|Vacío (0)|
|**Param 3**|Vacío (0)|
|**Param 4**|Yaw (si quieres encarar una dirección, sino NaN)|
|**Param 5**|Latitud (0 para actual)|
|**Param 6**|Longitud (0 para actual)|
|**Param 7**|**Altitud** (La altura a la que quieres subir)|

**Paso 3:** Escribes el código mapeando la tabla.
```python
# Definición para despegar a 50 metros de altura
drone.mav.command_long_send(
    drone.target_system,
    drone.target_component,
    mavutil.mavlink.MAV_CMD_NAV_TAKEOFF, # El ID del comando
    0,  # Confirmation
    0,  # Param 1 (Pitch ignorado)
    0,  # Param 2 (Vacío)
    0,  # Param 3 (Vacío)
    0,  # Param 4 (Yaw ignorado)
    0,  # Param 5 (Lat)
    0,  # Param 6 (Lon)
    50  # Param 7 (Altitud: ¡Aquí va el dato importante!)
)
```
#### Mensajes de Parámetros
Son los de configuración, tienen su propio mecanismo de fiabilidad (QoS), el dron devuelve el nuevo valor en el ACK para comprobar que se guardó
- **Ejemplos:** `PARAM_REQUEST_READ`, `PARAM_SET`, `PARAM_VALUE`.
#### Mensajes de Misiones (Waypoints)
Es el más complejo, se suben los puntos y se verifican uno a uno por orden antes de enviar el siguiente.
- **Ejemplos:** `MISSION_ITEM`, `MISSION_REQUEST`, `MISSION_ACK`.

## Grupos de Mensajes en Ardupilot - `MAV_DATA_STREAM`
Un stream de datos es una recomendación del software de ardupilot que acumula mensajes dentro de varios tipos: [Enlace](https://mavlink.io/en/messages/common.html#MAV_DATA_STREAM)

Estos son definidos por el protocolo Mavlink pero no tiene pq obedecerlos autopilotos individuales.  Ardupilot los enlaza dentro de grupos `SRx_*`. Estos pueden variar por vehículo. Y hay arrays dentro de los GCS_Mavlink.cpp de ardupilot.

| Value | `MAV_DATA_STREAM`                 | Grupo ArduPilot (`SRx_*`) | Mensajes incluidos (ArduPilot Copter 4.0)                                                                                                                                                                                                                                                                                                    |
| ----- | --------------------------------- | ------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 0     | `MAV_DATA_STREAM_ALL`             | _(todos)_                 | Activa todos los grupos (en la práctica, equivale a habilitar todos los `SRx_*` que existan en ese firmware/puerto).                                                                                                                                                                                                                         |
| 1     | `MAV_DATA_STREAM_RAW_SENSORS`     | `SRx_RAW_SENS`            | `RAW_IMU`, `SCALED_IMU2`, `SCALED_IMU3`, `SCALED_PRESSURE`, `SCALED_PRESSURE2`, `SCALED_PRESSURE3`, `SENSOR_OFFSETS`                                                                                                                                                                                                                         |
| 2     | `MAV_DATA_STREAM_EXTENDED_STATUS` | `SRx_EXT_STAT`            | `SYS_STATUS`, `POWER_STATUS`, `MEMINFO`, `MISSION_CURRENT`, `GPS_RAW_INT`, `GPS_RTK`, `GPS2_RAW`, `GPS2_RTK`, `NAV_CONTROLLER_OUTPUT`, `FENCE_STATUS`, `POSITION_TARGET_GLOBAL_INT`                                                                                                                                                          |
| 3     | `MAV_DATA_STREAM_RC_CHANNELS`     | `SRx_RC_CHAN`             | `SERVO_OUTPUT_RAW`, `RC_CHANNELS`, `RC_CHANNELS_RAW` _(solo enlaces MAVLink1)_                                                                                                                                                                                                                                                               |
| 4     | `MAV_DATA_STREAM_RAW_CONTROLLER`  | `SRx_RAW_CTRL`            | **En Copter 4.0: “Not Used”** (no envía nada por este grupo en ese ejemplo).                                                                                                                                                                                                                                                                 |
| 6     | `MAV_DATA_STREAM_POSITION`        | `SRx_POSITION`            | `GLOBAL_POSITION_INT`, `LOCAL_POSITION_NED`                                                                                                                                                                                                                                                                                                  |
| 10    | `MAV_DATA_STREAM_EXTRA1`          | `SRx_EXTRA1`              | `ATTITUDE`, `SIMSTATE`, `AHRS2`, `AHRS3`, `PID_TUNING`                                                                                                                                                                                                                                                                                       |
| 11    | `MAV_DATA_STREAM_EXTRA2`          | `SRx_EXTRA2`              | `VFR_HUD`                                                                                                                                                                                                                                                                                                                                    |
| 12    | `MAV_DATA_STREAM_EXTRA3`          | `SRx_EXTRA3`              | `AHRS`, `HWSTATUS`, `SYSTEM_TIME`, `RANGEFINDER`, `DISTANCE_SENSOR`, `TERRAIN_REQUEST`, `BATTERY2` _(deprecated)_, `BATTERY_STATUS`, `MOUNT_STATUS`, `OPTICAL_FLOW`, `GIMBAL_REPORT`, `MAG_CAL_REPORT`, `MAG_CAL_PROGRESS`, `EKF_STATUS_REPORT`, `VIBRATION`, `RPM`, `ESC_TELEMETRY_1_TO_4`, `ESC_TELEMETRY_5_TO_8`, `ESC_TELEMETRY_9_TO_12` |


## Modos de envío de datos

Para poder realizar el envió de datos tengo que primero tener una conexión abierta y usar `drone.mav.lo_que_sea`. Con esto tengo ayuda de pymavlik para mandar las cosas.
#### Primer modo `_send()`
En este modo la idea principal es la de crear el mensaje y mandarlo de una. 
```python
# Ejemplo: Enviar un cambio de actitud
drone.mav.set_attitude_target_send(
    time_boot_ms, target_system, target_component,
    mask, q, body_roll_rate, body_pitch_rate, body_yaw_rate, thrust
)
```
Internamiente:
- Se valida que los campos y tipos de datos cumplan con la definicion del tipo de mensaje de mavlink en el XML.
- Se empaquetan las variables en bytes segun el protocolo del mensaje (Little Endian y eso)
- Añade el numero de secuencia, system IDs, crc
- llama a socket.sendto() para empujar los bytes al buffer del kernel
#### Opcion dos `_encode()`
Esta es otra opcion, donde primero lo que hago es crear el mensaje, para ello hago lo mismo que antes, pero en vez de poner el `_send()` lo que hago es poner un encode():
```python
# Crea el objeto, PERO NO LO ENVÍA
msg = drone.mav.set_attitude_target_encode(
    time_boot_ms, target_system, target_component,
    mask, q, body_roll_rate, body_pitch_rate, body_yaw_rate, thrust
)

# Ahora 'msg' es un objeto Python que puedes inspeccionar
print(f"Voy a enviar esto: {msg.q}")
```
Luego lo que hago es enviar el mensaje, para ello:
```python
# Envía el objeto fabricado
drone.mav.send(msg)
```
De este modo tengo numerosas ventajas que me permiten principalmente, crear el mensaje, loggearlo y al final mandarlo.

## **Mensajes Importantes**

### 🫀 Mensaje **`HEARTBEAT`** (ID #0)
Es el mensaje bajo el cual se actualiza que el dron existe, si el mensaje no aparece se toma como que el dron se ha desconectado de la red. La cantidad de mensajes para considerar desconectado no está definido. Pero se dice que se haga con 4 o 5 mensajes perdidos. [Enlace](https://mavlink.io/en/services/heartbeat.html)
- Hay sistemas que puede que no envíen nada si no reciben un HEARTBEAT. Por eso la GCS ha de mandarlo también.
- No enviar un heartbeat cuando estas jodido.

**Define el estado global del sistema**, al enviar mucha información.

Este mensaje se envía un ritmo de 1 Hz. Y define el estado global del sistema.
```python
HEARTBEAT {
    # Tipo de vehículo: rover, plane, etc...
    # responde al tipo (MAV_TYPE) 
    uint8  type;
    
    # tipo de autopiloto
    # respoonde al tipo (MAV_AUTOPILOT)
    uint8  autopilot;
    
    # flags binario. Tipo (MAV_MODE_FLAG)
    # armado/desarmado, modo manual, guiado, etc... | Son 8 bits, 1 Byte
    # 0 = off y el 1 = ON
    uint8  base_mode;
		  
	# Es el modo de vuelo de Ardu, de pende del tipo Plane, Quad...
	# ‼️ NO TENGO A QUÉ MAPEA....
    uint32 custom_mode;
		  
    # estado general del sistema, BOOTING, STANDBY, ACTIVE, CRITICAL
    # se trata de un enum, (MAV_STATE)
    uint8  system_status;
	    - 0: UNINIT
	    - 1: BOOT,
	    - 2: CALIBRATING
	    - 3: STANDBY # todo OKA, esperando armado.
	    - 4: ACTIVE
	    - 5: CRITICAL
	    - 6: EMERGENCY
	    - 7: POWEROFF
	    
    # la version del protocolo, no la pone el user, la pone el protocolo
    uint8  mavlink_version;
}
```

Puedo ver las propiedades y capacidades de un autopiloto, solicitando el [AUTOPILOT_VERSION](https://mavlink.io/en/messages/common.html#AUTOPILOT_VERSION) con el [MAV_CMD_REQUEST_MESSAGE](https://mavlink.io/en/services/gimbal_v2.html#MAV_CMD_REQUEST_MESSAGE) method and for other components by requesting [COMPONENT_INFORMATION_BASIC](https://mavlink.io/en/messages/common.html#COMPONENT_INFORMATION_BASIC). This should normally be done on discovery of a new component, and the results cached.

##### MAV_TYPE
MAVLINK component type reported in HEARTBEAT message. Flight controllers must report the type of the vehicle on which they are mounted (e.g. [MAV_TYPE_OCTOROTOR](https://mavlink.io/en/messages/common.html#MAV_TYPE_OCTOROTOR)). All other components must report a value appropriate for their type (e.g. a camera must use [MAV_TYPE_CAMERA](https://mavlink.io/en/messages/common.html#MAV_TYPE_CAMERA)).

| Value | Name                                                                                                                | Description                                                                                                                                                                                                                                                                                                                                                                                                   |
| ----- | ------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 0     | [MAV_TYPE_GENERIC](https://mavlink.io/en/messages/common.html#MAV_TYPE_GENERIC)                                     | Generic micro air vehicle                                                                                                                                                                                                                                                                                                                                                                                     |
| 1     | [MAV_TYPE_FIXED_WING](https://mavlink.io/en/messages/common.html#MAV_TYPE_FIXED_WING)                               | Fixed wing aircraft.                                                                                                                                                                                                                                                                                                                                                                                          |
| 2     | [MAV_TYPE_QUADROTOR](https://mavlink.io/en/messages/common.html#MAV_TYPE_QUADROTOR)                                 | Quadrotor                                                                                                                                                                                                                                                                                                                                                                                                     |
| 3     | [MAV_TYPE_COAXIAL](https://mavlink.io/en/messages/common.html#MAV_TYPE_COAXIAL)                                     | Coaxial helicopter                                                                                                                                                                                                                                                                                                                                                                                            |
| 4     | [MAV_TYPE_HELICOPTER](https://mavlink.io/en/messages/common.html#MAV_TYPE_HELICOPTER)                               | Normal helicopter with tail rotor.                                                                                                                                                                                                                                                                                                                                                                            |
| 5     | [MAV_TYPE_ANTENNA_TRACKER](https://mavlink.io/en/messages/common.html#MAV_TYPE_ANTENNA_TRACKER)                     | Ground installation                                                                                                                                                                                                                                                                                                                                                                                           |
| 6     | [MAV_TYPE_GCS](https://mavlink.io/en/messages/common.html#MAV_TYPE_GCS)                                             | Operator control unit / ground control station                                                                                                                                                                                                                                                                                                                                                                |
| 7     | [MAV_TYPE_AIRSHIP](https://mavlink.io/en/messages/common.html#MAV_TYPE_AIRSHIP)                                     | Airship, controlled                                                                                                                                                                                                                                                                                                                                                                                           |
| 8     | [MAV_TYPE_FREE_BALLOON](https://mavlink.io/en/messages/common.html#MAV_TYPE_FREE_BALLOON)                           | Free balloon, uncontrolled                                                                                                                                                                                                                                                                                                                                                                                    |
| 9     | [MAV_TYPE_ROCKET](https://mavlink.io/en/messages/common.html#MAV_TYPE_ROCKET)                                       | Rocket                                                                                                                                                                                                                                                                                                                                                                                                        |
| 10    | [MAV_TYPE_GROUND_ROVER](https://mavlink.io/en/messages/common.html#MAV_TYPE_GROUND_ROVER)                           | Ground rover                                                                                                                                                                                                                                                                                                                                                                                                  |
| 11    | [MAV_TYPE_SURFACE_BOAT](https://mavlink.io/en/messages/common.html#MAV_TYPE_SURFACE_BOAT)                           | Surface vessel, boat, ship                                                                                                                                                                                                                                                                                                                                                                                    |
| 12    | [MAV_TYPE_SUBMARINE](https://mavlink.io/en/messages/common.html#MAV_TYPE_SUBMARINE)                                 | Submarine                                                                                                                                                                                                                                                                                                                                                                                                     |
| 13    | [MAV_TYPE_HEXAROTOR](https://mavlink.io/en/messages/common.html#MAV_TYPE_HEXAROTOR)                                 | Hexarotor                                                                                                                                                                                                                                                                                                                                                                                                     |
| 14    | [MAV_TYPE_OCTOROTOR](https://mavlink.io/en/messages/common.html#MAV_TYPE_OCTOROTOR)                                 | Octorotor                                                                                                                                                                                                                                                                                                                                                                                                     |
| 15    | [MAV_TYPE_TRICOPTER](https://mavlink.io/en/messages/common.html#MAV_TYPE_TRICOPTER)                                 | Tricopter                                                                                                                                                                                                                                                                                                                                                                                                     |
| 16    | [MAV_TYPE_FLAPPING_WING](https://mavlink.io/en/messages/common.html#MAV_TYPE_FLAPPING_WING)                         | Flapping wing                                                                                                                                                                                                                                                                                                                                                                                                 |
| 17    | [MAV_TYPE_KITE](https://mavlink.io/en/messages/common.html#MAV_TYPE_KITE)                                           | Kite                                                                                                                                                                                                                                                                                                                                                                                                          |
| 18    | [MAV_TYPE_ONBOARD_CONTROLLER](https://mavlink.io/en/messages/common.html#MAV_TYPE_ONBOARD_CONTROLLER)               | Onboard companion controller                                                                                                                                                                                                                                                                                                                                                                                  |
| 19    | [MAV_TYPE_VTOL_TAILSITTER_DUOROTOR](https://mavlink.io/en/messages/common.html#MAV_TYPE_VTOL_TAILSITTER_DUOROTOR)   | Two-rotor Tailsitter VTOL that additionally uses control surfaces in vertical operation. Note, value previously named [MAV_TYPE_VTOL_DUOROTOR](https://mavlink.io/en/messages/common.html#MAV_TYPE_VTOL_DUOROTOR).                                                                                                                                                                                            |
| 20    | [MAV_TYPE_VTOL_TAILSITTER_QUADROTOR](https://mavlink.io/en/messages/common.html#MAV_TYPE_VTOL_TAILSITTER_QUADROTOR) | Quad-rotor Tailsitter VTOL using a V-shaped quad config in vertical operation. Note: value previously named [MAV_TYPE_VTOL_QUADROTOR](https://mavlink.io/en/messages/common.html#MAV_TYPE_VTOL_QUADROTOR).                                                                                                                                                                                                    |
| 21    | [MAV_TYPE_VTOL_TILTROTOR](https://mavlink.io/en/messages/common.html#MAV_TYPE_VTOL_TILTROTOR)                       | Tiltrotor VTOL. Fuselage and wings stay (nominally) horizontal in all flight phases. It able to tilt (some) rotors to provide thrust in cruise flight.                                                                                                                                                                                                                                                        |
| 22    | [MAV_TYPE_VTOL_FIXEDROTOR](https://mavlink.io/en/messages/common.html#MAV_TYPE_VTOL_FIXEDROTOR)                     | VTOL with separate fixed rotors for hover and cruise flight. Fuselage and wings stay (nominally) horizontal in all flight phases.                                                                                                                                                                                                                                                                             |
| 23    | [MAV_TYPE_VTOL_TAILSITTER](https://mavlink.io/en/messages/common.html#MAV_TYPE_VTOL_TAILSITTER)                     | Tailsitter VTOL. Fuselage and wings orientation changes depending on flight phase: vertical for hover, horizontal for cruise. Use more specific VTOL [MAV_TYPE_VTOL_TAILSITTER_DUOROTOR](https://mavlink.io/en/messages/common.html#MAV_TYPE_VTOL_TAILSITTER_DUOROTOR) or [MAV_TYPE_VTOL_TAILSITTER_QUADROTOR](https://mavlink.io/en/messages/common.html#MAV_TYPE_VTOL_TAILSITTER_QUADROTOR) if appropriate. |
| 24    | [MAV_TYPE_VTOL_TILTWING](https://mavlink.io/en/messages/common.html#MAV_TYPE_VTOL_TILTWING)                         | Tiltwing VTOL. Fuselage stays horizontal in all flight phases. The whole wing, along with any attached engine, can tilt between vertical and horizontal mode.                                                                                                                                                                                                                                                 |
| 25    | [MAV_TYPE_VTOL_RESERVED5](https://mavlink.io/en/messages/common.html#MAV_TYPE_VTOL_RESERVED5)                       | VTOL reserved 5                                                                                                                                                                                                                                                                                                                                                                                               |
| 26    | [MAV_TYPE_GIMBAL](https://mavlink.io/en/messages/common.html#MAV_TYPE_GIMBAL)                                       | Gimbal                                                                                                                                                                                                                                                                                                                                                                                                        |
| 27    | [MAV_TYPE_ADSB](https://mavlink.io/en/messages/common.html#MAV_TYPE_ADSB)                                           | ADSB system                                                                                                                                                                                                                                                                                                                                                                                                   |
| 28    | [MAV_TYPE_PARAFOIL](https://mavlink.io/en/messages/common.html#MAV_TYPE_PARAFOIL)                                   | Steerable, nonrigid airfoil                                                                                                                                                                                                                                                                                                                                                                                   |
| 29    | [MAV_TYPE_DODECAROTOR](https://mavlink.io/en/messages/common.html#MAV_TYPE_DODECAROTOR)                             | Dodecarotor                                                                                                                                                                                                                                                                                                                                                                                                   |
| 30    | [MAV_TYPE_CAMERA](https://mavlink.io/en/messages/common.html#MAV_TYPE_CAMERA)                                       | Camera                                                                                                                                                                                                                                                                                                                                                                                                        |
| 31    | [MAV_TYPE_CHARGING_STATION](https://mavlink.io/en/messages/common.html#MAV_TYPE_CHARGING_STATION)                   | Charging station                                                                                                                                                                                                                                                                                                                                                                                              |
| 32    | [MAV_TYPE_FLARM](https://mavlink.io/en/messages/common.html#MAV_TYPE_FLARM)                                         | FLARM collision avoidance system                                                                                                                                                                                                                                                                                                                                                                              |
| 33    | [MAV_TYPE_SERVO](https://mavlink.io/en/messages/common.html#MAV_TYPE_SERVO)                                         | Servo                                                                                                                                                                                                                                                                                                                                                                                                         |
| 34    | [MAV_TYPE_ODID](https://mavlink.io/en/messages/common.html#MAV_TYPE_ODID)                                           | Open Drone ID. See [https://mavlink.io/en/services/opendroneid.html](https://mavlink.io/en/services/opendroneid.html).                                                                                                                                                                                                                                                                                        |
| 35    | [MAV_TYPE_DECAROTOR](https://mavlink.io/en/messages/common.html#MAV_TYPE_DECAROTOR)                                 | Decarotor                                                                                                                                                                                                                                                                                                                                                                                                     |
| 36    | [MAV_TYPE_BATTERY](https://mavlink.io/en/messages/common.html#MAV_TYPE_BATTERY)                                     | Battery                                                                                                                                                                                                                                                                                                                                                                                                       |
| 37    | [MAV_TYPE_PARACHUTE](https://mavlink.io/en/messages/common.html#MAV_TYPE_PARACHUTE)                                 | Parachute                                                                                                                                                                                                                                                                                                                                                                                                     |
| 38    | [MAV_TYPE_LOG](https://mavlink.io/en/messages/common.html#MAV_TYPE_LOG)                                             | Log                                                                                                                                                                                                                                                                                                                                                                                                           |
| 39    | [MAV_TYPE_OSD](https://mavlink.io/en/messages/common.html#MAV_TYPE_OSD)                                             | OSD                                                                                                                                                                                                                                                                                                                                                                                                           |
| 40    | [MAV_TYPE_IMU](https://mavlink.io/en/messages/common.html#MAV_TYPE_IMU)                                             | IMU                                                                                                                                                                                                                                                                                                                                                                                                           |
| 41    | [MAV_TYPE_GPS](https://mavlink.io/en/messages/common.html#MAV_TYPE_GPS)                                             | GPS                                                                                                                                                                                                                                                                                                                                                                                                           |
| 42    | [MAV_TYPE_WINCH](https://mavlink.io/en/messages/common.html#MAV_TYPE_WINCH)                                         | Winch                                                                                                                                                                                                                                                                                                                                                                                                         |
| 43    | [MAV_TYPE_GENERIC_MULTIROTOR](https://mavlink.io/en/messages/common.html#MAV_TYPE_GENERIC_MULTIROTOR)               | Generic multirotor that does not fit into a specific type or whose type is unknown                                                                                                                                                                                                                                                                                                                            |
| 44    | [MAV_TYPE_ILLUMINATOR](https://mavlink.io/en/messages/common.html#MAV_TYPE_ILLUMINATOR)                             | Illuminator. An illuminator is a light source that is used for lighting up dark areas external to the system: e.g. a torch or searchlight (as opposed to a light source for illuminating the system itself, e.g. an indicator light).                                                                                                                                                                         |
| 45    | [MAV_TYPE_SPACECRAFT_ORBITER](https://mavlink.io/en/messages/common.html#MAV_TYPE_SPACECRAFT_ORBITER)               | Orbiter spacecraft. Includes satellites orbiting terrestrial and extra-terrestrial bodies. Follows NASA Spacecraft Classification.                                                                                                                                                                                                                                                                            |
| 46    | [MAV_TYPE_GROUND_QUADRUPED](https://mavlink.io/en/messages/common.html#MAV_TYPE_GROUND_QUADRUPED)                   | A generic four-legged ground vehicle (e.g., a robot dog).                                                                                                                                                                                                                                                                                                                                                     |
| 47    | [MAV_TYPE_VTOL_GYRODYNE](https://mavlink.io/en/messages/common.html#MAV_TYPE_VTOL_GYRODYNE)                         | VTOL hybrid of helicopter and autogyro. It has a main rotor for lift and separate propellers for forward flight. The rotor must be powered for hover but can autorotate in cruise flight. See: [https://en.wikipedia.org/wiki/Gyrodyne](https://en.wikipedia.org/wiki/Gyrodyne)                                                                                                                               |
| 48    | [MAV_TYPE_GRIPPER](https://mavlink.io/en/messages/common.html#MAV_TYPE_GRIPPER)                                     | Gripper                                                                                                                                                                                                                                                                                                                                                                                                       |
| 49    | [MAV_TYPE_RADIO](https://mavlink.io/en/messages/common.html#MAV_TYPE_RADIO)                                         | Radio                                                                                                                                                                                                                                                                                                                                                                                                         |

##### MAV_AUTOPILOT
Micro air vehicle / autopilot classes. This identifies the individual model.

| Value | Name                                                                                                                                                                | Description                                                                                 |
| ----- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------- |
| 0     | [MAV_AUTOPILOT_GENERIC](https://mavlink.io/en/messages/common.html#MAV_AUTOPILOT_GENERIC)                                                                           | Generic autopilot, full support for everything                                              |
| 1     | [MAV_AUTOPILOT_RESERVED](https://mavlink.io/en/messages/common.html#MAV_AUTOPILOT_RESERVED)                                                                         | Reserved for future use.                                                                    |
| 2     | [MAV_AUTOPILOT_SLUGS](https://mavlink.io/en/messages/common.html#MAV_AUTOPILOT_SLUGS)                                                                               | SLUGS autopilot, [http://slugsuav.soe.ucsc.edu](http://slugsuav.soe.ucsc.edu/)              |
| 3     | [MAV_AUTOPILOT_ARDUPILOTMEGA](https://mavlink.io/en/messages/common.html#MAV_AUTOPILOT_ARDUPILOTMEGA)                                                               | ArduPilot - Plane/Copter/Rover/Sub/Tracker, [https://ardupilot.org](https://ardupilot.org/) |
| 4     | [MAV_AUTOPILOT_OPENPILOT](https://mavlink.io/en/messages/common.html#MAV_AUTOPILOT_OPENPILOT)                                                                       | OpenPilot, [http://openpilot.org](http://openpilot.org/)                                    |
| 5     | [MAV_AUTOPILOT_GENERIC_WAYPOINTS_ONLY](https://mavlink.io/en/messages/common.html#MAV_AUTOPILOT_GENERIC_WAYPOINTS_ONLY)                                             | Generic autopilot only supporting simple waypoints                                          |
| 6     | [MAV_AUTOPILOT_GENERIC_WAYPOINTS_AND_SIMPLE_NAVIGATION_ONLY](https://mavlink.io/en/messages/common.html#MAV_AUTOPILOT_GENERIC_WAYPOINTS_AND_SIMPLE_NAVIGATION_ONLY) | Generic autopilot supporting waypoints and other simple navigation commands                 |
| 7     | [MAV_AUTOPILOT_GENERIC_MISSION_FULL](https://mavlink.io/en/messages/common.html#MAV_AUTOPILOT_GENERIC_MISSION_FULL)                                                 | Generic autopilot supporting the full mission command set                                   |
| 8     | [MAV_AUTOPILOT_INVALID](https://mavlink.io/en/messages/common.html#MAV_AUTOPILOT_INVALID)                                                                           | No valid autopilot, e.g. a GCS or other MAVLink component                                   |
| 9     | [MAV_AUTOPILOT_PPZ](https://mavlink.io/en/messages/common.html#MAV_AUTOPILOT_PPZ)                                                                                   | PPZ UAV - [http://nongnu.org/paparazzi](http://nongnu.org/paparazzi)                        |
| 10    | [MAV_AUTOPILOT_UDB](https://mavlink.io/en/messages/common.html#MAV_AUTOPILOT_UDB)                                                                                   | UAV Dev Board                                                                               |
| 11    | [MAV_AUTOPILOT_FP](https://mavlink.io/en/messages/common.html#MAV_AUTOPILOT_FP)                                                                                     | FlexiPilot                                                                                  |
| 12    | [MAV_AUTOPILOT_PX4](https://mavlink.io/en/messages/common.html#MAV_AUTOPILOT_PX4)                                                                                   | PX4 Autopilot - [http://px4.io/](http://px4.io/)                                            |
| 13    | [MAV_AUTOPILOT_SMACCMPILOT](https://mavlink.io/en/messages/common.html#MAV_AUTOPILOT_SMACCMPILOT)                                                                   | SMACCMPilot - [http://smaccmpilot.org](http://smaccmpilot.org/)                             |
| 14    | [MAV_AUTOPILOT_AUTOQUAD](https://mavlink.io/en/messages/common.html#MAV_AUTOPILOT_AUTOQUAD)                                                                         | AutoQuad -- [http://autoquad.org](http://autoquad.org/)                                     |
| 15    | [MAV_AUTOPILOT_ARMAZILA](https://mavlink.io/en/messages/common.html#MAV_AUTOPILOT_ARMAZILA)                                                                         | Armazila -- [http://armazila.com](http://armazila.com/)                                     |
| 16    | [MAV_AUTOPILOT_AEROB](https://mavlink.io/en/messages/common.html#MAV_AUTOPILOT_AEROB)                                                                               | Aerob -- [http://aerob.ru](http://aerob.ru/)                                                |
| 17    | [MAV_AUTOPILOT_ASLUAV](https://mavlink.io/en/messages/common.html#MAV_AUTOPILOT_ASLUAV)                                                                             | ASLUAV autopilot -- [http://www.asl.ethz.ch](http://www.asl.ethz.ch/)                       |
| 18    | [MAV_AUTOPILOT_SMARTAP](https://mavlink.io/en/messages/common.html#MAV_AUTOPILOT_SMARTAP)                                                                           | SmartAP Autopilot - [http://sky-drones.com](http://sky-drones.com/)                         |
| 19    | [MAV_AUTOPILOT_AIRRAILS](https://mavlink.io/en/messages/common.html#MAV_AUTOPILOT_AIRRAILS)                                                                         | AirRails - [http://uaventure.com](http://uaventure.com/)                                    |
| 20    | [MAV_AUTOPILOT_REFLEX](https://mavlink.io/en/messages/common.html#MAV_AUTOPILOT_REFLEX)                                                                             | Fusion Reflex - [https://fusion.engineering](https://fusion.engineering/)                   |

##### MAV_MODE_FLAG
(Bitmask) These flags encode the MAV mode, see [MAV_MODE](https://mavlink.io/en/messages/common.html#MAV_MODE) enum for useful combinations.

| Value | Name                                                                                                                | Description                                                                                                                                                                                                                                                                                                                                                                                                                                    |
| ----- | ------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1     | [MAV_MODE_FLAG_CUSTOM_MODE_ENABLED](https://mavlink.io/en/messages/common.html#MAV_MODE_FLAG_CUSTOM_MODE_ENABLED)   | 0b00000001 system-specific custom mode is enabled. When using this flag to enable a custom mode all other flags should be ignored.                                                                                                                                                                                                                                                                                                             |
| 2     | [MAV_MODE_FLAG_TEST_ENABLED](https://mavlink.io/en/messages/common.html#MAV_MODE_FLAG_TEST_ENABLED)                 | 0b00000010 system has a test mode enabled. This flag is intended for temporary system tests and should not be used for stable implementations.                                                                                                                                                                                                                                                                                                 |
| 4     | [MAV_MODE_FLAG_AUTO_ENABLED](https://mavlink.io/en/messages/common.html#MAV_MODE_FLAG_AUTO_ENABLED)                 | 0b00000100 autonomous mode enabled, system finds its own goal positions. Guided flag can be set or not, depends on the actual implementation.                                                                                                                                                                                                                                                                                                  |
| 8     | [MAV_MODE_FLAG_GUIDED_ENABLED](https://mavlink.io/en/messages/common.html#MAV_MODE_FLAG_GUIDED_ENABLED)             | 0b00001000 guided mode enabled, system flies waypoints / mission items.                                                                                                                                                                                                                                                                                                                                                                        |
| 16    | [MAV_MODE_FLAG_STABILIZE_ENABLED](https://mavlink.io/en/messages/common.html#MAV_MODE_FLAG_STABILIZE_ENABLED)       | 0b00010000 system stabilizes electronically its attitude (and optionally position). It needs however further control inputs to move around.                                                                                                                                                                                                                                                                                                    |
| 32    | [MAV_MODE_FLAG_HIL_ENABLED](https://mavlink.io/en/messages/common.html#MAV_MODE_FLAG_HIL_ENABLED)                   | 0b00100000 hardware in the loop simulation. All motors / actuators are blocked, but internal software is full operational.                                                                                                                                                                                                                                                                                                                     |
| 64    | [MAV_MODE_FLAG_MANUAL_INPUT_ENABLED](https://mavlink.io/en/messages/common.html#MAV_MODE_FLAG_MANUAL_INPUT_ENABLED) | 0b01000000 remote control input is enabled.                                                                                                                                                                                                                                                                                                                                                                                                    |
| 128   | [MAV_MODE_FLAG_SAFETY_ARMED](https://mavlink.io/en/messages/common.html#MAV_MODE_FLAG_SAFETY_ARMED)                 | 0b10000000 MAV safety set to armed. Motors are enabled / running / can start. Ready to fly. Additional note: this flag is to be ignore when sent in the command [MAV_CMD_DO_SET_MODE](https://mavlink.io/en/messages/common.html#MAV_CMD_DO_SET_MODE) and [MAV_CMD_COMPONENT_ARM_DISARM](https://mavlink.io/en/messages/common.html#MAV_CMD_COMPONENT_ARM_DISARM) shall be used instead. The flag can still be used to report the armed state. |


### ❤️ Mensaje  `SYS_STATUS` (ID #1)
Manda la información sobre el estado de los sensores y subsistemas y algunas estadísticas más.

Es un mensaje bastante tocho la verdad.

```python
SYS_STATUS = {
	
	# bitmap showing which controllers and sensors are there
	# valores en (MAV_SYS_STATUS_SENSOR)
	onboard_control_sensors_present (uint32_t)
		- 0: no presente
		- 1: presente
	
	# mismo bitmap, pero dice cuales estan conectados, (MAV_SYS_STATUS_SENSOR)
	onboard_control_sensors_enabled (uint32_t)
		- 0: desactivado
		- 1: activado
	
	# mismo bitmap, dice cuales tienen un error y cuales healthy, (MAV_SYS_STATUS_SENSOR)
	onboard_control_sensors_health (uint32_t)
		- 0: error
		- 1: healthy
	
	# máximo uso en porcentaje del mainloop time (d%)
	# entre 0-1000, deberia siempre ser menor a 1000
	# hay que pasarlo a 0-100%
	load (uint16_t)
	
	###############################################################
	######### SON DATOS LEGACY, es mejor usar BATTERY_STATUS
	
	# En (mV), es el voltage de la batería.
	# si es UINT16_MAX: el voltaje no se manda por ardu
	voltage_battery (uint16_t)
	
	# En (cA), mismo que antes. Es -1 si no se manda
	current_battery (int16_t)
	
	# En (%), Battery energy remaining. Es -1 si no se manda
	battery_remaining (int8_t)
	
	###############################################################
	
	# En (c%), comms drop rate (UART, I2C, SPI, CAN). 
	# Dropped packets on all links (packets corrupted on reception)
	drop_rate_comm (uint16_t)
	
	# Comms Errors (UART, I2C, SPI, CAN). 
	# Dropped packets on all links (packets corrupted on reception)
	errors_comm (uint16_t)
	
	# Autopilot-specific errors
	errors_count1 (uint16_t)
	
	# Autopilot-specific errors
	errors_count2 (uint16_t)
	
	# Autopilot-specific errors
	errors_count3 (uint16_t)
	
	# Autopilot-specific errors
	errors_count4 (uint16_t)
	
	# Existe una extensión para sensores cuando tengo más sensores
	# apenas se usa.
}
```

##### MAV_SYS_STATUS_SENSOR
(Bitmask) These encode the sensors whose status is sent as part of the [SYS_STATUS](https://mavlink.io/en/messages/common.html#SYS_STATUS) message.

| Value      | Name                                                                                                                                    | Description                                                                                                                     |
| ---------- | --------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------- |
| 1          | [MAV_SYS_STATUS_SENSOR_3D_GYRO](https://mavlink.io/en/messages/common.html#MAV_SYS_STATUS_SENSOR_3D_GYRO)                               | 0x01 3D gyro                                                                                                                    |
| 2          | [MAV_SYS_STATUS_SENSOR_3D_ACCEL](https://mavlink.io/en/messages/common.html#MAV_SYS_STATUS_SENSOR_3D_ACCEL)                             | 0x02 3D accelerometer                                                                                                           |
| 4          | [MAV_SYS_STATUS_SENSOR_3D_MAG](https://mavlink.io/en/messages/common.html#MAV_SYS_STATUS_SENSOR_3D_MAG)                                 | 0x04 3D magnetometer                                                                                                            |
| 8          | [MAV_SYS_STATUS_SENSOR_ABSOLUTE_PRESSURE](https://mavlink.io/en/messages/common.html#MAV_SYS_STATUS_SENSOR_ABSOLUTE_PRESSURE)           | 0x08 absolute pressure                                                                                                          |
| 16         | [MAV_SYS_STATUS_SENSOR_DIFFERENTIAL_PRESSURE](https://mavlink.io/en/messages/common.html#MAV_SYS_STATUS_SENSOR_DIFFERENTIAL_PRESSURE)   | 0x10 differential pressure                                                                                                      |
| 32         | [MAV_SYS_STATUS_SENSOR_GPS](https://mavlink.io/en/messages/common.html#MAV_SYS_STATUS_SENSOR_GPS)                                       | 0x20 GPS                                                                                                                        |
| 64         | [MAV_SYS_STATUS_SENSOR_OPTICAL_FLOW](https://mavlink.io/en/messages/common.html#MAV_SYS_STATUS_SENSOR_OPTICAL_FLOW)                     | 0x40 optical flow                                                                                                               |
| 128        | [MAV_SYS_STATUS_SENSOR_VISION_POSITION](https://mavlink.io/en/messages/common.html#MAV_SYS_STATUS_SENSOR_VISION_POSITION)               | 0x80 computer vision position                                                                                                   |
| 256        | [MAV_SYS_STATUS_SENSOR_LASER_POSITION](https://mavlink.io/en/messages/common.html#MAV_SYS_STATUS_SENSOR_LASER_POSITION)                 | 0x100 laser based position                                                                                                      |
| 512        | [MAV_SYS_STATUS_SENSOR_EXTERNAL_GROUND_TRUTH](https://mavlink.io/en/messages/common.html#MAV_SYS_STATUS_SENSOR_EXTERNAL_GROUND_TRUTH)   | 0x200 external ground truth (Vicon or Leica)                                                                                    |
| 1024       | [MAV_SYS_STATUS_SENSOR_ANGULAR_RATE_CONTROL](https://mavlink.io/en/messages/common.html#MAV_SYS_STATUS_SENSOR_ANGULAR_RATE_CONTROL)     | 0x400 3D angular rate control                                                                                                   |
| 2048       | [MAV_SYS_STATUS_SENSOR_ATTITUDE_STABILIZATION](https://mavlink.io/en/messages/common.html#MAV_SYS_STATUS_SENSOR_ATTITUDE_STABILIZATION) | 0x800 attitude stabilization                                                                                                    |
| 4096       | [MAV_SYS_STATUS_SENSOR_YAW_POSITION](https://mavlink.io/en/messages/common.html#MAV_SYS_STATUS_SENSOR_YAW_POSITION)                     | 0x1000 yaw position                                                                                                             |
| 8192       | [MAV_SYS_STATUS_SENSOR_Z_ALTITUDE_CONTROL](https://mavlink.io/en/messages/common.html#MAV_SYS_STATUS_SENSOR_Z_ALTITUDE_CONTROL)         | 0x2000 z/altitude control                                                                                                       |
| 16384      | [MAV_SYS_STATUS_SENSOR_XY_POSITION_CONTROL](https://mavlink.io/en/messages/common.html#MAV_SYS_STATUS_SENSOR_XY_POSITION_CONTROL)       | 0x4000 x/y position control                                                                                                     |
| 32768      | [MAV_SYS_STATUS_SENSOR_MOTOR_OUTPUTS](https://mavlink.io/en/messages/common.html#MAV_SYS_STATUS_SENSOR_MOTOR_OUTPUTS)                   | 0x8000 motor outputs / control                                                                                                  |
| 65536      | [MAV_SYS_STATUS_SENSOR_RC_RECEIVER](https://mavlink.io/en/messages/common.html#MAV_SYS_STATUS_SENSOR_RC_RECEIVER)                       | 0x10000 RC receiver                                                                                                             |
| 131072     | [MAV_SYS_STATUS_SENSOR_3D_GYRO2](https://mavlink.io/en/messages/common.html#MAV_SYS_STATUS_SENSOR_3D_GYRO2)                             | 0x20000 2nd 3D gyro                                                                                                             |
| 262144     | [MAV_SYS_STATUS_SENSOR_3D_ACCEL2](https://mavlink.io/en/messages/common.html#MAV_SYS_STATUS_SENSOR_3D_ACCEL2)                           | 0x40000 2nd 3D accelerometer                                                                                                    |
| 524288     | [MAV_SYS_STATUS_SENSOR_3D_MAG2](https://mavlink.io/en/messages/common.html#MAV_SYS_STATUS_SENSOR_3D_MAG2)                               | 0x80000 2nd 3D magnetometer                                                                                                     |
| 1048576    | [MAV_SYS_STATUS_GEOFENCE](https://mavlink.io/en/messages/common.html#MAV_SYS_STATUS_GEOFENCE)                                           | 0x100000 geofence                                                                                                               |
| 2097152    | [MAV_SYS_STATUS_AHRS](https://mavlink.io/en/messages/common.html#MAV_SYS_STATUS_AHRS)                                                   | 0x200000 AHRS subsystem health                                                                                                  |
| 4194304    | [MAV_SYS_STATUS_TERRAIN](https://mavlink.io/en/messages/common.html#MAV_SYS_STATUS_TERRAIN)                                             | 0x400000 Terrain subsystem health                                                                                               |
| 8388608    | [MAV_SYS_STATUS_REVERSE_MOTOR](https://mavlink.io/en/messages/common.html#MAV_SYS_STATUS_REVERSE_MOTOR)                                 | 0x800000 Motors are reversed                                                                                                    |
| 16777216   | [MAV_SYS_STATUS_LOGGING](https://mavlink.io/en/messages/common.html#MAV_SYS_STATUS_LOGGING)                                             | 0x1000000 Logging                                                                                                               |
| 33554432   | [MAV_SYS_STATUS_SENSOR_BATTERY](https://mavlink.io/en/messages/common.html#MAV_SYS_STATUS_SENSOR_BATTERY)                               | 0x2000000 Battery                                                                                                               |
| 67108864   | [MAV_SYS_STATUS_SENSOR_PROXIMITY](https://mavlink.io/en/messages/common.html#MAV_SYS_STATUS_SENSOR_PROXIMITY)                           | 0x4000000 Proximity                                                                                                             |
| 134217728  | [MAV_SYS_STATUS_SENSOR_SATCOM](https://mavlink.io/en/messages/common.html#MAV_SYS_STATUS_SENSOR_SATCOM)                                 | 0x8000000 Satellite Communication                                                                                               |
| 268435456  | [MAV_SYS_STATUS_PREARM_CHECK](https://mavlink.io/en/messages/common.html#MAV_SYS_STATUS_PREARM_CHECK)                                   | 0x10000000 pre-arm check status. Always healthy when armed                                                                      |
| 536870912  | [MAV_SYS_STATUS_OBSTACLE_AVOIDANCE](https://mavlink.io/en/messages/common.html#MAV_SYS_STATUS_OBSTACLE_AVOIDANCE)                       | 0x20000000 Avoidance/collision prevention                                                                                       |
| 1073741824 | [MAV_SYS_STATUS_SENSOR_PROPULSION](https://mavlink.io/en/messages/common.html#MAV_SYS_STATUS_SENSOR_PROPULSION)                         | 0x40000000 propulsion (actuator, esc, motor or propellor)                                                                       |
| 2147483648 | [MAV_SYS_STATUS_EXTENSION_USED](https://mavlink.io/en/messages/common.html#MAV_SYS_STATUS_EXTENSION_USED)                               | 0x80000000 Extended bit-field are used for further sensor status bits (needs to be set in onboard_control_sensors_present only) |


### 🧠 Mensaje **`STATUSTEXT`** (ID #253)
Es uno de los mensajes más importantes, estos son los que aparecen en la parte de `Messages` de MissionPlanner y sitios así. 

Manda los problemas que tiene el avión de forma legible en caracteres ASCII.

```python
STATUS_TEXT = {
	# este usa los niveles estandar de syslog
	severity (uint8_t):
		- MAV_SEVERITY_EMERGENCY (0) # Panic mode, unusable
		- MAV_SEVERITY_ALERT (1) # accion requerida, erroe en sistema no crítico
	    - MAV_SEVERITY_CRITICAL (2): # Crítico fallo severo en un sistema principal
	    - MAV_SEVERITY_ERROR (3) # Error en sistemas secundarios o redundantes
	    - MAV_SEVERITY_WARNING (4) # Advertencia (ej. Batería baja), posible error a futuro si no se hace algo
	    - MAV_SEVERITY_NOTICE (5) # Evento importante pero no da error
	    - MAV_SEVERITY_INFO (6) # Información normal (ej. "Modo cambiado a AUTO").
		- MAV_SEVERITY_DEBUG (7): Depuración
	
	# este es el mensaje en sí. Si el mensajes es más largo de 50 char se manda en varios paquetes partido (No es común)
	text (char[50])
	# es el id (unique, opaque) del status message. Se usa para reconstruirlo
	id++ (uint16_t):
		- (0): En este caso es el único de la secuencia
	# la secuencia del chunk, se empieza desde 0
	chunk_seq (uint8_t)
		- (Null): si viene con un caracter null entoces es el útimo chunk.
}
```

### 🔋 Mensaje  `BATTERY_STATUS` (ID #147)

Este es el mensaje principal para obtener los datos reales de la batería. Las baterías inteligentes pueden también mandar `BATTERY_INFO`.

```python
BATTERY_STATUS {
	# ID de la batería si hay varias
	# Messages with same value are from the same source (instance).
    uint8  id;
    
    # enum de MAV_BATTERY_FUNCTION
    # es la funcion que tiene esta batería
    uint8  battery_function;
	    - 0: MAV_BATTERY_FUNCTION_UNKNOWN # battery funcion is unkonw
	    - 1: MAV_BATTERY_FUNCTION_ALL # soporta todo los sistemas de vuelo
	    - 2: MAV_BATTERY_FUNCTION_PROPULSION # batt para el sistema de propulsion
	    - 3: MAV_BATTERY_FUNCTION_AVIONICS # bateria de avionica
	    - 4: MAV_BATTERY_FUNCTION_PAYLOAD # bateria del payload
	
	# química de la batería (lipo, li-on ,etc...)
	# enum de MAV_BATTERY_TYPE
    uint8  type;
	    - 0: MAV_BATTERY_TYPE_UNKNOWN
	    - 1: MAV_BATTERY_TYPE_LIPO
	    - 2: MAV_BATTERY_TYPE_LIFE
	    - 3: MAV_BATTERY_TYPE_LION
	    - 4: MAV_BATTERY_TYPE_NIMH
    
    # temperatura en centi-grados celsius (cdegC) de la batt
    # Si no se conoce se usa INT16_MAX
    int16  temperature;
	
	# voltaje por celda en (mV), del 1 al 10, se pueden usar más celdas con voltages_ext para celdas 11-14
	# Cells in this field above the valid cell count for this battery should have the UINT16_MAX value
	uint16 voltages[10];
    
    # corriente instantánea (cA)
    # -1: autopilot no da el valor
    int16  current_battery;
    
	# mah consumidos desde el arranque, -1 no da valor
    int32  current_consumed;
    
    # energía en hecto-joules (hJ), -1 no da valor
    int32  energy_consumed;
        
    # porcentaje estimado, del 0 al 100 (%), -1 no da valor
    int8   battery_remaining;
}
```

Sobre el tema de los voltages = explicación tocha sobre cómo se mandan los valores de medida de las celdas: [Enlace](https://mavlink.io/en/messages/common.html#MAV_MODE_FLAG:~:text=Battery%20voltage%20of,2%20*%20(UINT16_MAX%20%2D%201).)

Hay muchos más estados de la batería, pero no conviene de momento mirarlos para simplificar: [Enlace](https://mavlink.io/en/messages/common.html#MAV_MODE_FLAG)
- Ya los miraré cuando tenga un programa más funcional para el logging y diagnóstico.


## 🛰️ Mensajes sobre GPS
### 🛰️ Mensaje  `GPS_RAW_INT` (ID #24)
Me da la posición, tal y cómo lo devuelve el GPS. No es la estimación global de posición del sistema sino los valores RAW del GPS. 

Puedo sacar cosas como fix, sats, hdop/vdop del GPS. Bueno para depuerar.

```python

```

### 🛰️ Mensaje  `GLOBAL_POSITION_INT` (ID #24)
Me da la posición que está manejando el autopiloto que usa el autopiloto para navegar. Tiene en cuenta las estimaciones de inercia, etc.. La estimación final del EFK.

```python

```













## 🎨 La Paleta de Colores (Códigos ANSI) 
En Linux y la mayoría de consolas modernas, los colores se consiguen imprimiendo caracteres especiales "invisibles" antes de tu texto. Se llaman **Secuencias de Escape ANSI**.

Para usarlos en Python, simplemente los concatenas a tu string (ej. `ROJO + "Texto" + RESET`).

Aquí tienes los códigos para una **GCS (Estación de Control)**

| **Color**     | **Código** | **Uso sugerido en Drones**                                                      |
| ------------- | ---------- | ------------------------------------------------------------------------------- |
| **Verde**     | `\033[92m` | Estados seguros: `ARMED`, `GPS FIX`, Batería > 50%.                             |
| **Amarillo**  | `\033[93m` | Advertencias: `LOW BATTERY`, `NO GPS`, Modo `MANUAL`.                           |
| **Rojo**      | `\033[91m` | Peligro/Crítico: `FAILSAFE`, `DISARMED`, Errores de conexión.                   |
| **Cyan/Azul** | `\033[96m` | Información neutra: Altitud, Velocidad, Identificadores.                        |
| **Reset**     | `\033[0m`  | **¡Importante!** Úsalo al final de cada print para no "pintar" toda la consola. |

## ‼️Cómo leer un flag binario
FLAG BINARIO: un sólo número donde cada bit significa una cosa. Una gran forma de manejar estados en programación.

**Máscara de bits:** para trabajar con flags binarios se asignan potencias de 2. Esto asegura que cada valor ocupe una posición de bit única.

| **Estado**      | **Valor Decimal** | **Valor Binario** | **Posición del Bit** |
| --------------- | ----------------- | ----------------- | -------------------- |
| **Lectura**     | 1                 | `0001`            | Primer bit           |
| **Escritura**   | 2                 | `0010`            | Segundo bit          |
| **Ejecución**   | 4                 | `0100`            | Tercer bit           |
| **Eliminación** | 8                 | `1000`            | Cuarto bit           |
Ejemplo `base_mode = 0b10000001`
- En este caso se juntan varios estados combinados.

Para manipular los flags tengo que usar los operadores lógicos de bits
- **OR (`|`):** Se usa para **activar** un flag.
    - Ejemplo: `permisos = LECTURA | ESCRITURA;` (Resultado: `0011`)
- **AND (`&`):** Se usa para **verificar** si un flag está activo.
    - Ejemplo: `if (permisos & LECTURA)` devolverá verdadero si el bit de lectura está en 1.
- **XOR (`^`):** Se usa para **alternar** (toggle) un flag (si está activo lo apaga, y viceversa).
- **NOT (`~`):** Se usa para **invertir** todos los flags.

Para ello hay varias formas en python. Para ello hay que hacer un AND bit a bit.
```python
# opcion para leer el último bit
# con el operador AND. a la derecha pongo o la secuencia o el enum que corresponde
if base_mode & 0b10000000:
    print("ARMED")

# Opcion más legible
ARMED_FLAG = 1 << 7
if base_mode & ARMED_FLAG:
    print("ARMED)
    
# para leer el armado
ARMED = 128  # MAV_MODE_FLAG_SAFETY_ARMED

if (base_mode & ARMED) != 0:
    print("ARMED")
else:
    print("DISARMED")
    
    
# para hacer varios de golpe no sé cómo funciona esto....
# uso el operador AND
FLAGS = {
    1:   "CUSTOM_MODE_ENABLED",
    2:   "TEST_ENABLED",
    4:   "AUTO_ENABLED",
    8:   "GUIDED_ENABLED",
    16:  "STABILIZE_ENABLED",
    32:  "HIL_ENABLED",
    64:  "MANUAL_INPUT_ENABLED",
    128: "SAFETY_ARMED",
}

def decode_base_mode(base_mode):
    for bit, name in FLAGS.items():
	    if base_mode & bit:
		    return name

```
