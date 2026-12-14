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
CENTER = [1025, 2275, 1025]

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


def run_sequence(sequence):
    """Run a fixed list of (t11, t12, t13, steps, sleep, hold) moves."""
    current_pos = last_pos.copy()
    for t11, t12, t13, steps, sleep, hold in sequence:
        target = [t11, t12, t13]
        ease_move(current_pos, target, steps=steps, sleep=sleep)
        current_pos = target
        if hold > 0:
            time.sleep(hold)
    return current_pos


# ===== PHASE 1: WAKE UP (20s) =====
def phase_wakeup(duration=20):
    print("Phase 1: Wake up")
    phase_t0 = time.time()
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

    print(f"  -> Phase 1 duration: {time.time() - phase_t0:.2f}s")


# ===== INTERACTION SEQUENCE (shared building block) =====
# Motor 12 is treated separately from 11/13: it only moves in its own
# isolated middle segment (a few small back-and-forth dips + one held tilt),
# staying at CENTER everywhere else.
# Motors 11 & 13 move together or alone; whichever one is not the focus
# of a given moment returns to CENTER (no leftover offset values).
C0, C1, C2 = CENTER

INTERACTION_SEQUENCE_1 = [
    # ===== Part 1: 11 & 13 together, organic mix =====
    (C0,       C1, C2 + 350, 35, 0.02, 0.3),
    (C0 + 350, C1, C2 + 100, 35, 0.02, 0.3),
    (C0 + 50,  C1, C2 - 400, 35, 0.02, 0.3),
    (C0 - 300, C1, C2 - 100, 25, 0.025, 0.3),

    # 13 alone, 11 back to CENTER
    (C0, C1, C2 + 900, 30, 0.03, 0.1),
    (C0, C1, C2 + 400, 30, 0.03, 0.1),
    (C0, C1, C2 + 100, 30, 0.03, 0.1),
    (C0, C1, C2 + 400, 30, 0.03, 0.1),
    (C0, C1, C2 - 400, 30, 0.03, 0.3),
    (C0, C1, C2      , 30, 0.03, 0.3),
    (C0, C1, C2 - 800, 30, 0.03, 0.1),
    (C0, C1, C2 - 200, 30, 0.03, 0.1),
    (C0, C1, C2 - 800, 30, 0.03, 0.1),

    # 11 alone, 13 back to CENTER
    (C0 + 300, C1, C2, 30, 0.025, 0.3),
    (C0 - 250, C1, C2, 30, 0.025, 0.3),
    (C0 + 300, C1, C2, 30, 0.025, 0.3),
    (C0, C1, C2, 20, 0.02, 0.3),  # both settle at CENTER before motor 12's turn

    # ===== Part 2 (middle): motor 12 alone, isolated mini-movement =====
    (C0, C1 + int(AMP_BIG[1] * 0.6), C2, 30, 0.04, 0.3),
    (C0, C1 + int(AMP_BIG[1] * 0.2), C2, 30, 0.04, 0.3),
    (C0, C1 + int(AMP_BIG[1] * 0.9), C2, 25, 0.04, 0.3),
    (C0, C1 + int(AMP_BIG[1] * 0.35), C2, 25, 0.05, 1),  # final held tilt

    # ===== Part 3: 11 & 13 resume, distinct from part 1, 12 back to CENTER =====
    (C0, C1, C2 - 300, 30, 0.025, 0.3),
    (C0 - 350, C1, C2, 30, 0.025, 0.3),
    (C0 + 200, C1, C2 + 380, 30, 0.025, 0.3),
    (C0 - 150, C1, C2 - 200, 25, 0.025, 0.3),
    (C0, C1, C2, 25, 0.025, 0.0),
]

# Distinct sequence for the second interaction block: same spirit, different
# order/values so cycle 2's interaction doesn't feel identical to cycle 1's.
INTERACTION_SEQUENCE_2 = [
    # ===== Part 1: 13 alone first, 11 at CENTER =====
    (C0, C1, C2 - 300, 30, 0.025, 0.3),
    (C0, C1, C2 + 850, 30, 0.03, 0.1),
    (C0, C1, C2 + 500, 30, 0.03, 0.1),
    (C0, C1, C2 + 150, 30, 0.03, 0.1),
    (C0, C1, C2 + 450, 30, 0.03, 0.3),
    (C0, C1, C2 - 450, 30, 0.03, 0.1),
    (C0, C1, C2 - 750, 30, 0.03, 0.1),
    (C0, C1, C2 - 150, 30, 0.03, 0.1),
    (C0, C1, C2 - 700, 30, 0.03, 0.1),

    # 11 alone, 13 back to CENTER
    (C0 - 350, C1, C2, 30, 0.025, 0.3),
    (C0 + 250, C1, C2, 30, 0.025, 0.3),
    (C0 - 300, C1, C2, 30, 0.025, 0.3),
    (C0 + 280, C1, C2, 30, 0.025, 0.3),
    (C0, C1, C2, 20, 0.02, 0.3),  # both settle at CENTER before motor 12's turn

    # 11 & 13 together, organic mix
    (C0 - 200, C1, C2 + 300, 35, 0.02, 0.3),
    (C0 + 300, C1, C2 - 350, 35, 0.02, 0.3),
    (C0 - 100, C1, C2 + 150, 25, 0.025, 0.3),
    (C0 + 150, C1, C2 - 100, 25, 0.025, 0.3),

    # ===== Part 2 (middle): motor 12 alone, isolated mini-movement =====
    (C0, C1 + int(AMP_BIG[1] * 0.4), C2, 30, 0.04, 0.3),
    (C0, C1 + int(AMP_BIG[1] * 0.75), C2, 30, 0.04, 0.3),
    (C0, C1 + int(AMP_BIG[1] * 0.3), C2, 25, 0.04, 0.3),
    (C0, C1 + int(AMP_BIG[1] * 0.55), C2, 25, 0.05, 1),  # final held tilt

    # ===== Part 3: 11 & 13 resume, distinct from part 1, 12 back to CENTER =====
    (C0 + 350, C1, C2, 30, 0.025, 0.3),
    (C0, C1, C2 + 380, 30, 0.025, 0.3),
    (C0 - 250, C1, C2 - 300, 30, 0.025, 0.3),
    (C0 + 180, C1, C2 + 250, 25, 0.025, 0.3),
    (C0, C1, C2, 25, 0.025, 0.0),
]

