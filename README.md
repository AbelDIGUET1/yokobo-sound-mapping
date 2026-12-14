# Yokobo – Sound Analysis & Sound Mapping of a Social Robot

Research internship at **GVLab, University of Tokyo** (Prof. Gentiane Venture) – April to July 2026.

<p align="center">
  <img src="images/yokobo_paper.jpg" width="320" alt="Paper version of Yokobo">
</p>

**Yokobo** is a bowl-shaped social robot driven by 3 Dynamixel motors and 2 Raspberry Pi.
The goal of this project was to understand **what sounds the robot makes when it moves**, and to group those sounds automatically, so that future work can link sound families to behaviours or emotions.

## What I did

**1. Robot restoration & paper version**
- Repaired the embedded system (Raspberry Pi, motors, wiring) of the original plastic robot.
- Assembled a new **paper version** of Yokobo (with Takeo, a Japanese paper company): designed adapter parts in Fusion 360 and 3D-printed them, configured the new motors.
- Wrote a 10-minute demonstration script used in a pilot user study comparing the paper and plastic robots.

**2. Sound mapping (machine learning)**
- Automated recording of **51 movements** (each motor alone and combined, 3 amplitudes × 3 speeds).
- Extracted **16 audio features** per recording: RMS, spectral centroid, zero-crossing rate and 13 MFCCs (`librosa`).
- Normalised the features, reduced them with **PCA** and grouped the sounds with **K-Means** (K = 4, elbow method).
- Compared the plastic and paper versions.

## Results

| | Plastic | Paper |
|---|---|---|
| Mean loudness (RMS) | 0.0043 | 0.0023 |
| Clusters found | 4 | 4 |

- The paper robot is about **2× quieter** than the plastic one.
- Motor M13 gives the most high-pitched, irregular sounds; M12 the deepest and smoothest.
- The 4 clusters are clearly separated in PCA space (≈ 60 % of the variance kept). Each sound file is sorted into its cluster folder, so similar sounds can be listened to together.

<p align="center">
  <img src="images/pca_kmeans_plastic.png" width="48%" alt="PCA + K-Means, plastic">
  <img src="images/rms_by_motor_plastic.png" width="48%" alt="RMS by motor">
</p>

## Repository structure

```
src/                     sound-mapping pipeline
  mouvementslowmedfast.py  movement sets (1, 2 or 3 motors, sync/async)
  fonctionsmouv.py         Dynamixel motor helpers
  rec.py                   audio recording
  analysis.py              audio feature extraction (RMS, centroid, ZCR, MFCC)
  experiment.py            runs every movement, records it, saves the features to CSV
  csvstudy.py              plots of the features per motor / amplitude / speed
  pcavisualisation.py      PCA projection
  elbow.py                 choice of K
  kmeans.py                clustering + sorting of the .wav files by cluster
demo/                    motion scripts used for the pilot experiment
data/                    extracted features and cluster labels (plastic / paper)
images/                  figures
```

## Run the analysis

```bash
pip install -r requirements.txt
python src/pcavisualisation.py   # PCA plot
python src/elbow.py              # elbow method
python src/kmeans.py             # clustering
```
Run the scripts from the repository root. The CSV file (plastic or paper) is chosen at the top of each script. The scripts in `demo/` and `experiment.py` need the real robot (Dynamixel motors on a serial port).

## Tools
Python · librosa · scikit-learn · pandas · matplotlib · Dynamixel SDK · Raspberry Pi · Fusion 360 · 3D printing
