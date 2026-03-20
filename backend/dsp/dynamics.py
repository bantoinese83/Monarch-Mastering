"""
dynamics.py — Compression, limiting, and dynamic EQ.

Fixes / improvements:
  - lookahead_limit: true lookahead via forward peak envelope (no np.roll wrap glitch)
  - multiband_compress: capped RMS makeup when bands are quieter than dry sum
  - apply_dynamic_eq: extra HF band for sibilance control (fast ballistics)
"""

from __future__ import annotations

import numpy as np
import scipy.signal as sig
from scipy.ndimage import maximum_filter1d

from .filters import butter_filter, lr4_filter
from .jit_kernels import jit_ballistics, jit_release_smooth


def compress_band(
    audio: np.ndarray,
    rate: int,
    threshold_db: float,
    ratio: float,
    knee_db: float,
    attack_ms: float,
    release_ms: float,
    sc_hpf_hz: float,
    rms_window_s: float,
    epsilon: float,
) -> np.ndarray:
    """
    RMS compressor with sidechain HPF and soft knee.

    Input/output: [N, 2] stereo float32
    Gain curve is computed on mono sidechain, applied to stereo signal.
    """
    detector = np.mean(audio, axis=1)  # [N] mono sidechain
    detector = butter_filter(detector, sc_hpf_hz, rate, "hp")

    window = max(1, int(rms_window_s * rate))
    rms = np.sqrt(np.convolve(detector ** 2, np.ones(window) / window, mode="same") + epsilon)
    level_db = 20.0 * np.log10(rms + epsilon)

    gr_db = np.zeros_like(level_db)
    lo = threshold_db - knee_db / 2.0
    hi = threshold_db + knee_db / 2.0

    over_mask = level_db > hi
    gr_db[over_mask] = (threshold_db - level_db[over_mask]) * (1.0 - 1.0 / ratio)

    knee_mask = (level_db > lo) & (level_db <= hi)
    if np.any(knee_mask):
        diff = level_db[knee_mask] - lo
        gr_db[knee_mask] = -(1.0 - 1.0 / ratio) * (diff ** 2) / (2.0 * knee_db)

    atk_c = np.exp(-1.0 / max(1.0, attack_ms * rate / 1000.0))
    rel_c = np.exp(-1.0 / max(1.0, release_ms * rate / 1000.0))
    smoothed_gr = jit_ballistics(gr_db, atk_c, rel_c)  # [N]
    return audio * (10.0 ** (smoothed_gr / 20.0))[:, np.newaxis]  # [N, 2]


def multiband_compress(audio: np.ndarray, rate: int, cfg) -> np.ndarray:
    """
    3-band Linkwitz-Riley crossover + per-band compression.

    Bands are recombined phase-coherently after processing.
    Capped RMS makeup restores level lost to compression without overcooking.
    """
    rms_in = float(np.sqrt(np.mean(audio ** 2) + cfg.epsilon))

    low = lr4_filter(audio, cfg.mb_cross_low_hz, rate, "lp")
    rem = lr4_filter(audio, cfg.mb_cross_low_hz, rate, "hp")
    mid = lr4_filter(rem, cfg.mb_cross_high_hz, rate, "lp")
    high = lr4_filter(rem, cfg.mb_cross_high_hz, rate, "hp")

    base_kwargs = dict(
        rate=rate,
        ratio=cfg.mb_ratio,
        knee_db=cfg.mb_knee,
        sc_hpf_hz=cfg.comp_sc_hpf_hz,
        rms_window_s=cfg.comp_rms_window_s,
        epsilon=cfg.epsilon,
    )

    low_out = compress_band(
        low,
        threshold_db=cfg.mb_low_thresh_db,
        attack_ms=cfg.mb_low_attack_ms,
        release_ms=cfg.mb_low_release_ms,
        **base_kwargs,
    )
    mid_out = compress_band(
        mid,
        threshold_db=cfg.mb_mid_thresh_db,
        attack_ms=cfg.mb_mid_attack_ms,
        release_ms=cfg.mb_mid_release_ms,
        **base_kwargs,
    )
    high_out = compress_band(
        high,
        threshold_db=cfg.mb_high_thresh_db,
        attack_ms=cfg.mb_high_attack_ms,
        release_ms=cfg.mb_high_release_ms,
        **base_kwargs,
    )

    out = low_out + mid_out + high_out
    rms_out = float(np.sqrt(np.mean(out ** 2) + cfg.epsilon))
    cap = 10.0 ** (cfg.mb_makeup_max_db / 20.0)
    if rms_out > cfg.epsilon and rms_in > cfg.epsilon and cfg.mb_makeup_max_db > 0.0:
        g = float(np.clip(rms_in / rms_out, 1.0, cap))
        out *= g
    return out


