from dynamixel_sdk import *
import time

# ===========================
# CONFIG
# ===========================

DEVICENAME = '/dev/ttyUSB0'      # Adapter si nécessaire
BAUDRATE = 57600
PROTOCOL_VERSION = 2.0

ADDR_TORQUE_ENABLE = 64
ADDR_GOAL_POSITION = 116

DXL_IDS = [11, 12, 13]

CENTER = [1024, 1200, 2512] #center paper
#CENTER = [1024, 2275, 1025]   #center plastic

# ===========================
# SPEED PROFILES
# ===========================

SPEEDS = {
    "slow": {
        "steps": 50,
        "sleep": 0.04
    },

    "medium": {
        "steps": 35,
        "sleep": 0.025
    },

    "fast": {
        "steps": 25,
        "sleep": 0.020
    }
}

# ===========================
# INIT
# ===========================

portHandler = PortHandler(DEVICENAME)
packetHandler = PacketHandler(PROTOCOL_VERSION)

if not portHandler.openPort():
    print("Failed to open port")
    quit()

if not portHandler.setBaudRate(BAUDRATE):
    print("Failed to set baudrate")
    quit()

for dxl_id in DXL_IDS:
    packetHandler.write1ByteTxRx(
        portHandler,
        dxl_id,
        ADDR_TORQUE_ENABLE,
        1
    )

groupSyncWrite = GroupSyncWrite(
    portHandler,
    packetHandler,
    ADDR_GOAL_POSITION,
    4
)

# ===========================
# FUNCTIONS
# ===========================

def move_all(pos):

    groupSyncWrite.clearParam()

    for dxl_id, p in zip(DXL_IDS, pos):

        param = [
            DXL_LOBYTE(DXL_LOWORD(p)),
            DXL_HIBYTE(DXL_LOWORD(p)),
            DXL_LOBYTE(DXL_HIWORD(p)),
            DXL_HIBYTE(DXL_HIWORD(p))
        ]

        groupSyncWrite.addParam(dxl_id, param)

    groupSyncWrite.txPacket()


def ease_move(start_pos, end_pos, steps, sleep_time):

    for step in range(steps):

        t = step / (steps - 1)

        smooth = t * t * (3 - 2 * t)

        pos = [
            int(
                start_pos[i]
                + smooth * (end_pos[i] - start_pos[i])
            )
            for i in range(3)
        ]

        move_all(pos)
        time.sleep(sleep_time)


def test_motor(motor_id, amplitude, speed):

    params = SPEEDS[speed]

    steps = params["steps"]
    sleep_time = params["sleep"]

    idx = DXL_IDS.index(motor_id)

    print(
        f"\nMotor {motor_id}"
        f" | amplitude={amplitude}"
        f" | speed={speed}"
    )

    start_time = time.time()

    center = CENTER.copy()

    positive = center.copy()
    positive[idx] += amplitude

    negative = center.copy()
    negative[idx] -= amplitude

    ease_move(center, positive, steps, sleep_time)
    time.sleep(1)

    ease_move(positive, center, steps, sleep_time)
    time.sleep(1)

    ease_move(center, negative, steps, sleep_time)
    time.sleep(1)

    ease_move(negative, center, steps, sleep_time)
    time.sleep(2)

    duration = round(time.time() - start_time, 3)

    movement_data = {
        "motor_id": motor_id,
        "amplitude": amplitude,
        "speed": speed,
        "duration": duration
    }

    return movement_data


