from dynamixel_sdk import *
import time

DEVICENAME = 'COM5'  # Change selon ton port
BAUDRATE = 57600
PROTOCOL_VERSION = 2.0

ADDR_TORQUE_ENABLE = 64
ADDR_GOAL_POSITION = 116

DXL_IDS = [11, 12, 13]
POS_CENTER = [2500, 1080, 0]   # limites des moteurs : 0 - 4095    1560-2460   0 - 4095 
POS_TEST   = [3300, 1480, 4095]

portHandler = PortHandler(DEVICENAME)
packetHandler = PacketHandler(PROTOCOL_VERSION)
portHandler.openPort()
portHandler.setBaudRate(BAUDRATE)

# Active torque
for id in DXL_IDS:
    packetHandler.write1ByteTxRx(portHandler, id, ADDR_TORQUE_ENABLE, 1)

# Aller-retour
for i in range(3):
    print(f"Position TEST {i+1}/3")
    for j, id in enumerate(DXL_IDS):
        packetHandler.write4ByteTxRx(portHandler, id, ADDR_GOAL_POSITION, POS_TEST[j])
    time.sleep(2)
    
    print(f"Position CENTER {i+1}/3")
    for j, id in enumerate(DXL_IDS):
        packetHandler.write4ByteTxRx(portHandler, id, ADDR_GOAL_POSITION, POS_CENTER[j])
    time.sleep(2)

# Désactive torque
for id in DXL_IDS:
    packetHandler.write1ByteTxRx(portHandler, id, ADDR_TORQUE_ENABLE, 0)

portHandler.closePort()
print("Terminé ✅")