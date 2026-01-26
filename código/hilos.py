#!/usr/bin/python3
# Javier Ruiz Ramos
# Hilos de python para leer con hilos

from pymavlink import mavutil

# lectura de los mensajes de llegada
def tipo_mensaje(drone):
    
    msg = drone.recv_msg()
    
