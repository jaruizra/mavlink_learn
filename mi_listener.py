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
    

def main():
    # funcion pricipal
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
        
        

        ######################################
        ## PARTE 2 - Envio de mensajes #######
        
        # la idea es que tengo que autentificarme con el dron para poder hablar con él y 
        # no solo recibir.
        # LA GCS ha de enviar Heartbeat para que el dron sepa que hay gente escuchando.

        # Para enviar cosas uso el objeto => drone.mav
        # puedo o enviar el mensaje de Heartbeat básico
        # mandar un mensaje COMMAND_LONG, que es un mensaje "multiusos" que sirve para pedirle
        # cosas al autopiloto

        # El mensaje
        # drone.mav.command_long_send(
            #target_system,    # El ID del dron (normalmente 1)
            #target_component, # El componente (normalmente 1 o 0)
            #command_id,       # Qué quieres hacer (ej. MAV_CMD_COMPONENT_ARM_DISARM)
            #confirmation,     # 0 para primer envío
            #param1, param2, param3, param4, param5, param6, param7 # 7 parámetros flotantes
        #)



        time.sleep(0.1)

        




# punto de entrada
if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("User ended the program")

