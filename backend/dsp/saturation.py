"""
saturation.py — Harmonic saturation and spectral enhancement.

Parallel saturation gains are renormalised if their sum drifts from unity.
"""

from __future__ import annotations

import numpy as np

from .filters import high_shelf
from .jit_kernels import jit_exciter, jit_tape_saturate, jit_tube_saturate


def apply_parallel_saturation(
    audio: np.ndarray,
    tube_drive: float,
    tape_drive: float,
    *,
    dry: float = 0.56,
    tube_wet: float = 0.22,
    tape_wet: float = 0.22,
) -> np.ndarray:
    """
    Parallel tube + tape: configurable dry/wet gains (renormalised to sum ≈ 1).

    More dry preserves transients; wet adds harmonic density without full-series fuzz.
    """
    s = dry + tube_wet + tape_wet
    if s > 1e-9:
        dry = dry / s
        tube_wet = tube_wet / s
        tape_wet = tape_wet / s
    tube = jit_tube_saturate(audio, tube_drive)
    tape = jit_tape_saturate(audio, tape_drive)
    return audio * dry + tube * tube_wet + tape * tape_wet


def apply_air_shelf(audio: np.ndarray, rate: int, gain_db: float, shelf_hz: float) -> np.ndarray:
    """Boost extreme highs for air; no-op if gain is negligible."""
    if gain_db < 0.01:
        return audio
    return high_shelf(audio, shelf_hz, rate, gain_db)


def apply_exciter(
    audio: np.ndarray,
    rate: int,
    drive: float,
    hp_hz: float,
    wet: float = 0.1,
) -> np.ndarray:
    """
    HF harmonic exciter. `wet` is the blend into jit_exciter (typ. 0.08–0.12).
    """
    alpha = np.exp(-2.0 * np.pi * hp_hz / rate)
    w = float(np.clip(wet, 0.0, 0.25))
    return jit_exciter(audio, drive, alpha, w)
