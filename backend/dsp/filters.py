"""
filters.py — Linear DSP filters.

Covers:
- Mid/Side matrix encode & decode
- Butterworth and Linkwitz-Riley band filters
- Peaking shelf and tilt EQ biquads
"""

from __future__ import annotations

import numpy as np
import scipy.signal as sig


def encode_ms(audio: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Encode stereo L/R into Mid/Side components."""
    mid = 0.5 * (audio[:, 0] + audio[:, 1])
    side = 0.5 * (audio[:, 0] - audio[:, 1])
    return mid, side


def decode_ms(mid: np.ndarray, side: np.ndarray) -> np.ndarray:
    """Decode Mid/Side back into stereo L/R."""
    return np.stack([mid + side, mid - side], axis=1)


def butter_filter(data: np.ndarray, cutoff: float, fs: int, btype: str) -> np.ndarray:
    """Second-order Butterworth filter (high-pass or low-pass)."""
    sos = sig.butter(2, cutoff, btype=btype, fs=fs, output="sos")
    return sig.sosfiltfilt(sos, data, axis=0)


def lr4_filter(data: np.ndarray, cutoff: float, fs: int, btype: str) -> np.ndarray:
    """Linkwitz-Riley 4th-order filter (phase-perfect crossover)."""
    sos = sig.butter(2, cutoff, btype=btype, fs=fs, output="sos")
    return sig.sosfiltfilt(sos, data, axis=0)


def tilt_filter(data: np.ndarray, fs: int, gain_db: float, f0: float = 1000.0) -> np.ndarray:
    """Tilt EQ: applies complementary high and low shelf at f0."""
    if abs(gain_db) < 0.01:
        return data
    data = high_shelf(data, f0, fs, gain_db)
    data = high_shelf(data, f0, fs, -gain_db, btype="low")
    return data


def high_shelf(
    data: np.ndarray,
    f0: float,
    fs: int,
    gain_db: float,
    btype: str = "high",
) -> np.ndarray:
    """
    Peaking shelf biquad filter (high or low shelf).

    Implements the Audio EQ Cookbook biquad coefficients directly so
    we have full control over Q and gain without scipy's bilinear approximation.
    """
    A = 10.0 ** (gain_db / 40.0)
    w0 = 2.0 * np.pi * f0 / fs
    alpha = np.sin(w0) / 2.0 * np.sqrt(2.0)

    if btype == "high":
        b0 = A * ((A + 1) + (A - 1) * np.cos(w0) + 2 * np.sqrt(A) * alpha)
        b1 = -2 * A * ((A - 1) + (A + 1) * np.cos(w0))
        b2 = A * ((A + 1) + (A - 1) * np.cos(w0) - 2 * np.sqrt(A) * alpha)
        a0 = (A + 1) - (A - 1) * np.cos(w0) + 2 * np.sqrt(A) * alpha
        a1 = 2 * ((A - 1) - (A + 1) * np.cos(w0))
        a2 = (A + 1) - (A - 1) * np.cos(w0) - 2 * np.sqrt(A) * alpha
    else:
        b0 = A * ((A + 1) - (A - 1) * np.cos(w0) + 2 * np.sqrt(A) * alpha)
        b1 = 2 * A * ((A - 1) - (A + 1) * np.cos(w0))
        b2 = A * ((A + 1) - (A - 1) * np.cos(w0) - 2 * np.sqrt(A) * alpha)
        a0 = (A + 1) + (A - 1) * np.cos(w0) + 2 * np.sqrt(A) * alpha
        a1 = -2 * ((A - 1) + (A + 1) * np.cos(w0))
        a2 = (A + 1) + (A - 1) * np.cos(w0) - 2 * np.sqrt(A) * alpha

    # SOS + zero-phase along time (axis 0). lfilter defaulted to axis=-1, which
    # incorrectly filtered across L/R channels for [N, 2] stereo buffers.
    b = [b0 / a0, b1 / a0, b2 / a0]
    a_coef = [1.0, a1 / a0, a2 / a0]
    sos = sig.tf2sos(b, a_coef)
    return sig.sosfiltfilt(sos, data, axis=0)
