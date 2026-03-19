"""
saturation.py — Harmonic saturation and spectral enhancement.

Covers:
  - apply_parallel_saturation() → Tube + Tape parallel blend
  - apply_air_shelf()           → High-frequency air/presence shelf
  - apply_exciter()             → Psychoacoustic HF exciter
"""

from __future__ import annotations

import numpy as np

from .filters import high_shelf
from .jit_kernels import jit_exciter, jit_tape_saturate, jit_tube_saturate


def apply_parallel_saturation(audio: np.ndarray, tube_drive: float, tape_drive: float) -> np.ndarray:
    """
    Blend the original signal 50/50 with Tube and Tape saturation (25% each).

    Parallel processing preserves transient clarity while adding warmth.
    """
    tube = jit_tube_saturate(audio, tube_drive)
    tape = jit_tape_saturate(audio, tape_drive)
    return (audio * 0.5) + (tube * 0.25) + (tape * 0.25)


def apply_air_shelf(audio: np.ndarray, rate: int, gain_db: float, shelf_hz: float) -> np.ndarray:
    """
    Boost extreme highs (16 kHz+) to add 'air' presence found in radio mixes.

    No-op if gain is negligible (< 0.01 dB).
    """
    if gain_db < 0.01:
        return audio
    return high_shelf(audio, shelf_hz, rate, gain_db)


def apply_exciter(audio: np.ndarray, rate: int, drive: float, hp_hz: float) -> np.ndarray:
    """
    Blend generated high-frequency harmonics into the signal for shimmer.

    Uses a one-pole HPF to isolate highs, then cubic saturation to generate
    harmonics, blended at 15% wet.
    """
    alpha = np.exp(-2.0 * np.pi * hp_hz / rate)
    return jit_exciter(audio, drive, alpha)