def apply_dynamic_eq(audio: np.ndarray, rate: int, cfg) -> np.ndarray:
    """
    Dynamic EQ — tames room resonances and harsh ess when those bands spike.

    Bands: 250 Hz mud, 3.2 kHz presence, ~6.5 kHz sibilance (faster ballistics).
    """
    audio = _suppress_resonance(
        audio,
        rate,
        freq=250.0,
        threshold_db=cfg.dynamic_eq_threshold_db - 2.0,
        ratio=cfg.dynamic_eq_ratio,
    )
    audio = _suppress_resonance(
        audio,
        rate,
        freq=3200.0,
        threshold_db=cfg.dynamic_eq_threshold_db,
        ratio=cfg.dynamic_eq_ratio,
    )
    audio = _suppress_resonance(
        audio,
        rate,
        freq=cfg.sibilance_freq_hz,
        threshold_db=cfg.sibilance_threshold_db,
        ratio=cfg.sibilance_ratio,
        attack_ms=3.0,
        release_ms=42.0,
        bandwidth_oct=0.22,
    )
    return audio


def _suppress_resonance(
    audio: np.ndarray,
    rate: int,
    freq: float,
    threshold_db: float,
    ratio: float,
    attack_ms: float = 15.0,
    release_ms: float = 150.0,
    bandwidth_oct: float = 0.2,
) -> np.ndarray:
    """
    Gain-rides a narrow bandpass region to pull down resonant peaks.

    Detection is mono; gain reduction is applied in stereo (linked).
    """
    nyq = rate / 2.0
    f_lo = max(freq * (1.0 - bandwidth_oct), 20.0)
    f_hi = min(freq * (1.0 + bandwidth_oct), nyq * 0.95)
    if f_lo >= f_hi * 0.98:
        return audio

    det_sos = sig.butter(2, [f_lo, f_hi], btype="bandpass", fs=rate, output="sos")
    det_sig = sig.sosfiltfilt(det_sos, audio, axis=0)  # [N, 2]

    rms = np.sqrt(np.mean(det_sig ** 2, axis=1) + 1e-10)
    rms_db = 20.0 * np.log10(rms + 1e-10)

    gr_db = np.where(
        rms_db > threshold_db,
        (threshold_db - rms_db) * (1.0 - 1.0 / ratio),
        0.0,
    )

    atk_c = np.exp(-1.0 / max(1.0, attack_ms * rate / 1000.0))
    rel_c = np.exp(-1.0 / max(1.0, release_ms * rate / 1000.0))
    smoothed_gr = jit_ballistics(gr_db, atk_c, rel_c)

    return audio * (10.0 ** (smoothed_gr / 20.0))[:, np.newaxis]


def lookahead_limit(audio: np.ndarray, rate: int, cfg) -> np.ndarray:
    """
    Oversampled true-peak lookahead limiter.

    Uses a forward peak envelope (no time-domain wrap) so transients are caught
    before they hit the ceiling, then a release-smoothed gain trajectory.
    """
    os_factor = cfg.limiter_oversampling

    audio_os = sig.resample_poly(audio, os_factor, 1) if os_factor > 1 else audio.copy()
    rate_os = rate * os_factor if os_factor > 1 else rate

    ceiling = 10.0 ** (cfg.target_peak_db / 20.0)
    delay_samples = max(1, int(cfg.limiter_lookahead_ms * rate_os / 1000.0))
    rel_c = np.exp(-1.0 / max(1.0, cfg.limiter_release_ms * rate_os / 1000.0))

    peaks = np.max(np.abs(audio_os), axis=1)
    d = delay_samples
    forward_peak = (
        peaks
        if d <= 1
        else maximum_filter1d(peaks, size=d, mode="nearest", origin=-(d // 2))
    )

    target_gain = np.where(
        forward_peak > ceiling,
        ceiling / (forward_peak + cfg.epsilon),
        1.0,
    )
    smooth_gain = jit_release_smooth(target_gain, rel_c)
    limited_os = audio_os * smooth_gain[:, np.newaxis]

    limited = sig.resample_poly(limited_os, 1, os_factor) if os_factor > 1 else limited_os

    np.clip(limited, -ceiling, ceiling, out=limited)
    return limited
