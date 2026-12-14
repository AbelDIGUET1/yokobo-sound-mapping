from dynamixel_sdk import *
import time
import fonctionsmouv
DXL_IDS = None
CENTER = None
SPEEDS = None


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