def test_dual_motor_sync(motor1, motor2, amplitude, speed):

    params = SPEEDS[speed]

    steps = params["steps"]
    sleep_time = params["sleep"]

    idx1 = DXL_IDS.index(motor1)
    idx2 = DXL_IDS.index(motor2)

    start_time = time.time()

    center = CENTER.copy()

    positive = center.copy()
    positive[idx1] += amplitude
    positive[idx2] -= amplitude

    negative = center.copy()
    negative[idx1] -= amplitude
    negative[idx2] += amplitude

    ease_move(center, positive, steps, sleep_time)
    time.sleep(1)

    ease_move(positive, center, steps, sleep_time)
    time.sleep(1)

    ease_move(center, negative, steps, sleep_time)
    time.sleep(1)

    ease_move(negative, center, steps, sleep_time)
    time.sleep(2)

    duration = round(time.time() - start_time, 3)

    return {
        "motor_id": f"{motor1}-{motor2}",
        "amplitude": amplitude,
        "speed": speed,
        "duration": duration
    }

def test_triple_motor_sync(amplitude, speed):

    params = SPEEDS[speed]

    steps = params["steps"]
    sleep_time = params["sleep"]

    start_time = time.time()

    center = CENTER.copy()

    positive = center.copy()

    # M11 +
    positive[0] += amplitude

    # M12 +
    positive[1] += amplitude

    # M13 -
    positive[2] -= amplitude

    negative = center.copy()

    # inverse
    negative[0] -= amplitude
    negative[1] -= amplitude
    negative[2] += amplitude

    print(
        f"\nTriple Sync"
        f" | amplitude={amplitude}"
        f" | speed={speed}"
    )

    ease_move(center, positive, steps, sleep_time)
    time.sleep(0.5)

    ease_move(positive, negative, steps, sleep_time)
    time.sleep(0.5)

    ease_move(negative, center, steps, sleep_time)
    time.sleep(1)

    duration = round(time.time() - start_time, 3)

    return {
        "motor_id": "11-12-13",
        "amplitude": amplitude,
        "speed": speed,
        "duration": duration
    }

def test_dual_motor_async(
    motor1,
    amp1,
    speed1,
    motor2,
    amp2,
    speed2
):

    params1 = SPEEDS[speed1]
    params2 = SPEEDS[speed2]

    idx1 = DXL_IDS.index(motor1)
    idx2 = DXL_IDS.index(motor2)

    center = CENTER.copy()

    steps = max(
        params1["steps"],
        params2["steps"]
    )

    sleep_time = min(
        params1["sleep"],
        params2["sleep"]
    )

    start_time = time.time()

    for step in range(steps):

        t = step / (steps - 1)

        pos = center.copy()

        if step < params1["steps"]:

            t1 = step / max(
                params1["steps"] - 1,
                1
            )

            smooth1 = t1 * t1 * (3 - 2 * t1)

            pos[idx1] = int(
                center[idx1]
                + smooth1 * amp1
            )

        else:

            pos[idx1] = center[idx1] + amp1

        if step < params2["steps"]:

            t2 = step / max(
                params2["steps"] - 1,
                1
            )

            smooth2 = t2 * t2 * (3 - 2 * t2)

            pos[idx2] = int(
                center[idx2]
                - smooth2 * amp2
            )

        else:

            pos[idx2] = center[idx2] - amp2

        move_all(pos)

        time.sleep(sleep_time)

    time.sleep(1)

    ease_move(
        pos,
        center,
        steps,
        sleep_time
    )

    duration = round(
        time.time()
        - start_time,
        3
    )

    return {
        "motor_id": f"{motor1}-{motor2}",
        "amplitude": f"{amp1}/{amp2}",
        "speed": f"{speed1}/{speed2}",
        "duration": duration
    }


# ===========================
# TEST LIST
# ===========================
tests = []

# ===========================
# SINGLE MOTORS
# ===========================
amplitudes = [
    200, 
    400, 
    800
    ]

for motor_id in [11, 12, 13]:

    for amplitude in [200, 400, 800]:

        for speed in ["slow", "medium", "fast"]:

            tests.append(
                (
                    "single",
                    f"M{motor_id}_A{amplitude}_{speed}",
                    motor_id,
                    amplitude,
                    speed
                )
            )

# ===========================
# DUAL SYNC
# ===========================

dual_pairs = [
    (11, 12),
    (11, 13),
    (12, 13)
]

