import os
import shutil

import pandas as pd

from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans


# =====================================
# CONFIG
# =====================================

#paper
#CSV_FILE = "data/papier/csv/featurespap.csv"
#AUDIO_FOLDER = "data/papier/wav"
#OUTPUT_FOLDER = r"data/papier/sort"

#plastic
CSV_FILE = "data/plastic/csv/featurespla.csv"
AUDIO_FOLDER = "data/plastic/wav"
OUTPUT_FOLDER = r"data/plastic/sort"

CLUSTER_CSV = os.path.join(
OUTPUT_FOLDER,
"clusters.csv"
)

N_CLUSTERS = 4 #selected w/elbow, method could be 5 or 6


# =====================================
# LOAD CSV
# =====================================

df = pd.read_csv(CSV_FILE)


# =====================================
# FEATURES
# =====================================

features = [
    "rms",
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
]


# =====================================
# NORMALISATION
# =====================================

X = df[features]

scaler = StandardScaler()

X_scaled = scaler.fit_transform(X)


# =====================================
# KMEANS
# =====================================

kmeans = KMeans(
    n_clusters=N_CLUSTERS,
    random_state=42,
    n_init=10
)

clusters = kmeans.fit_predict(
    X_scaled
)

df["cluster"] = clusters


# =====================================
# SAVE CSV
# =====================================

df.to_csv(
    CLUSTER_CSV,
    index=False
)


# =====================================
# CREATION DOSSIERS
# =====================================

os.makedirs(
    OUTPUT_FOLDER,
    exist_ok=True
)

for i in range(N_CLUSTERS):

    os.makedirs(
        os.path.join(
            OUTPUT_FOLDER,
            f"cluster_{i}"
        ),
        exist_ok=True
    )


# =====================================
# COPIE WAVS
# =====================================

for _, row in df.iterrows():

    wav_file = row["wav_file"]

    cluster = row["cluster"]

    source = os.path.join(
        AUDIO_FOLDER,
        wav_file
    )

    destination = os.path.join(
        OUTPUT_FOLDER,
        f"cluster_{cluster}",
        wav_file
    )

    if os.path.exists(source):

        shutil.copy(
            source,
            destination
        )

    else:

        print(
            f"Introuvable : {wav_file}"
        )


# =====================================
# AFFICHAGE CLUSTERS
# =====================================

for cluster in range(N_CLUSTERS):

    print(
        f"\n================================"
    )

    print(
        f"\nCLUSTER {cluster}"
    )

    print(
        f"\n================================"
    )

    subset = df[
        df["cluster"] == cluster
    ]

    print(
        f"\nNombre de fichiers : {len(subset)}"
    )

    # ==========================
    # MOTEURS
    # ==========================

    motor_count = {
        "M11": 0,
        "M12": 0,
        "M13": 0
    }

    for motor in subset["motor_id"]:

        motor = str(motor)

        if "11" in motor:
            motor_count["M11"] += 1

        if "12" in motor:
            motor_count["M12"] += 1

        if "13" in motor:
            motor_count["M13"] += 1

    print("\nMoteurs :\n")

    for motor, count in motor_count.items():

        print(
            f"{motor} : {count}"
        )

    # ==========================
    # TYPES
    # ==========================

    simple = 0
    sync = 0
    async_count = 0

    for _, row in subset.iterrows():

        speed = str(row["speed"])
        motor = str(row["motor_id"])

        if "/" in speed:

            async_count += 1

        elif "-" in motor:

            sync += 1

        else:

            simple += 1

    print("\nTypes :\n")

    print(f"Simple : {simple}")
    print(f"Sync   : {sync}")
    print(f"Async  : {async_count}")

    # ==========================
    # AMPLITUDES
    # ==========================

    print("\nAmplitudes :\n")

    amplitude_counts = (
        subset["amplitude"]
        .value_counts()
        .sort_index()
    )

    print(
        amplitude_counts.to_string()
    )

    # ==========================
    # VITESSES
    # ==========================

    print("\nVitesses :\n")

    speed_counts = (
        subset["speed"]
        .value_counts()
    )

    print(
        speed_counts.to_string()
    )

    # ==========================
    # MOYENNES ACOUSTIQUES
    # ==========================

    print("\nMoyennes acoustiques :\n")

    print(
        f"RMS moyen : "
        f"{subset['rms'].mean():.6f}"
    )

    print(
        f"Centroid moyen : "
        f"{subset['spectral_centroid'].mean():.2f} Hz"
    )

    print(
        f"ZCR moyen : "
        f"{subset['zcr'].mean():.4f}"
    )

    # ==========================
    # FICHIERS
    # ==========================

    print("\nFichiers :\n")

    for wav in subset["wav_file"]:

        print(wav)

print("\nDone.")