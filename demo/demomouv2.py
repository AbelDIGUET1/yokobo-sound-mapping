from dynamixel_sdk import *
import time
import math

# ===== CONFIG =====
DEVICENAME = 'COM5'
BAUDRATE = 57600
PROTOCOL_VERSION = 2.0

ADDR_TORQUE_ENABLE = 64
ADDR_GOAL_POSITION = 116

DXL_IDS = [11, 12, 13]

# ===== LIMITES =====
CENTER = [3047, 2010, 2047]  # milieu de chaque plage

LIMITS = {
    11: (2000, 4095),
    12: (1560, 2460),
    13: (0,    4095),
}

def clamp(val, motor_id):
    lo, hi = LIMITS[motor_id]
    return max(lo, min(hi, val))

# ===== INIT =====
portHandler = PortHandler(DEVICENAME)
packetHandler = PacketHandler(PROTOCOL_VERSION)

if not portHandler.openPort():
    print("Erreur ouverture port")
    quit()

portHandler.setBaudRate(BAUDRATE)

for dxl_id in DXL_IDS:
    packetHandler.write1ByteTxRx(portHandler, dxl_id, ADDR_TORQUE_ENABLE, 1)

groupSyncWrite = GroupSyncWrite(portHandler, packetHandler, ADDR_GOAL_POSITION, 4)

def move_all(pos):
    groupSyncWrite.clearParam()
    for dxl_id, p in zip(DXL_IDS, pos):
        p = clamp(p, dxl_id)
        param = [
            DXL_LOBYTE(DXL_LOWORD(p)),
            DXL_HIBYTE(DXL_LOWORD(p)),
            DXL_LOBYTE(DXL_HIWORD(p)),
            DXL_HIBYTE(DXL_HIWORD(p)),
        ]
        groupSyncWrite.addParam(dxl_id, param)
    groupSyncWrite.txPacket()

def smoothstep(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)

def blend(a, b, t):
    return a + (b - a) * smoothstep(t)

# ===== CYCLE =====
CYCLE_DURATION = 60.0
T_WAKEUP      = 15.0
T_INTERACT    = 30.0
T_IMPACT      = 45.0
T_SLEEP       = 60.0
FADE          = 3.0   # secondes de transition entre phases

def run_cycle():
    t0 = time.time()

    # Position de départ — immobile
    move_all(CENTER)
    time.sleep(0.5)

    while True:
        t = time.time() - t0
        if t >= CYCLE_DURATION:
            break

        # ── Calcul des amplitudes par phase ──────────────────

        # Phase 1 : réveil (0 → 15s)
        # Amplitude et fréquence montent doucement
        w1_amp11 = 200
        w1_amp12 = 150
        w1_amp13 = 400
        w1_freq  = 0.3

        wakeup_pos = [
            CENTER[0] + int(w1_amp11 * math.sin(t * w1_freq)),
            CENTER[1] + int(w1_amp12 * math.sin(t * w1_freq + 0.5)),
            CENTER[2] + int(w1_amp13 * math.sin(t * w1_freq - 0.3)),
        ]

        # Phase 2 : interaction (15 → 30s)
        # Mouvements plus amples et déphasés = naturel
        i_amp11 = 500
        i_amp12 = 300
        i_amp13 = 1200
        i_freq  = 1.2

        interact_pos = [
            CENTER[0] + int(i_amp11 * math.sin(t * i_freq)),
            CENTER[1] + int(i_amp12 * math.cos(t * i_freq * 0.8)),
            CENTER[2] + int(i_amp13 * math.sin(t * i_freq * 1.3 + 1.0)),
        ]

        # Phase 3 : impact (30 → 45s)
        # Moteur 12 tape ses butées, 11 et 13 accompagnent doucement
        impact_speed = 0.8
        impact_pos = [
            CENTER[0] + int(150 * math.sin(t * 0.4)),
            CENTER[1] + int(450 * math.sin(t * impact_speed)),  # tape 1560/2460
            CENTER[2] + int(600 * math.sin(t * 0.5 + 0.8)),
        ]

        # Phase 4 : sommeil (45 → 60s)
        sleep_pos = [
            CENTER[0] + int(150 * math.sin(t * 0.25)),
            CENTER[1] + int(100 * math.sin(t * 0.2 + 0.5)),
            CENTER[2] + int(300 * math.sin(t * 0.25 - 0.3)),
        ]

        # ── Blend entre phases ───────────────────────────────

        if t < T_WAKEUP:
            # Réveil : monte progressivement depuis immobile
            wake_factor = smoothstep(t / T_WAKEUP)
            pos = [
                int(blend(CENTER[i], wakeup_pos[i], wake_factor))
                for i in range(3)
            ]

        elif t < T_INTERACT:
            # Transition réveil → interaction
            fade = smoothstep((t - T_WAKEUP) / FADE)
            pos = [
                int(blend(wakeup_pos[i], interact_pos[i], fade))
                for i in range(3)
            ]

        elif t < T_IMPACT:
            # Transition interaction → impact
            fade = smoothstep((t - T_INTERACT) / FADE)
            pos = [
                int(blend(interact_pos[i], impact_pos[i], fade))
                for i in range(3)
            ]

        elif t < T_SLEEP:
            # Transition impact → sommeil
            fade = smoothstep((t - T_IMPACT) / FADE)
            pos = [
                int(blend(impact_pos[i], sleep_pos[i], fade))
                for i in range(3)
            ]

        else:
            # Fin du cycle — retour au centre
            fade = smoothstep((t - T_SLEEP) / FADE)
            pos = [
                int(blend(sleep_pos[i], CENTER[i], fade))
                for i in range(3)
            ]

        move_all(pos)
        time.sleep(0.03)

    # Retour au centre proprement
    move_all(CENTER)
    time.sleep(0.5)


# ===== MAIN =====
for cycle in range(5):
    print(f"\n===== CYCLE {cycle+1}/5 =====")
    run_cycle()

for dxl_id in DXL_IDS:
    packetHandler.write1ByteTxRx(portHandler, dxl_id, ADDR_TORQUE_ENABLE, 0)

portHandler.closePort()
print("Fini !")