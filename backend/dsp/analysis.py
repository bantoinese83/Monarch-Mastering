"""
analysis.py — Measurement, metering, visualisation, and pre-processing.

Covers:
  - measure_loudness()         → Integrated LUFS (ITU-R BS.1770)
  - measure_true_peak()        → 4x oversampled True-Peak in dBTP
  - measure_dynamic_range()    → DR score (95th–10th percentile RMS)
  - measure_stereo_width_pct() → Side/Total ratio as percentage
  - tpdf_dither()              → Triangular Probability Density Function dither
  - remove_dc()                → DC-offset removal
  - peak_normalize()           → Peak normalization to target dBFS
  - generate_spectrogram()     → Mel-spectrogram PNG for the UI
"""

from __future__ import annotations

import logging

import librosa
import librosa.display
import matplotlib
import numpy as np
import pyloudnorm as pyln
import scipy.signal as sig

matplotlib.use("Agg")  # Thread-safe, no display required
import matplotlib.pyplot as plt

from .filters import encode_ms

logger = logging.getLogger("MasteringEngine")


# ── Measurement ──────────────────────────────────────────────────────────────

def measure_loudness(audio: np.ndarray, rate: int) -> float:
    """Return integrated loudness in LUFS (ITU-R BS.1770-4)."""
    return float(pyln.Meter(rate).integrated_loudness(audio))


def measure_true_peak(audio: np.ndarray, rate: int, os_factor: int = 4, epsilon: float = 1e-12) -> float:
    """Return the true inter-sample peak in dBTP via 4x oversampling."""
    oversampled = sig.resample_poly(audio, os_factor, 1)
    return float(20.0 * np.log10(np.max(np.abs(oversampled)) + epsilon))


def measure_dynamic_range(
    audio: np.ndarray,
    rate: int,
    block_ms: float = 400.0,
    max_dr: float = 30.0,
    epsilon: float = 1e-12,
) -> float:
    """Compute DR score as 95th-percentile minus 10th-percentile block RMS."""
    block = int(block_ms * rate / 1000.0)
    mono = np.mean(audio, axis=1)
    n_blocks = len(mono) // block
    if n_blocks < 2:
        return 0.0
    blocks = mono[: n_blocks * block].reshape(n_blocks, block)
    rms_db = 20.0 * np.log10(np.sqrt(np.mean(blocks ** 2, axis=1) + epsilon) + epsilon)
    return float(np.clip(np.percentile(rms_db, 95) - np.percentile(rms_db, 10), 0.0, max_dr))


def measure_stereo_width_pct(
    audio: np.ndarray,
    scale: float = 200.0,
    max_val: float = 100.0,
    epsilon: float = 1e-12,
) -> int:
    """Return stereo width as an integer percentage (Side / Total RMS ratio)."""
    mid, side = encode_ms(audio)
    mid_rms = np.sqrt(np.mean(mid ** 2) + epsilon)
    side_rms = np.sqrt(np.mean(side ** 2) + epsilon)
    ratio = side_rms / (mid_rms + side_rms + epsilon)
    return int(np.clip(ratio * scale, 0, max_val))


# ── Pre-processing ────────────────────────────────────────────────────────────

def remove_dc(audio: np.ndarray) -> np.ndarray:
    """Remove DC offset by subtracting the channel mean."""
    return audio - np.mean(audio, axis=0)


def peak_normalize(audio: np.ndarray, target_db: float, epsilon: float = 1e-12) -> np.ndarray:
    """Scale audio so its peak equals target_db dBFS."""
    peak = np.max(np.abs(audio))
    return audio * (10 ** (target_db / 20.0) / (peak + epsilon))


def tpdf_dither(audio: np.ndarray, bit_depth: int) -> np.ndarray:
    """Add Triangular Probability Density Function dither noise before bit reduction."""
    lsb = 1.0 / (2 ** (bit_depth - 1))
    noise = np.random.uniform(-lsb, lsb, audio.shape) + np.random.uniform(-lsb, lsb, audio.shape)
    return audio + noise


# ── Visualisation ─────────────────────────────────────────────────────────────

def generate_spectrogram(
    audio: np.ndarray,
    rate: int,
    output_path: str,
    n_mels: int = 128,
    fmax: float = 8000.0,
    dpi: int = 120,
) -> None:
    """
    Render a Mel-spectrogram PNG to disk for the frontend UI.

    Transparent background so it composites cleanly over dark themes.
    """
    try:
        y_mono = np.mean(audio, axis=1) if audio.ndim > 1 else audio
        S = librosa.feature.melspectrogram(y=y_mono, sr=rate, n_mels=n_mels, fmax=fmax)
        S_db = librosa.power_to_db(S, ref=np.max)

        plt.figure(figsize=(12, 4), facecolor="none")
        librosa.display.specshow(S_db, sr=rate, fmax=fmax, cmap="magma", shading="gouraud")
        plt.axis("off")
        plt.tight_layout(pad=0)
        plt.savefig(output_path, dpi=dpi, transparent=True, bbox_inches="tight", pad_inches=0)
        plt.close()
    except Exception as exc:
        logger.error(f"Spectrogram generation failed: {exc}")
