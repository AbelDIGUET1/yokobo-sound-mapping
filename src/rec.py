import subprocess
import time
import os
from datetime import datetime


AUDIO_FOLDER = "../audio"

record_process = None


def start_recording(filename=None):

    global record_process

    os.makedirs(AUDIO_FOLDER, exist_ok=True)

    if filename is None:
        filename = (
            datetime.now().strftime("%Y%m%d_%H%M%S")
            + ".wav"
        )

    filepath = os.path.join(AUDIO_FOLDER, filename)

    cmd = [
        "arecord",
        "-D", "plughw:3,0",
        "-c1",
        "-r", "48000",
        "-f", "S32_LE",
        filepath
    ]

    record_process = subprocess.Popen(cmd)

    start_time = time.time()

    print(f"Recording started : {filepath}")

    return filepath, start_time


def stop_recording(start_time):

    global record_process

    if record_process is not None:

        record_process.terminate()
        record_process.wait()

    duration = round(
        time.time() - start_time,
        3
    )

    print(f"Recording stopped ({duration}s)")

    return duration


if __name__ == "__main__":

    filepath, t0 = start_recording()

    time.sleep(5)

    duration = stop_recording(t0)

    print(filepath)
    print(duration)
