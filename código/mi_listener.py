#!/usr/bin/python3

from pymavlink import mavutil
import time
import sys

DRONE_ID=0
SYSTEM_ID=0
UDP_PORT="127.0.0.1"
# no hay un estandar universal, pero suele ser
# 14540 -> Para conectarse a un SITL
# 14550 -> Para GCS escuchar
PORT="14550"

# lista de mensajes
lista_mensajes = []

def un_solo_mensaje(drone):
    # El blocking es para el comportamiento del muestreo
    # pruebo a leer => Nada => Continuo, no me paro (False)
    # En el true entro en bucle de lectura hasta leer algo

    msg = drone.recv_match(type='ATTITUDE', blocking=True)

    if msg:
            # con esto veo la estructura de todo el mensaje
            print(msg.to_dict())

            # ahora saco el valor que quiero
            # el método de los mensajes .get_type() me da un str 
            # con el nombre del tipo de mensaje
            print(f"{msg.get_type()}. Roll: {msg.roll:.2f}")

def varios_mensajes_1(drone):
    msg = drone.recv_match(type=['ATTITUDE', 'VFR_HUD'], blocking=True)

    if msg:
        # ahora filtro por el tipo
        if msg.get_type() == 'ATTITUDE':
            #print(msg.to_dict())
            # ahora el custom
            print(f"--> MSG = {msg.get_type()} - Yaw: {msg.yaw:.2f}")
        
        elif msg.get_type() == 'VFR_HUD':
            #print(msg.to_dict())
            # mensaje resumido
            print(f"--> MSG = {msg.get_type()} - ALT = {msg.alt:.2f}; AS = {msg.airspeed:.2f}; GS = {msg.groundspeed:.2f}")

def varios_mensajes_2(drone):
    # voy a recibir todos los mensajes
    # leo uno y salgo

    # Esto funciona como el culo, ya que yo leo un mensaje y salto al bucle, da igual
    # que no sea del tipo que busco, es por eso que pierdo muchos ciclos buscando
    # el mensaje y tardo bastante en sacarlo
    # con el filtro el recv_match lo que hace es que descarta y sigue esperando el siguiente mensaje = rápido y eficiente
    msg = drone.recv_match(blocking=True)

    if msg:
        # ahora filtro por el tipo
        if msg.get_type() == 'ATTITUDE':
            #print(msg.to_dict())
            # ahora el custom
            print(f"--> MSG = {msg.get_type()} - Yaw: {msg.yaw:.2f}")
        
        elif msg.get_type() == 'VFR_HUD':
            #print(msg.to_dict())
            # mensaje resumido
            print(f"--> MSG = {msg.get_type()} - ALT = {msg.alt:.2f}; AS = {msg.airspeed:.2f}; GS = {msg.groundspeed:.2f}")


def varios_mensajes_3(drone):
    # lee la fila entera del buffer. Quita un paquete del buffer. 
    # tiene el problema de que como no lea más rápido de lo que se manda, acumulo mensajes
    # y luego tengo el lio de que leo cosas antiguaas

    # Con mavutil cuando creo una conexion, lo que he creado es un socket de red de linux
    # es por ello que ahora puedo tener algo como un fichero de C++ para la lectura de datos.

    # internamente llama a recvfrom() sobre el FD del fichero buffer del socket

    # Sin enbargo, en este fichero mavlink es binario, por ello la libreria de mavutil lo que hace
    # es leer desde el byte de inicio 0xFD, luego el n^bytes del encabezado y hastá ahí, luego calcula el CRC
    # si no es corrupto lo cuenta como válido y me lo entrega, sino sigue esperando

    msg = drone.recv_msg()

    # ahora filtro
    if msg:
        # ahora filtro por el tipo
        if msg.get_type() == 'ATTITUDE':
            #print(msg.to_dict())
            # ahora el custom
            print(f"--> MSG = {msg.get_type()} - Yaw: {msg.yaw:.2f}")
        
        elif msg.get_type() == 'VFR_HUD':
            #print(msg.to_dict())
            # mensaje resumido
            print(f"--> MSG = {msg.get_type()} - ALT = {msg.alt:.2f}; AS = {msg.airspeed:.2f}; GS = {msg.groundspeed:.2f}")

