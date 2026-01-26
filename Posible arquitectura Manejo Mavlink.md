---
banner: images/simacoda.png
banner-height: 210
banner-x: 57
banner-y: 48
content-start: 131
banner-radius: 3
---
Tengo que de algun modo diferenciar el front end del backend.

De momento de las cosas que controlo, debería de hacer el backend en python y el fronend en tkynter. Aunque claro, luego tendré que ver algún modo de enlacer los botones y cosas así.
- Es importante hacer el código en clases y modular
- No creo que sea necesario ROS o C++, con esto puedo conseguir lo mismo creo*. Aunque luego puedo migrar a C++ en un futuro.

## Cosas a mirar

1. Tengo que mirar para mi programa como hacer callbacks en python, porque ya existe una forma de hacerlo.
2. Tengo que seguir investigando sobre lecturas y cómo leer de una conexión, crear una clase que lo maneje, hilos en python, etc...

## 1. Ideas de la arquitectura

Dividida en varias secciones, que se ejecutan en hilos diferentes. Estos lo que hacen es manejar diferentes partes sin bloquear el código.

### 1.1 Version easy
Debería de tener:
1. **Capa de comms:** este es un hilo que maneja las comunicaciones:
	- se conecta por udp/tcp, serial, etc...
	- reconecta
	- manda los heartbeat - controla si se desconecta el dron o no.
	Además en esta versión más facilona, añado más funcionalidad cómo funciones helper que son las que se encargarian de:
	- Pedir X parámetro
	- armar/desarmar y cualquier funcion para mandar o recibir x
	- Loop de lectura de los mensajes y guardarlos en una queue.
	- Helper para mandar long command.

	En la versión más tocha lo que hago es separar esta capa de Comms en varias subcapas:
	1. LINK
		- Conexión upd/tcp, reconexión, mandar heartbeat
	2. Command API: son funciones para mandar cosas claras, como:
		- armar/desarmar, modos, takeoff, goto, set_param, get_param
	3. Dispatcher y el receiver: bucle de recibir mensajes, que luego se llama a un dispatcher que lo mete en queues o lo procesa de una llamando a un handler.
		- on_heartbeat(msg), on_global_position_int(msg), on_attitude(msg)
		- Aunque esto no sé si hacerlo por handlers llamados dado el tipo o por callbacks definidos por mí

2. **Capa de VehicleState:** este es un objeto (dataclass) que se dedica a crear y mantener el estado de los drones en la memoria.
	- modo, armado, batería, GPS, altitud, velocidad, actitud, etc.
	- timestamps de última actualización por “tema”
	
	Esto te permite a la UI “leer estado” sin tocar MAVLink directamente. En este módulo podría también meter el logging de los mensajes a un fichero o algo. 

3. Capa de GUI: básicamente es el panel o dashboard de control. La idea es que use el Control API y si necesita alguna cosa más la haga por separado.

4. Capa de Logger: La idea es tener una clase de log que ponga  todo lo que pasa en el sistema con tiemstamp, el fichero y funcion que lo escribió y el estado del sistema.
	- La idea es fácil depuración al tener varios sistemas e hilos a la vez.

#### Overview de la arquitectura
Uso un thread ue sólo me recibe los mensajes de forma continuada.
Uso los queue de python para meter en cada categoria mensajes varios del autopilot y que los threads se puedan comunicar y leer mensajes como quieran.
Luego el thread principal lee los mensajes y va actualizando a mano el estado del vehículo con el VehicleState.
Tendría que tener.
- Un módulo telemetry con los handler
- Un módulo commands con las funciones y helpers que uso
- fail-over: en caso de que falle la conexión y también tener para los comandos importantes command_acks implementado
- Enviar todo desde un sólo hilo, con una cola de mensajes por enviar.
	- Los helpers puede que envíen algo y esperen el ack como el armado. Para ello, comunico los hilos por eventos. 
		```python
		# Thread principal
		1. Enviar comando
		2. Crear Event() para esperar
		3. Registrar "estoy esperando ACK del comando X"
		4. event.wait(timeout=5)  # BLOQUEANTE para este thread
		
		# Thread receptor (siempre corriendo)
		1. Recibe COMMAND_ACK
		2. Busca "¿alguien esperaba este ACK?"
		3. Si sí → event.set()  # Despierta al thread principal	
		```

**Luego fomas de consumir mensajes:**
```python
# FORMA 1: Callbacks (tiempo real, automático)
handler.register_callback('GPS', lambda msg: print(msg))

# FORMA 2: Polling (cuando quieras)
while True:
    msg = handler.get_message('BATTERY_STATUS', timeout=1.0)
    if msg:
        procesar(msg)

# FORMA 3: Esperar mensaje específico
msg = handler.wait_for_message('GPS', 
    condition=lambda m: m.lat > 40.0,  # Condición específica
    timeout=10.0
)
```

> Luego tengo que acordarme tambien de ajustar la política de la queue al tipo de datos, por ejemplo en telemetría, lo suyo es leer los últimos valores y no todos.
> Pero en algo cómo STATUSTEXT interesa procesar todos.


### Que tiene que hacer

Tengo que mínimo mandar heartbeat desde el inicio tras recibir conexión a 1 Hz, aunque debería de leer si para dispositivos de Ardupilot es necesario o no.

Luego tengo que camibar y actulizar cada vez los rates de envio de los diferentes streams de ardupilot.

Luego ya puedo recibir de forma no bloqueante y toda la pesca.