def phase_interaction_1():
    print("Interaction block 1")
    phase_t0 = time.time()
    current_pos = run_sequence(INTERACTION_SEQUENCE_1)
    ease_move(current_pos, CENTER, steps=20, sleep=0.03)
    print(f"  -> Interaction block 1 duration: {time.time() - phase_t0:.2f}s")


def phase_interaction_2():
    print("Interaction block 2")
    phase_t0 = time.time()
    current_pos = run_sequence(INTERACTION_SEQUENCE_2)
    ease_move(current_pos, CENTER, steps=20, sleep=0.03)
    print(f"  -> Interaction block 2 duration: {time.time() - phase_t0:.2f}s")


# ===== PHASE: SOFT ENVIRONMENT MOTION (20s) =====
def phase_environment_soft(duration=20):
    print("Phase: Soft environment motion")
    phase_t0 = time.time()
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

    print(f"  -> Environment soft duration: {time.time() - phase_t0:.2f}s")


# ===== PHASE: SLEEP (20s) =====
def phase_sleep(duration=20):
    """Starts ACTIVE (big lively motion) then progressively falls asleep."""
    print("Phase: Sleep")
    phase_t0 = time.time()
    t0 = time.time()
    start_pos = last_pos.copy()

    hold_duration = duration * 0.3     # ~6s bien actif avant de commencer à ralentir
    decay_duration = duration - hold_duration

    # Amplitude de départ = AMP_MEDIUM (pas AMP_SMALL) pour un vrai mouvement actif
    amp_active = AMP_MEDIUM
    amp_rest = [a * 0.15 for a in AMP_SMALL]  # presque rien à la fin

    freq_start, freq_end = 2.2, 0.25   # vif au début, quasi figé à la fin
    sleep_start, sleep_end = 0.015, 0.08

    while time.time() - t0 < duration:
        t = time.time() - t0

        if t < hold_duration:
            ease_progress = 0.0
        else:
            decay_t = (t - hold_duration) / decay_duration
            decay_t = min(1.0, decay_t)
            ease_progress = decay_t * decay_t * (3 - 2 * decay_t)

        amp = [
            amp_active[i] + ease_progress * (amp_rest[i] - amp_active[i])
            for i in range(3)
        ]
        freq = freq_start + ease_progress * (freq_end - freq_start)
        loop_sleep = sleep_start + ease_progress * (sleep_end - sleep_start)

        target = [
            CENTER[i] + int(amp[i] * math.sin(t * freq))
            for i in range(3)
        ]

        if t < 1.0:
            mix = t / 1.0
            pos = [
                int((1 - mix) * start_pos[i] + mix * target[i])
                for i in range(3)
            ]
        else:
            pos = target

        move_all(pos)
        time.sleep(loop_sleep)

    move_all(CENTER)
    print(f"  -> Sleep duration: {time.time() - phase_t0:.2f}s")


# ===== MAIN =====
try:
    for cycle in range(5):
        print(f"\n===== CYCLE {cycle+1}/5 =====")
        cycle_t0 = time.time()

        phase_wakeup(20)
        phase_interaction_1()
        phase_environment_soft(20)
        phase_interaction_2()
        phase_sleep(20)

        print(f"Cycle {cycle+1} total duration: {time.time() - cycle_t0:.2f}s")
        chrono_cycle = time.time() - chrono_init
        print(f"Elapsed since start: {chrono_cycle:.2f} seconds")

except KeyboardInterrupt:
    print("\nManual stop")

finally:
    for dxl_id in DXL_IDS:
        packetHandler.write1ByteTxRx(portHandler, dxl_id, ADDR_TORQUE_ENABLE, 0)

    portHandler.closePort()
    chrono_end = time.time() - chrono_init
    print(f"\nTotal duration: {chrono_end:.2f} seconds")
    print("finish !")