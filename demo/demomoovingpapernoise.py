from dynamixel_sdk import *
import time
import math

# ===== CONFIG =====
DEVICENAME = '/dev/ttyUSB0'
BAUDRATE = 57600
PROTOCOL_VERSION = 2.0

ADDR_TORQUE_ENABLE = 64
ADDR_PRESENT_POSITION = 132
ADDR_GOAL_POSITION = 116

DXL_IDS = [11, 12, 13]

# ===== SAFE POSITIONS =====
CENTER = [1024, 1200, 2512]

AMP_SMALL = [100, 100, 150]
AMP_MEDIUM = [250, 200, 400]
AMP_BIG = [450, 650, 900]

last_pos = CENTER.copy()

# ===== INIT =====
chrono_init = time.time()
portHandler = PortHandler(DEVICENAME)
packetHandler = PacketHandler(PROTOCOL_VERSION)

if not portHandler.openPort():
    print("Error opening port")
    quit()

portHandler.setBaudRate(BAUDRATE)

# Torque ON
for dxl_id in DXL_IDS:
    packetHandler.write1ByteTxRx(portHandler, dxl_id, ADDR_TORQUE_ENABLE, 1)

groupSyncWrite = GroupSyncWrite(portHandler, packetHandler, ADDR_GOAL_POSITION, 4)

# Read real current position at startup to prevent initial jerk
print("Reading current robot position to prevent initial jerk...")
initial_pos = []
for dxl_id in DXL_IDS:
    dxl_present_position, dxl_comm_result, dxl_error = packetHandler.read4ByteTxRx(
        portHandler, dxl_id, ADDR_PRESENT_POSITION
    )
    if dxl_comm_result != COMM_SUCCESS:
        print(f"Communication error on ID {dxl_id}, using CENTER as fallback")
        initial_pos.append(CENTER[DXL_IDS.index(dxl_id)])
    else:
        initial_pos.append(dxl_present_position)

last_pos = initial_pos.copy()
print(f"Initial position secured: {last_pos}")


def move_all(pos):
    global last_pos
    last_pos = pos.copy()

    groupSyncWrite.clearParam()
    for dxl_id, p in zip(DXL_IDS, pos):
        param = [
            DXL_LOBYTE(DXL_LOWORD(p)),
            DXL_HIBYTE(DXL_LOWORD(p)),
            DXL_LOBYTE(DXL_HIWORD(p)),
            DXL_HIBYTE(DXL_HIWORD(p)),
        ]
        groupSyncWrite.addParam(dxl_id, param)
    groupSyncWrite.txPacket()


def ease_move(start_pos, end_pos, steps, sleep):
    """Smoothstep interpolation between two positions (soft start/end)."""
    for step in range(steps):
        t = step / (steps - 1) if steps > 1 else 1
        ease = t * t * (3 - 2 * t)
        pos = [
            int(start_pos[i] + ease * (end_pos[i] - start_pos[i]))
            for i in range(3)
        ]
        move_all(pos)
        time.sleep(sleep)


# ===== PHASE 1: WAKE UP (20s) =====
def phase_wakeup(duration=20):
    print("Phase 1: Wake up")
    t0 = time.time()
    start_pos = last_pos.copy()

    while time.time() - t0 < duration:
        t = time.time() - t0
        factor = t / duration
        freq = 0.5

        amp = [
            AMP_SMALL[i] + factor * (AMP_MEDIUM[i] - AMP_SMALL[i])
            for i in range(3)
        ]

        target_pos = [
            CENTER[i] + int(amp[i] * math.sin(t * freq))
            for i in range(3)
        ]

        if t < 3.0:
            mix = t / 3.0
            pos = [
                int((1 - mix) * start_pos[i] + mix * target_pos[i])
                for i in range(3)
            ]
        else:
            pos = target_pos

        move_all(pos)
        time.sleep(0.05)


