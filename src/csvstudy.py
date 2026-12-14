import pandas as pd
import matplotlib.pyplot as plt

plt.ion()

#CSV_FILE = "data/plastic/csv/featurespla.csv"
CSV_FILE = "data/papier/csv/featurespap.csv"

df = pd.read_csv(CSV_FILE)

print("\n================================")
print("MEAN VALUES BY MOTOR")
print("================================")

print(
    df.groupby("motor_id")[
        [
            "rms",
            "spectral_centroid",
            "zcr"
        ]
    ].mean()
)

print("\n================================")
print("MEDIAN VALUES BY MOTOR")
print("================================")

print(
    df.groupby("motor_id")[
        [
            "rms",
            "spectral_centroid",
            "zcr"
        ]
    ].median()
)

# =====================================
# GLOBAL STATISTICS
# =====================================

print("\n================================")
print("GLOBAL STATISTICS")
print("================================")

for feature in [
    "rms",
    "spectral_centroid",
    "zcr",
    "dominant_frequency"
]:

    print(f"\n{feature.upper()}")

    print(
        f"Mean   : {df[feature].mean():.6f}"
    )

    print(
        f"Median : {df[feature].median():.6f}"
    )

    print(
        f"Min    : {df[feature].min():.6f}"
    )

    print(
        f"Max    : {df[feature].max():.6f}"
    )

# =====================================
# RECHERCHE
# =====================================

def search_menu():

    while True:

        print("\n================================")
        print("RECHERCHE MOUVEMENT")
        print("================================")

        print("1 - M11")
        print("2 - M12")
        print("3 - M13")
        print("4 - Sync")
        print("5 - Async")
        print("0 - Retour")

        choice = input("\nChoix : ")

        if choice == "0":
            return

        if choice == "1":
            keyword = "M11"

        elif choice == "2":
            keyword = "M12"

        elif choice == "3":
            keyword = "M13"

        elif choice == "4":
            keyword = "-"

        elif choice == "5":
            keyword = "A"

        else:
            continue

        results = df[
            df["wav_file"]
            .str.contains(
                keyword,
                case=False,
                na=False
            )
        ]

        print("\nRésultats :\n")

        for i, row in enumerate(
            results["wav_file"],
            start=1
        ):
            print(i, "-", row)

        print("\n0 - Retour")

        choice = input(
            "\nNuméro du mouvement : "
        )

        if choice == "0":
            continue

        try:

            idx = int(choice) - 1

            row = results.iloc[idx]

            print("\n===================")
            print(row["wav_file"])
            print("===================\n")

            print(row.to_string())

        except:
            print("\nChoix invalide")


# =====================================
# TOP / BOTTOM
# =====================================

def top_bottom():

    while True:

        print("\n================================")
        print("TOP / BOTTOM")
        print("================================")

        print("1 - RMS")
        print("2 - Spectral Centroid")
        print("3 - ZCR")
        print("4 - Dominant Frequency")
        print("0 - Retour")

        c = input("\nChoix : ")

        if c == "0":
            return

        feature_map = {

            "1": "rms",
            "2": "spectral_centroid",
            "3": "zcr",
            "4": "dominant_frequency"
        }

        if c not in feature_map:
            continue

        feature = feature_map[c]

        print("\n1 - Top")
        print("2 - Bottom")

        mode = input("\nChoix : ")

        if mode == "1":

            result = df.sort_values(
                feature,
                ascending=False
            )

        else:

            result = df.sort_values(
                feature,
                ascending=True
            )

        print("\n")

        print(
            result[
                [
                    "wav_file",
                    feature
                ]
            ].head(10)
        )


# =====================================
# GRAPHIQUES
# =====================================

