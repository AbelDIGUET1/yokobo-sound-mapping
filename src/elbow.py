import pandas as pd
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans
import matplotlib.pyplot as plt

#CSV_FILE = "data/plastic/csv/features.csv"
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


scaled_df = pd.DataFrame(
    X_scaled,
    columns=features
)

inertia = []

for k in range(1, 10):

    model = KMeans(
        n_clusters=k,
        random_state=42
    )

    model.fit(X_scaled)

    inertia.append(
        model.inertia_
    )


plt.figure(figsize=(8, 5))

plt.plot(
    range(1, 10),
    inertia,
    marker="o"
)

plt.xlabel("Nombre de clusters (K)")
plt.ylabel("Inertia")

plt.title(
    "Elbow Method"
)

plt.grid()

plt.show()