import pandas as pd

from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

# =====================================
# CSV
# =====================================

#CSV_FILE = "data/plastic/csv/featurespla.csv"
CSV_FILE = "data/papier/csv/featurespap.csv"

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
# PCA
# =====================================

pca = PCA(n_components=2)

X_pca = pca.fit_transform(X_scaled)

variance = round(
    100 * sum(pca.explained_variance_ratio_),
    2
)

print(
    f"\nVariance retenue : {variance}%"
)

# =====================================
# PCA UNIQUE
# =====================================

plt.figure(figsize=(12, 8))

for i, row in df.iterrows():

    motor = str(row["motor_id"])
    speed = str(row["speed"])

    # -------------------------
    # COULEURS
    # -------------------------

    if motor == "11":

        color = "red"

    elif motor == "12":

        color = "green"

    elif motor == "13":

        color = "blue"

    elif motor == "11-12":

        color = "gold"

    elif motor == "11-13":

        color = "purple"

    elif motor == "12-13":

        color = "cyan"

    elif motor == "11-12-13":

        color = "black"

    else:

        color = "gray"

    # -------------------------
    # FORMES
    # -------------------------

    if "/" in speed:

        marker = "^"      # Async

    elif "-" in motor:

        marker = "s"      # Sync

    else:

        marker = "o"      # Simple

    plt.scatter(
        X_pca[i, 0],
        X_pca[i, 1],
        c=color,
        marker=marker,
        s=140,
        edgecolors="black",
        linewidths=0.8
    )

# =====================================
# LEGENDE
# =====================================

legend_elements = [

    # moteurs

    Line2D(
        [0],[0],
        marker='o',
        color='w',
        label='M11',
        markerfacecolor='red',
        markeredgecolor='black',
        markersize=10
    ),

    Line2D(
        [0],[0],
        marker='o',
        color='w',
        label='M12',
        markerfacecolor='green',
        markeredgecolor='black',
        markersize=10
    ),

    Line2D(
        [0],[0],
        marker='o',
        color='w',
        label='M13',
        markerfacecolor='blue',
        markeredgecolor='black',
        markersize=10
    ),

    Line2D(
        [0],[0],
        marker='o',
        color='w',
        label='M11-M12',
        markerfacecolor='gold',
        markeredgecolor='black',
        markersize=10
    ),

    Line2D(
        [0],[0],
        marker='o',
        color='w',
        label='M11-M13',
        markerfacecolor='purple',
        markeredgecolor='black',
        markersize=10
    ),

    Line2D(
        [0],[0],
        marker='o',
        color='w',
        label='M12-M13',
        markerfacecolor='cyan',
        markeredgecolor='black',
        markersize=10
    ),

    Line2D(
        [0],[0],
        marker='o',
        color='w',
        label='M11-M12-M13',
        markerfacecolor='black',
        markeredgecolor='black',
        markersize=10
    ),

    # types

    Line2D(
        [0],[0],
        marker='o',
        color='black',
        label='Simple',
        markerfacecolor='white',
        markersize=10
    ),

    Line2D(
        [0],[0],
        marker='s',
        color='black',
        label='Sync',
        markerfacecolor='white',
        markersize=10
    ),

    Line2D(
        [0],[0],
        marker='^',
        color='black',
        label='Async',
        markerfacecolor='white',
        markersize=10
    )

]

plt.legend(
    handles=legend_elements,
    bbox_to_anchor=(1.02, 1),
    loc="upper left"
)

plt.xlabel("PC1")
plt.ylabel("PC2")

plt.title(
    f"PCA - Motors and Movement Types ({variance}% variance retained)"
)

plt.grid(alpha=0.3)

plt.tight_layout()

plt.show()