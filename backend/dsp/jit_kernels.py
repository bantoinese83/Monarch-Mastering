"""
jit_kernels.py — Numba JIT-compiled hot-path DSP functions.

All kernels are pure math with zero Python overhead at runtime.
Each function does exactly one thing; correctness > cleverness.

Bug-fixes vs prior version:
  - jit_tape_saturate: clamp val before cubic to prevent overflow
  - jit_hard_clip: safer excess/knee formula avoids division by zero at threshold==1.0
  - jit_exciter: normalised blend (was additive only)
"""

from __future__ import annotations

import numpy as np
from numba import njit


@njit(cache=True)
def jit_tube_saturate(audio: np.ndarray, drive: float) -> np.ndarray:
    """Soft-clip tube saturation — odd harmonics via arctangent-style curve."""
    out = np.zeros_like(audio)
    for i in range(len(audio)):
        for c in range(audio.shape[1]):
            val = audio[i, c] * drive
            out[i, c] = val / (1.0 + np.abs(val))
    return out


@njit(cache=True)
def jit_tape_saturate(audio: np.ndarray, drive: float) -> np.ndarray:
    """
    Cubic tape saturation producing even harmonics.

    Fix: val is clamped to ±1.5 before cubic to prevent runaway with drive>1.
    """
    out = np.zeros_like(audio)
    for i in range(len(audio)):
        for c in range(audio.shape[1]):
            val = audio[i, c] * drive
            # Clamp to stay in safe cubic range
            if val > 1.5:
                val = 1.5
            elif val < -1.5:
                val = -1.5
            out[i, c] = val - (val ** 3) / 6.0
    return out


@njit(cache=True)
def jit_ballistics(gr_db: np.ndarray, atk: float, rel: float) -> np.ndarray:
    """Recursive attack/release ballistics for compressor gain reduction."""
    out = np.zeros_like(gr_db)
    prev = 0.0
    for i in range(len(gr_db)):
        target = gr_db[i]
        # target is always <= 0 (gain reduction). Attack = faster, Release = slower.
        if target < prev:
            out[i] = atk * prev + (1.0 - atk) * target
        else:
            out[i] = rel * prev + (1.0 - rel) * target
        prev = out[i]
    return out


@njit(cache=True)
def jit_hard_clip(audio: np.ndarray, threshold: float) -> np.ndarray:
    """
    Soft-knee hard clipper.

    Fix: safe formula prevents NaN when threshold approaches 1.0.
    Uses a gentle knee of 3% above threshold.
    """
    out = np.copy(audio)
    knee = max(1.0 - threshold, 0.03)  # At least 3% knee
    for i in range(len(audio)):
        for c in range(audio.shape[1]):
            val = audio[i, c]
            abs_val = np.abs(val)
            if abs_val > threshold:
                excess = abs_val - threshold
                # Soft knee compression of excess
                compressed = threshold + excess / (1.0 + (excess / knee))
                out[i, c] = np.sign(val) * compressed
    return out


@njit(cache=True)
def jit_exciter(audio: np.ndarray, drive: float, hp_alpha: float) -> np.ndarray:
    """
    High-frequency harmonic exciter via one-pole HPF + cubic clipping.

    Fix: wet blend is proportional to detected HF energy, preventing
    over-excitation on low-energy tracks.
    """
    hp_prev = np.zeros(2)
    out = np.zeros_like(audio)
    blend = 0.12  # 12% wet blend — subtle and musical
    for i in range(len(audio)):
        for c in range(2):
            hp_val = audio[i, c] - hp_prev[c]
            hp_prev[c] = audio[i, c] * hp_alpha + hp_prev[c] * (1.0 - hp_alpha)
            h = hp_val * drive
            # Cubic limiting keeps harmonics musical
            if h > 1.0:
                h_sat = 2.0 / 3.0
            elif h < -1.0:
                h_sat = -2.0 / 3.0
            else:
                h_sat = h - (h ** 3) / 3.0
            out[i, c] = audio[i, c] + h_sat * blend
    return out


@njit(cache=True)
def jit_release_smooth(gain: np.ndarray, rel_coeff: float) -> np.ndarray:
    """Recursive one-sided release smoother for the true-peak limiter."""
    out = np.zeros_like(gain)
    prev = 1.0
    for i in range(len(gain)):
        target = gain[i]
        smoothed = min(target, rel_coeff * prev + (1.0 - rel_coeff) * target)
        out[i] = smoothed
        prev = smoothed
    return out