# ===== INTERACTION BLOCK 1 (30s) =====
# Fixed sequence: alternating symmetric / asymmetric / same-direction tilts
# on motors 11 & 13, with motor 12 dipping toward ~45 degrees (CENTER - AMP_BIG)
# in uneven steps. All moves are eased, no abrupt jumps.
def phase_interaction_1():
    print("Interaction block 1")
    current_pos = last_pos.copy()

    # Smooth entry from previous phase
    entry_target = [
        CENTER[0] + int(AMP_SMALL[0] * 0.5),
        CENTER[1],
        CENTER[2] - int(AMP_SMALL[2] * 0.5),
    ]
    ease_move(current_pos, entry_target, steps=30, sleep=0.06)
    current_pos = entry_target

    sequence = [
        # (target_11, target_12, target_13, steps, sleep, hold_after)
        (CENTER[0] + 350, CENTER[1] - int(AMP_BIG[1] * 0.7), CENTER[2] - 300, 35, 0.04, 0.6),
        (CENTER[0] - 200, CENTER[1] - int(AMP_BIG[1] * 0.3), CENTER[2] + 350, 30, 0.04, 0.3),
        (CENTER[0] + 150, CENTER[1] - AMP_BIG[1], CENTER[2] + 250, 35, 0.045, 0.9),
        (CENTER[0] - 300, CENTER[1] - int(AMP_BIG[1] * 0.4), CENTER[2] - 150, 25, 0.035, 0.0),
        (CENTER[0] + 300, CENTER[1] - int(AMP_BIG[1] * 0.85), CENTER[2] + 300, 35, 0.045, 0.5),
        (CENTER[0], CENTER[1] - int(AMP_BIG[1] * 0.2), CENTER[2] - 350, 30, 0.04, 0.0),
        (CENTER[0] - 350, CENTER[1] - int(AMP_BIG[1] * 0.6), CENTER[2] - 280, 30, 0.04, 0.7),
    ]

    for target_11, target_12, target_13, steps, sleep, hold in sequence:
        target = [target_11, target_12, target_13]
        ease_move(current_pos, target, steps=steps, sleep=sleep)
        current_pos = target
        if hold > 0:
            time.sleep(hold)

    # Light shake on motor 13 to close the block
    shake_base = current_pos[2]
    shake_amp = 120
    for _ in range(3):
        t1 = [current_pos[0], current_pos[1], shake_base + shake_amp]
        ease_move(current_pos, t1, steps=6, sleep=0.04)
        current_pos = t1
        t2 = [current_pos[0], current_pos[1], shake_base - shake_amp]
        ease_move(current_pos, t2, steps=6, sleep=0.04)
        current_pos = t2

    # Smooth return toward CENTER before leaving the block
    ease_move(current_pos, CENTER, steps=30, sleep=0.05)


