import csv
import os
from datetime import datetime

from rec import start_recording, stop_recording
from analysis import analyze

from mouvementslowmedfast import (
    tests,
    async_tests,
    test_motor,
    test_dual_motor_sync,
    test_triple_motor_sync,
    test_dual_motor_async
)



CSV_FILE = "../data/features.csv"


def write_header_if_needed():

    os.makedirs("../data", exist_ok=True)

    if not os.path.exists(CSV_FILE):

        with open(CSV_FILE, "w", newline="") as f:

            writer = csv.writer(f)

            writer.writerow([

                "timestamp",

                "motor_id",
                "amplitude",
                "speed",
                "duration",

                "wav_file",

                "rms",
                "max_amplitude",
                "dominant_frequency",
                "spectral_centroid",
                "zcr",

                "mfcc_1",
                "mfcc_2",
                "mfcc_3",
                "mfcc_4",
                "mfcc_5",
                "mfcc_6",
                "mfcc_7",
                "mfcc_8",
                "mfcc_9",
                "mfcc_10",
                "mfcc_11",
                "mfcc_12",
                "mfcc_13"
            ])


write_header_if_needed()


# ==================================
# SINGLE + SYNC TESTS
# ==================================

for test_type, name, target, amplitude, speed in tests:

    print("\n" + "=" * 50)
    print(f"Running {name}")
    print("=" * 50)

    wav_name = f"{name}.wav"

    filepath, t0 = start_recording(wav_name)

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

    stop_recording(t0)

    audio_features = analyze(filepath)

    row = {
        "timestamp": datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        ),
        "wav_file": wav_name,
        **movement_data,
        **audio_features
    }

    with open(CSV_FILE, "a", newline="") as f:

        writer = csv.writer(f)

        writer.writerow([

            row["timestamp"],

            row["motor_id"],
            row["amplitude"],
            row["speed"],
            row["duration"],

            row["wav_file"],

            row["rms"],
            row["max_amplitude"],
            row["dominant_frequency"],
            row["spectral_centroid"],
            row["zcr"],

            row["mfcc_1"],
            row["mfcc_2"],
            row["mfcc_3"],
            row["mfcc_4"],
            row["mfcc_5"],
            row["mfcc_6"],
            row["mfcc_7"],
            row["mfcc_8"],
            row["mfcc_9"],
            row["mfcc_10"],
            row["mfcc_11"],
            row["mfcc_12"],
            row["mfcc_13"]
        ])

    print("Saved.")


# ==================================
# ASYNC TESTS
# ==================================

for name, motor_a, motor_b in async_tests:

    print("\n" + "=" * 50)
    print(f"Running {name}")
    print("=" * 50)

    wav_name = f"{name}.wav"

    filepath, t0 = start_recording(wav_name)

    movement_data = test_dual_motor_async(

        motor_a[0],
        motor_a[1],
        motor_a[2],

        motor_b[0],
        motor_b[1],
        motor_b[2]

    )

    stop_recording(t0)

    audio_features = analyze(filepath)

    row = {
        "timestamp": datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        ),
        "wav_file": wav_name,
        **movement_data,
        **audio_features
    }

    with open(CSV_FILE, "a", newline="") as f:

        writer = csv.writer(f)

        writer.writerow([

            row["timestamp"],

            row["motor_id"],
            row["amplitude"],
            row["speed"],
            row["duration"],

            row["wav_file"],

            row["rms"],
            row["max_amplitude"],
            row["dominant_frequency"],
            row["spectral_centroid"],
            row["zcr"],

            row["mfcc_1"],
            row["mfcc_2"],
            row["mfcc_3"],
            row["mfcc_4"],
            row["mfcc_5"],
            row["mfcc_6"],
            row["mfcc_7"],
            row["mfcc_8"],
            row["mfcc_9"],
            row["mfcc_10"],
            row["mfcc_11"],
            row["mfcc_12"],
            row["mfcc_13"]
        ])

    print("Saved.")


print("\nExperiment finished.")