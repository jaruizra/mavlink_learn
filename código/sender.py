#!/usr/bin/python3

from pymavlink import mavutil
import time
import sys
from mi_listener import output_status_text

DRONE_ID=0
SYSTEM_ID=0
UDP_PORT="127.0.0.1"
# no hay un estandar universal, pero suele ser
# 14540 -> Para conectarse a un SITL
# 14550 -> Para GCS escuchar
PORT="14550"

def mandar_heartbeat_1(drone):
    # primera prueba para mandar cosas
    # 
    # En mensajeria
    # Mavlink no tiene un server central, los servicios se conectan mediante el uso del mensaje
    # de Heartbeat. Luego se enrutan mediante el uso del System ID y del component ID.
    # Luego tienen un failsafe para dar por muerta una conexion que se usa cuando pasan x segundo
    # sin recibir un heartbeat de la GCS o lo que sea. 
    # -> Ejecut aun GCS Failsafe
    # 
    # MENSAJE HEARTBEAT
    # Es pequeño, son sólo 9 bytes de payload.
    # type: tipo de vvehuciulo eres (gcs = 255, fixed wing = 1, etc...) -> Este se ve por texto asociado un int
    # autopilot: corre que ejecuta el nodo. (Autopilot mega que es ardu creo? o invalid que es un script)
    # base_mode: es un bitmas que indica el estado del sistema (armado, algo más?)
    # custom_mode: para modos especificos (En ardu seria algo como FBWA, RTL, etc...)
    # system_status: salud, (ej. MAV_STATE_ACTIVE, MAV_STATE_CRITICAL).
    # mavlink version: 1 o 2

    # construyo el mensaje
    drone.mav.heartbeat_send(
        mavutil.mavlink.MAV_TYPE_GCS,
        mavutil.mavlink.MAV_AUTOPILOT_INVALID,
        0,
        0,
        mavutil.mavlink.MAV_STATE_ACTIVE
    )

def obtener_mensajes(drone):
    # aqui leo todo del buffer
    msg = drone.recv_msg()
    
    if msg: 
        print(f"Mensaje recibido: {msg.to_dict()}")

def obtener_mensajes_buffer(drone):
    
    print("")
    print("")
    print("-------------------------------------------------------")
    while True:
        msg = drone.recv_msg()

        if msg:
            if msg.get_type() == 'ATTITUDE':
                #print(msg.to_dict())
                # ahora el custom
                print(f"--> MSG = {msg.get_type()} - Yaw: {msg.yaw:.2f}")

        if not msg:
            break

    print("-------------------------------------------------------")

def mandar_acks_recibir_simultaneo(drone, last_heartbeat):

    curent_time = time.time()

    if curent_time - last_heartbeat >= 1:
        mandar_heartbeat_1(drone)

        last_heartbeat = curent_time
        
        #print(">> Sent Heartbeat")
    
    #obtener_mensajes_buffer(drone)
    output_status_text(drone)

    time.sleep(0.1)

def command_long_command_ack(drone, last_heartbeat):

    current_time = time.time()

    # ahora voy a mandar un mensaje comando, este manda algo, drone procesa y manda el OKAAY de vuelta
    # manda de vuelta un COMMAND_ACK
    # El mensaje este tiene un campo llamado `result`
    # 0 (MAV_RESULT_ACCEPTED): Todo bien, comando ejecutado.
    # 1 (MAV_RESULT_TEMPORARILY_REJECTED): El comando es válido, pero el dron no puede ahora (ej. intentar armar sin GPS).
    # 3 (MAV_RESULT_UNSUPPORTED): El ArduPlane no conoce ese comando.
    # 4 (MAV_RESULT_DENIED): Por seguridad, no te deja (ej. desarmar en pleno vuelo).

def request_data_stream(drone):
    # para ello mando un mensaje de tipo REQUEST_DATA_STREAM
    print("hola")

def set_param(drone, name, value, ptype):
    # send set
    drone.mav.param_set_send(
        drone.target_system,
        drone.target_component,
        name.encode("utf-8"),
        float(value),
        ptype
    )
    # wait confirm
    while True:
        msg = drone.recv_match(type="PARAM_VALUE", blocking=True, timeout=1)
        if not msg:
            raise TimeoutError("No PARAM_VALUE response")
        pid = msg.param_id
        if isinstance(pid, bytes):
            pid = pid.decode(errors="ignore")
        pid = pid.strip("\x00")
        if pid == name:
            return msg.param_value


def main():
    # funcion pricipal
    # puedo ademas definir cual es el source_system y el source_component IDs en este campo, de este modo
    # cuando se da el caso de que hay que enviar, pone de origen esos datos.
    # cualquier send mete esos  datos en la cabecera del mensaje.
    drone = mavutil.mavlink_connection(f"udpin:{UDP_PORT}:{PORT}", source_system=255)
    
    # espero a un heartbeat
    drone.wait_heartbeat()  

    # se trata de un pymavlink.mavutil.mavudp object

    print(drone)
    print(f"¡Conectado! Sistema: {drone.target_system}, Componente: {drone.target_component} \n")

    # Ahora un bloque de lectura
    last_heartbeat = time.time()

    while True:
        ######################################
        ## PARTE 2 - Envio de mensajes #######
        
        # la idea es que tengo que autentificarme con el dron para poder hablar con él y 
        # no solo recibir.
        # LA GCS ha de enviar Heartbeat para que el dron sepa que hay gente escuchando.
        val = set_param(drone, "GPS1_TYPE", 0, mavutil.mavlink.MAV_PARAM_TYPE_INT8)
        print("GPS1_TYPE now:", val)
        mandar_acks_recibir_simultaneo(drone, last_heartbeat)

        # Ahora el stream de velocidad de datos
        #request_data_stream(drone)
        
        

# punto de entrada
if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("User ended the program")