# ===== INTERACTION BLOCK 2 (30s) =====
# Same spirit as block 1, but a distinct sequence of moves.
def phase_interaction_2():
    print("Interaction block 2")
    current_pos = last_pos.copy()

    entry_target = [
        CENTER[0] - int(AMP_SMALL[0] * 0.5),
        CENTER[1],
        CENTER[2] + int(AMP_SMALL[2] * 0.5),
    ]
    ease_move(current_pos, entry_target, steps=30, sleep=0.06)
    current_pos = entry_target

    sequence = [
        (CENTER[0] - 250, CENTER[1] - int(AMP_BIG[1] * 0.5), CENTER[2] + 300, 30, 0.04, 0.4),
        (CENTER[0] + 300, CENTER[1] - int(AMP_BIG[1] * 0.9), CENTER[2] + 280, 35, 0.045, 0.8),
        (CENTER[0] - 150, CENTER[1] - int(AMP_BIG[1] * 0.25), CENTER[2] - 300, 25, 0.035, 0.0),
        (CENTER[0] + 200, CENTER[1] - AMP_BIG[1], CENTER[2] - 350, 35, 0.045, 1.0),
        (CENTER[0] - 300, CENTER[1] - int(AMP_BIG[1] * 0.6), CENTER[2] + 150, 30, 0.04, 0.3),
        (CENTER[0] + 350, CENTER[1] - int(AMP_BIG[1] * 0.35), CENTER[2] + 350, 30, 0.04, 0.5),
        (CENTER[0] - 100, CENTER[1] - int(AMP_BIG[1] * 0.7), CENTER[2] - 200, 30, 0.04, 0.0),
    ]

    for target_11, target_12, target_13, steps, sleep, hold in sequence:
        target = [target_11, target_12, target_13]
        ease_move(current_pos, target, steps=steps, sleep=sleep)
        current_pos = target
        if hold > 0:
            time.sleep(hold)

    # Light shake on motor 13 to close the block
    shake_base = current_pos[2]
    shake_amp = 120
    for _ in range(3):
        t1 = [current_pos[0], current_pos[1], shake_base - shake_amp]
        ease_move(current_pos, t1, steps=6, sleep=0.04)
        current_pos = t1
        t2 = [current_pos[0], current_pos[1], shake_base + shake_amp]
        ease_move(current_pos, t2, steps=6, sleep=0.04)
        current_pos = t2

    ease_move(current_pos, CENTER, steps=30, sleep=0.05)


# ===== PHASE: SOFT ENVIRONMENT MOTION (20s) =====
def phase_environment_soft(duration=20):
    print("Phase: Soft environment motion")
    t0 = time.time()
    start_pos = last_pos.copy()

    while time.time() - t0 < duration:
        t2 = time.time() - t0
        intensity = min(1, t2 / 5)

        target_pos = [
            CENTER[0] + int((AMP_SMALL[0] + intensity * (AMP_MEDIUM[0] - AMP_SMALL[0])) * math.sin(t2 * 1.0)),
            CENTER[1] + int((AMP_SMALL[1] + intensity * (AMP_MEDIUM[1] - AMP_SMALL[1])) * math.sin(t2 * 0.8)),
            CENTER[2] + int((AMP_SMALL[2] + intensity * (AMP_MEDIUM[2] - AMP_SMALL[2])) * math.sin(t2 * 1.3)),
        ]

        if t2 < 3.0:
            mix = t2 / 3.0
            pos = [
                int((1 - mix) * start_pos[i] + mix * target_pos[i])
                for i in range(3)
            ]
        else:
            pos = target_pos

        move_all(pos)
        time.sleep(0.04)


# ===== PHASE: SLEEP (20s) =====
def phase_sleep(duration=20):
    print("Phase: Sleep")
    t0 = time.time()
    start_pos = last_pos.copy()

    while time.time() - t0 < duration:
        t = time.time() - t0
        factor = 1 - (t / duration)

        target = [
            CENTER[i] + int(AMP_SMALL[i] * factor * math.sin(t))
            for i in range(3)
        ]

        if t < 3:
            mix = t / 3
            pos = [
                int((1 - mix) * start_pos[i] + mix * target[i])
                for i in range(3)
            ]
        else:
            pos = target

        move_all(pos)
        time.sleep(0.05)

    move_all(CENTER)


# ===== MAIN =====
try:
    for cycle in range(5):
        print(f"\n===== CYCLE {cycle+1}/5 =====")

        phase_wakeup(20)
        phase_interaction_1()
        phase_environment_soft(20)
        phase_interaction_2()
        phase_sleep(20)

        chrono_cycle = time.time() - chrono_init
        print(f"Cycle duration: {chrono_cycle:.2f} seconds")

except KeyboardInterrupt:
    print("\nManual stop")

finally:
    for dxl_id in DXL_IDS:
        packetHandler.write1ByteTxRx(portHandler, dxl_id, ADDR_TORQUE_ENABLE, 0)

    portHandler.closePort()
    chrono_end = time.time() - chrono_init
    print(f"\nTotal duration: {chrono_end:.2f} seconds")
    print("finish !")