def tipo_mensaje(drone):
    
    print("------ TIPO NUEVO ENCONTRADO --------")
    print("------ TIpos de mensages: -----------")
    
    try:

        while True:

            msg = drone.recv_msg()

            # ahora imprimo por cada mensaje los tipo
            # Creo una lista que se imprime solo si cambia la cantidad de tipos diferntes
            if msg:
                # leer el tipo
                tipe = msg.get_type() 
                
                if tipe not in lista_mensajes:
                    lista_mensajes.append(tipe)
                    print(f"-> MSG_TYPE: {tipe}")

    except KeyboardInterrupt:
        print("\n")
        print("-------------------------------")
        print("-> Un total de ", len(lista_mensajes), ".")
        print(f"-> Los mensajes son: {',' .join(lista_mensajes)}")
        sys.exit(0)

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

def output_status_text(drone):
    # primero obtengo que campos tiene
    # bucle de lectura y eejcución

    while True:
        now = time.time()
        
        msg = drone.recv_msg()

        if msg:
            type = msg.get_type()

            if type == 'STATUSTEXT':
                #print(msg.to_dict())
                #print(msg.severity)
                # imprimir por colores
                match msg.severity:
                    # caso emergencia
                    case 0 | 1:
                        # color rojo
                        print("\033[91m", "AP: ", msg.text, "\033[0m", " = ", msg.severity)

                    # fallo grave
                    case 2 | 3:
                        # naranja
                        print("\033[91m", "AP: ", msg.text, "\033[0m", " = ", msg.severity)

                    # advertencia
                    case 4:
                        # amarillo
                        print("\033[93m", "AP: ", msg.text, "\033[0m", " = ", msg.severity)

                    # información
                    case 5 | 6:
                        # azul cian
                        print("\033[96m", "AP: ", msg.text, "\033[0m", " = ", msg.severity)

                    # depuración
                    #case 7:
                        # lo filtro.
                        #print(msg.text, "\033[0m")
                    
                    # debug
                    case _:
                        # lo filtro.
                        print(msg.text, "\033[0m")

        time.sleep(0.01)           


def output_message_structure(drone, msg_type):

    # bucle de lectura
    while True:
        msg = drone.recv_match(type=msg_type, blocking=True)

        if msg:
            print(msg.to_dict(), end="\n\n")



        


def main():
    # funcion pricipal
    # puedo ademas definir cual es el source_system y el source_component IDs en este campo, de este modo
    # cuando se da el caso de que hay que enviar, pone de origen esos datos.
    # cualquier send mete esos  datos en la cabecera del mensaje.
    drone = mavutil.mavlink_connection(f"udpin:{UDP_PORT}:{PORT}")
    
    # espero a un heartbeat
    drone.wait_heartbeat()
    # se trata de un pymavlink.mavutil.mavudp object

    print(drone)
    print(f"¡Conectado! Sistema: {drone.target_system}, Componente: {drone.target_component} \n")

    # Ahora un bloque de lectura
    while True:
        #####################################
        ## PARTE 1 - Recepción de mensajes ##

        # Un solo mensaje
        #un_solo_mensaje(drone)

        # Ahora voy a probar a recivir mensajes y luego a mirar el type en el mensaje recivido
        # esto era buena idea para tras recibir un mensaje de lo que sea
        #varios_mensajes_1(drone)

        # ahora con una forma no estandar
        #varios_mensajes_2(drone)

        # ahora cambio el recv_match por recv_msg que imagino que es más general?
        #varios_mensajes_3(drone)

        # ahora voy a sacar una funcion para obtener el tipo de mensajes que me llegan
        #tipo_mensaje(drone)
        #output_message_structure(drone, "GPS_RAW_INT")
        # hacer uno que pille todo los tipos de mensajes y su estructura, sin los valores con el type también

        # Ahora voy a obtener los tipos de mensajes de STATUSTEXT
        output_status_text(drone)

        # Ahora la telemetría básica
        # bateria, modo operación, 

        # ahora los elementos del HUD

        time.sleep(0.1)

# punto de entrada
if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("User ended the program")

