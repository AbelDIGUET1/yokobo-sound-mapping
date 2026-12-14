import numpy as np
import librosa


def analyze(wav_file):

    # ===========================
    # LOAD AUDIO
    # ===========================

    audio, sr = librosa.load(
        wav_file,
        sr=None
    )

    # ===========================
    # RMS
    # ===========================

    rms = np.sqrt(
        np.mean(audio ** 2)
    )

    # ===========================
    # MAX AMPLITUDE
    # ===========================

    max_amplitude = np.max(
        np.abs(audio)
    )

    # ===========================
    # DOMINANT FREQUENCY
    # ===========================

    fft = np.fft.rfft(audio)

    freqs = np.fft.rfftfreq(
        len(audio),
        1 / sr
    )

    dominant_frequency = freqs[
        np.argmax(np.abs(fft))
    ]

    # ===========================
    # SPECTRAL CENTROID
    # ===========================

    centroid = librosa.feature.spectral_centroid(
        y=audio,
        sr=sr
    )

    spectral_centroid = float(
        np.mean(centroid)
    )

    # ===========================
    # ZCR
    # ===========================

    zcr = librosa.feature.zero_crossing_rate(
        y=audio
    )

    zcr_mean = float(
        np.mean(zcr)
    )

    # ===========================
    # MFCC
    # ===========================

    mfcc = librosa.feature.mfcc(
        y=audio,
        sr=sr,
        n_mfcc=13
    )

    mfcc_means = np.mean(
        mfcc,
        axis=1
    )

    # ===========================
    # FEATURES DICT
    # ===========================

    features = {

        "rms":
            round(float(rms), 6),

        "max_amplitude":
            round(float(max_amplitude), 6),

        "dominant_frequency":
            round(float(dominant_frequency), 2),

        "spectral_centroid":
            round(float(spectral_centroid), 2),

        "zcr":
            round(float(zcr_mean), 6)
    }

    for i in range(13):

        features[
            f"mfcc_{i + 1}"
        ] = round(
            float(mfcc_means[i]),
            6
        )

    return features


# ===========================
# TEST
# ===========================

if __name__ == "__main__":

    result = analyze(
        "../audio/test.wav"
    )

    print("\nAudio analysis\n")

    for key, value in result.items():

        print(
            f"{key}: {value}"
        )