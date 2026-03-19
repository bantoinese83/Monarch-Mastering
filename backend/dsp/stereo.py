"""
stereo.py — Stereo field management.

Covers:
  - apply_stereo_width() → M/S width expansion/narrowing
  - apply_mono_bass()    → Bass mono alignment for club/radio
"""

from __future__ import annotations

import numpy as np

from .filters import butter_filter, decode_ms, encode_ms


def apply_stereo_width(audio: np.ndarray, width: float) -> np.ndarray:
    """
    Scale the Side channel to widen or narrow the stereo image.

    width > 1.0 → wider, width < 1.0 → narrower, 0.0 → full mono.
    """
    mid, side = encode_ms(audio)
    side *= width
    return decode_ms(mid, side)


def apply_mono_bass(audio: np.ndarray, rate: int, cutoff_hz: float) -> np.ndarray:
    """
    Remove stereo information below cutoff_hz to centre the bass.

    Prevents phase cancellations on mono playback systems and ensures
    low-end coherence on club-sized speakers.
    """
    mid, side = encode_ms(audio)
    side = butter_filter(side, cutoff_hz, rate, "hp")
    return decode_ms(mid, side)