def graph_menu():

    while True:

        print("\n================================")
        print("GRAPHIQUES")
        print("================================")

        print("1 - M11")
        print("2 - M12")
        print("3 - M13")
        print("4 - Sync")
        print("5 - Async")
        print("6 - Tout")
        print("0 - Retour")

        choice = input("\nChoix : ")

        if choice == "0":
            return

        if choice == "1":

            subset = df[
                df["wav_file"]
                .str.contains("M11")
            ]

            group_name = "M11"

        elif choice == "2":

            subset = df[
                df["wav_file"]
                .str.contains("M12")
            ]

            group_name = "M12"

        elif choice == "3":

            subset = df[
                df["wav_file"]
                .str.contains("M13")
            ]

            group_name = "M13"

        elif choice == "4":

            subset = df[
                df["motor_id"]
                .astype(str)
                .str.contains("-")
            ]

            group_name = "SYNC"

        elif choice == "5":

            subset = df[
                df["speed"]
                .astype(str)
                .str.contains("/")
            ]

            group_name = "ASYNC"

        elif choice == "6":

            subset = df

            group_name = "ALL"

        else:

            continue

        print("\nCatégorie")

        print("1 - RMS")
        print("2 - Spectral Centroid")
        print("3 - ZCR")
        print("4 - Dominant Frequency")

        c = input("\nChoix : ")

        feature_map = {

            "1": "rms",
            "2": "spectral_centroid",
            "3": "zcr",
            "4": "dominant_frequency"
        }

        if c not in feature_map:
            continue

        feature = feature_map[c]

        plt.figure(
            figsize=(16, 6)
        )

        plt.bar(
            subset["wav_file"],
            subset[feature]
        )

        plt.xticks(
            rotation=90
        )

        plt.ylabel(
            feature
        )

        plt.title(
            f"{group_name} - {feature}"
        )

        plt.ylim(
            0,
            df[feature].max() * 1.1
        )

        plt.tight_layout()

        plt.show(block=False)
        plt.pause(0.1)

# =====================================
# COMPARAISON
# =====================================
def compare_menu():

    while True:

        print("\n================================")
        print("COMPARAISON MOTEURS")
        print("================================")

        print("1 - RMS")
        print("2 - Spectral Centroid")
        print("3 - ZCR")
        print("4 - Dominant Frequency")
        print("0 - Retour")

        c = input("\nChoix : ")

        if c == "0":
            return

        feature_map = {

            "1": "rms",
            "2": "spectral_centroid",
            "3": "zcr",
            "4": "dominant_frequency"
        }

        if c not in feature_map:
            continue

        feature = feature_map[c]

        plt.figure(
            figsize=(14, 6)
        )

        labels = [
            "200_s",
            "200_m",
            "200_f",
            "400_s",
            "400_m",
            "400_f",
            "800_s",
            "800_m",
            "800_f"
        ]

        colors = {
            "11": "red",
            "12": "green",
            "13": "blue"
        }

        for motor_id in ["11", "12", "13"]:

            subset = df[
                df["motor_id"]
                .astype(str)
                == motor_id
            ].copy()

            subset["speed"] = pd.Categorical(
                subset["speed"],
                categories=[
                    "slow",
                    "medium",
                    "fast"
                ],
                ordered=True
            )

            subset = subset.sort_values(
                ["amplitude", "speed"]
            )

            plt.plot(

                labels,

                subset[feature],

                marker="o",

                linewidth=2,

                color=colors[motor_id],

                label=f"M{motor_id}"
            )

        plt.title(
            f"M11 vs M12 vs M13 ({feature})"
        )

        plt.xlabel(
            "Amplitude / Speed"
        )

        plt.ylabel(
            feature
        )

        plt.ylim(
            0,
            df[feature].max() * 1.1
        )

        plt.grid(
            alpha=0.3
        )

        plt.legend()

        plt.tight_layout()

        plt.show(block=False)

        plt.pause(0.1)

# =====================================
# MENU PRINCIPAL
# =====================================

while True:

    print("\n================================")
    print("YOKOBO DATA EXPLORER")
    print("================================")

    print("1 - Rechercher mouvement")
    print("2 - Top / Bottom")
    print("3 - Graphiques")
    print("4 - Comparaison moteurs")
    print("0 - Quitter")

    choice = input("\nChoix : ")

    if choice == "1":

        search_menu()

    elif choice == "2":

        top_bottom()

    elif choice == "3":

        graph_menu()
    
    elif choice == "4":

        compare_menu()

    elif choice == "0":

        print("\nExit")

        plt.close('all')

        break