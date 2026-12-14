from dynamixel_sdk import *
import time
import math

# ===== CONFIG =====
DEVICENAME = 'COM7'
BAUDRATE = 57600
PROTOCOL_VERSION = 2.0

ADDR_TORQUE_ENABLE = 64
ADDR_PRESENT_POSITION = 132
ADDR_GOAL_POSITION = 116

DXL_IDS = [11, 12, 13]

# ===== SAFE POSITIONS =====
CENTER = [1800, 2275, 2512]

AMP_SMALL = [100, 120, 200]
AMP_MEDIUM = [300, 250, 600]
AMP_BIG = [600, 500, 1200]

# Initial value set to CENTER, overwritten by real position at startup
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

# Sync write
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


# ===== PHASE 1: WAKE UP =====
def phase_wakeup(duration=30):
    print("Phase 1: Wake up")
    t0 = time.time()

    # Store real position from previous phase (or startup) for smooth transition
    start_pos = last_pos.copy()

    while time.time() - t0 < duration:
        t = time.time() - t0
        factor = t / duration
        freq = 0.5  # slow breathing rhythm

        amp = [
            AMP_SMALL[0] + factor * (AMP_MEDIUM[0] - AMP_SMALL[0]),
            AMP_SMALL[1] + factor * (AMP_MEDIUM[1] - AMP_SMALL[1]),
            AMP_SMALL[2] + factor * (AMP_MEDIUM[2] - AMP_SMALL[2]),
        ]

        # Target sine wave position for this moment in Phase 1
        target_pos = [
            CENTER[0] + int(amp[0] * math.sin(t * freq)),
            CENTER[1] + int(amp[1] * math.sin(t * freq)),
            CENTER[2] + int(amp[2] * math.sin(t * freq)),
        ]

        # Blend from previous end position to Phase 1 wave over first 3 seconds
        if t < 3.0:
            mix = t / 3.0
            pos = [
                int((1 - mix) * start_pos[0] + mix * target_pos[0]),
                int((1 - mix) * start_pos[1] + mix * target_pos[1]),
                int((1 - mix) * start_pos[2] + mix * target_pos[2]),
            ]
        else:
            pos = target_pos

        move_all(pos)
        time.sleep(0.05)


# ===== PHASE 2: INTERACTION =====
def phase_interaction(duration=20):
    print("Phase 2: Interaction")
    t0 = time.time()

    # Lock Phase 1 end position for smooth entry
    start_pos = last_pos.copy()

    while time.time() - t0 < duration:
        t2 = time.time() - t0

        # Progressive ramp up toward AMP_BIG
        intensity = min(1, t2 / 4)

        # Target position Phase 2 intends at this moment
        target_pos = [
            CENTER[0] + int((AMP_MEDIUM[0] + intensity * (AMP_BIG[0] - AMP_MEDIUM[0])) * math.sin(t2 * 1.5)),
            CENTER[1] + int((AMP_MEDIUM[1] + intensity * (AMP_BIG[1] - AMP_MEDIUM[1])) * math.sin(t2 * 1.2)),
            CENTER[2] + int((AMP_MEDIUM[2] + intensity * (AMP_BIG[2] - AMP_MEDIUM[2])) * math.sin(t2 * 2.0)),
        ]

        # Smooth blend from Phase 1 end position to Phase 2 motion over first 3 seconds
        if t2 < 3.0:
            mix = t2 / 3.0
            pos = [
                int((1 - mix) * start_pos[0] + mix * target_pos[0]),
                int((1 - mix) * start_pos[1] + mix * target_pos[1]),
                int((1 - mix) * start_pos[2] + mix * target_pos[2]),
            ]

        # ===== COUCOU =====
        elif 6 < t2 < 10:
            tc = t2 - 6

            if tc < 1:
                fade = tc
            elif tc < 3:
                fade = 1
            else:
                fade = 1 - (tc - 3)

            coucou = [
                CENTER[0],
                CENTER[1] - int(AMP_BIG[1] + 50 * fade),
                CENTER[2] + int(2000 * math.sin(tc * 6))
            ]

            pos = [
                int((1 - fade) * target_pos[0] + fade * coucou[0]),
                int((1 - fade) * target_pos[1] + fade * coucou[1]),
                int((1 - fade) * target_pos[2] + fade * coucou[2]),
            ]

        else:
            pos = target_pos

        move_all(pos)
        time.sleep(0.03)