for m1, m2 in dual_pairs:

    for amplitude, speed in [
        (200, "slow"),
        (400, "medium"),
        (800, "fast")
    ]:

        tests.append(
            (
                "dual",
                f"M{m1}_M{m2}_A{amplitude}_{speed}",
                (m1, m2),
                amplitude,
                speed
            )
        )

# ===========================
# TRIPLE SYNC
# ===========================

for amplitude, speed in [
    (200, "slow"),
    (400, "medium"),
    (800, "fast")
]:

    tests.append(
        (
            "triple",
            f"M11_M12_M13_A{amplitude}_{speed}",
            None,
            amplitude,
            speed
        )
    )

async_tests = [

    # M11 vs M13
    ("M11_A200_slow_M13_A800_fast", (11, 200, "slow"),   (13, 800, "fast")),
    ("M11_A800_fast_M13_A200_slow", (11, 800, "fast"),   (13, 200, "slow")),

    ("M11_A400_medium_M13_A800_fast", (11, 400, "medium"), (13, 800, "fast")),
    ("M11_A800_fast_M13_A400_medium", (11, 800, "fast"),   (13, 400, "medium")),

    # M11 vs M12
    ("M11_A200_slow_M12_A800_fast", (11, 200, "slow"),   (12, 800, "fast")),
    ("M11_A800_fast_M12_A200_slow", (11, 800, "fast"),   (12, 200, "slow")),

    ("M11_A400_medium_M12_A800_fast", (11, 400, "medium"), (12, 800, "fast")),
    ("M11_A800_fast_M12_A400_medium", (11, 800, "fast"),   (12, 400, "medium")),

    # M12 vs M13
    ("M12_A200_slow_M13_A800_fast", (12, 200, "slow"),   (13, 800, "fast")),
    ("M12_A800_fast_M13_A200_slow", (12, 800, "fast"),   (13, 200, "slow")),

    ("M12_A400_medium_M13_A800_fast", (12, 400, "medium"), (13, 800, "fast")),
    ("M12_A800_fast_M13_A400_medium", (12, 800, "fast"),   (13, 400, "medium")),

]
# ===========================
# MAIN
# ===========================

if __name__ == "__main__":

    try:

        print("Going to center...")

        move_all(CENTER)

        time.sleep(3)

        movement_results = []

        # ======================
        # SINGLE + SYNC TESTS
        # ======================

        for test_type, name, target, amplitude, speed in tests:

            print("\n" + "=" * 50)
            print(name)
            print("=" * 50)

            if test_type == "single":

                movement_data = test_motor(
                    target,
                    amplitude,
                    speed
                )

            elif test_type == "dual":

                movement_data = test_dual_motor_sync(
                    target[0],
                    target[1],
                    amplitude,
                    speed
                )

            elif test_type == "triple":

                movement_data = test_triple_motor_sync(
                    amplitude,
                    speed
                )

            movement_results.append(
                movement_data
            )

            print("Movement data:")
            print(movement_data)

        # ======================
        # ASYNC TESTS
        # ======================

        print("\n" + "=" * 60)
        print("ASYNC TESTS")
        print("=" * 60)

        for name, motor_a, motor_b in async_tests:

            print("\n" + "=" * 50)
            print(name)
            print("=" * 50)

            movement_data = test_dual_motor_async(

                motor_a[0],
                motor_a[1],
                motor_a[2],

                motor_b[0],
                motor_b[1],
                motor_b[2]

            )

            movement_results.append(
                movement_data
            )

            print("Movement data:")
            print(movement_data)

        print("\nAll tests completed.")

        print("\nMovement summary:")

        for result in movement_results:
            print(result)

    finally:

        move_all(CENTER)

        for dxl_id in DXL_IDS:

            packetHandler.write1ByteTxRx(
                portHandler,
                dxl_id,
                ADDR_TORQUE_ENABLE,
                0
            )

        portHandler.closePort()

        print("\nDone.")