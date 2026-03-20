"""
stereo.py — Stereo field management.

`apply_stereo_width_split` widens only above a crossover so lows/low-mids stay stable.
"""

from __future__ import annotations

import numpy as np

from .filters import butter_filter, decode_ms, encode_ms, lr4_filter


def apply_stereo_width(audio: np.ndarray, width: float) -> np.ndarray:
    """
    Scale the Side channel to widen or narrow the stereo image.

    width > 1.0 → wider, width < 1.0 → narrower, 0.0 → full mono.
    """
    mid, side = encode_ms(audio)
    side *= width
    return decode_ms(mid, side)


def apply_stereo_width_split(
    audio: np.ndarray,
    rate: int,
    width: float,
    split_hz: float,
) -> np.ndarray:
    """
    Apply M/S width only to the high band (Linkwitz-Riley split).

    Keeps sub and low-mid phase relationships tighter — closer to how many
    mastering engineers treat width (LF stable, HF opens up).
    """
    if abs(width - 1.0) < 1e-5:
        return audio
    if split_hz <= 20.0:
        return apply_stereo_width(audio, width)

    low = lr4_filter(audio, split_hz, rate, "lp")
    high = lr4_filter(audio, split_hz, rate, "hp")
    high_w = apply_stereo_width(high, width)
    return low + high_w


def apply_mono_bass(audio: np.ndarray, rate: int, cutoff_hz: float) -> np.ndarray:
    """
    Remove stereo information below cutoff_hz to centre the bass.
    """
    mid, side = encode_ms(audio)
    side = butter_filter(side, cutoff_hz, rate, "hp")
    return decode_ms(mid, side)