# ===== PHASE 3: IMPACT =====
def phase_impact():
    print("Phase 3: Impact (motor 12 only)")

    IMPACT_MIN_12 = CENTER[1] - 575
    IMPACT_MAX_12 = CENTER[1] + 575
    JOLT_12 = 120

    def ease_move(start_p, end_p, steps=10, sleep=0.015):
        """
        Light S-curve easing: fast in the middle, slightly softer at the edges.
        Keeps the impact sound while reducing the brutal force peak.
        """
        for i in range(steps):
            t = i / (steps - 1)
            ease = t * t * (3 - 2 * t)  # smoothstep
            pos = [
                CENTER[0],
                int(start_p + ease * (end_p - start_p)),
                CENTER[2],
            ]
            move_all(pos)
            time.sleep(sleep)

    # Smooth approach from Phase 2 end position to first impact position
    start_pos = last_pos.copy()
    target_first = [CENTER[0], IMPACT_MAX_12, CENTER[2]]
    for step in range(40):
        blend = step / 40
        pos = [
            int((1 - blend) * start_pos[0] + blend * target_first[0]),
            int((1 - blend) * start_pos[1] + blend * target_first[1]),
            int((1 - blend) * start_pos[2] + blend * target_first[2]),
        ]
        move_all(pos)
        time.sleep(0.04)

    # Small jolts at top — fast enough to make noise, eased enough to not block
    for i in range(10):
        ease_move(IMPACT_MAX_12 - JOLT_12, IMPACT_MAX_12, steps=10, sleep=0.012)
        ease_move(IMPACT_MAX_12, IMPACT_MAX_12 - JOLT_12, steps=10, sleep=0.012)

    # Smooth transition from top to bottom
    ease_move(IMPACT_MAX_12, IMPACT_MIN_12, steps=35, sleep=0.025)

    # Small jolts at bottom
    for i in range(10):
        ease_move(IMPACT_MIN_12 + JOLT_12, IMPACT_MIN_12, steps=10, sleep=0.012)
        ease_move(IMPACT_MIN_12, IMPACT_MIN_12 + JOLT_12, steps=10, sleep=0.012)

    # Smooth return to CENTER before Phase 4
    end_pos = last_pos.copy()
    for step in range(30):
        blend = step / 30
        pos = [
            int((1 - blend) * end_pos[0] + blend * CENTER[0]),
            int((1 - blend) * end_pos[1] + blend * CENTER[1]),
            int((1 - blend) * end_pos[2] + blend * CENTER[2]),
        ]
        move_all(pos)
        time.sleep(0.03)


# ===== PHASE 4: SLEEP =====
def phase_sleep(duration=15):
    print("Phase 4: Sleep")
    t0 = time.time()

    # Store Phase 3 end position for smooth entry
    start_pos = last_pos.copy()

    while time.time() - t0 < duration:
        t = time.time() - t0
        factor = 1 - (t / duration)

        # Calm fading motion
        target_sleep = [
            CENTER[0] + int(AMP_SMALL[0] * factor * math.sin(t)),
            CENTER[1] + int(AMP_SMALL[1] * factor * math.sin(t)),
            CENTER[2] + int(AMP_SMALL[2] * factor * math.sin(t)),
        ]

        # Blend from Phase 3 end position to sleep motion over first 3 seconds
        if t < 3.0:
            mix = t / 3.0
            pos = [
                int((1 - mix) * start_pos[0] + mix * target_sleep[0]),
                int((1 - mix) * start_pos[1] + mix * target_sleep[1]),
                int((1 - mix) * start_pos[2] + mix * target_sleep[2]),
            ]
        else:
            pos = target_sleep

        move_all(pos)
        time.sleep(0.05)

    move_all(CENTER)


# ===== MAIN =====
try:
    for cycle in range(5):
        print(f"\n===== CYCLE {cycle+1}/5 =====")

        phase_wakeup(30)
        phase_interaction(20)
        #phase_impact()
        phase_sleep(15)
        chrono_cycle = time.time() - chrono_init
        print(f"Cycle duration: {chrono_cycle:.2f} seconds")

except KeyboardInterrupt:
    print("\nManual stop")

finally:
    # ===== STOP =====
    for dxl_id in DXL_IDS:
        packetHandler.write1ByteTxRx(portHandler, dxl_id, ADDR_TORQUE_ENABLE, 0)

    portHandler.closePort()
    chrono_end = time.time() - chrono_init
    print(f"\nTotal duration: {chrono_end:.2f} seconds")
    print("finish !")