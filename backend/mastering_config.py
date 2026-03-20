"""
mastering_config.py — Mastering configuration (v8).

Tuned as a streaming-first chain: glue without obvious pumping, HF clarity without
ESS buildup, and width that stays safe on phones / mono bass.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class MasteringConfig:
    """
    All tunable parameters for the mastering pipeline.

    Targets ≈ −14 LUFS‑I with ≈ −1.0 dBTP (competitive on streaming; still safe).
    """

    # ── I/O ──────────────────────────────────────────────────────────────────
    sample_rate: int = 44100
    output_bit_depth: int = 24

    # ── Stage 1: Saturation (parallel blend = unity-ish, musical headroom) ───
    tube_drive_db: float = 1.02
    tape_drive_db: float = 1.0
    # More dry = clearer transients; tube/tape sends add colour without mush
    sat_dry: float = 0.56
    sat_tube_wet: float = 0.22
    sat_tape_wet: float = 0.22

    # ── Stage 2: Dynamic EQ + sibilance ──────────────────────────────────────
    dynamic_eq_threshold_db: float = -15.5
    dynamic_eq_ratio: float = 1.42
    sibilance_freq_hz: float = 6400.0
    sibilance_threshold_db: float = -17.5
    sibilance_ratio: float = 2.0

    # ── Stage 3: M/S EQ + mono bass + optional side “air” ────────────────────
    hpf_mid_hz: float = 25.0
    hpf_side_hz: float = 110.0
    tilt_gain_db: float = 0.32
    tilt_f0_hz: float = 900.0
    high_shelf_hz: float = 9500.0
    high_shelf_gain_db: float = 0.75
    bass_mono_hz: float = 90.0
    # Opens sides above vocal fundamentals without lifting congested mid
    side_shelf_hz: float = 11000.0
    side_shelf_gain_db: float = 0.38

    # ── Stage 4: Multiband (crossovers + per-band time constants) ────────────
    mb_cross_low_hz: float = 185.0
    mb_cross_high_hz: float = 3150.0
    mb_low_thresh_db: float = -23.0
    mb_mid_thresh_db: float = -19.0
    mb_high_thresh_db: float = -20.5
    mb_ratio: float = 1.42
    mb_knee: float = 9.0
    mb_low_attack_ms: float = 58.0
    mb_low_release_ms: float = 340.0
    mb_mid_attack_ms: float = 26.0
    mb_mid_release_ms: float = 185.0
    mb_high_attack_ms: float = 7.5
    mb_high_release_ms: float = 95.0
    comp_sc_hpf_hz: float = 100.0
    comp_rms_window_s: float = 0.024
    comp_attack_ms: float = 26.0
    comp_release_ms: float = 185.0
    comp_threshold_db: float = -20.0
    comp_ratio: float = 1.5
    comp_knee_db: float = 5.0
    mb_makeup_max_db: float = 1.15

    # ── Stage 5: Imaging + HF (bandsplit width avoids low-mid phase smear) ─
    stereo_width: float = 1.065
    stereo_width_split_hz: float = 380.0
    exciter_drive: float = 1.08
    exciter_hp_hz: float = 7500.0
    exciter_wet: float = 0.1
    air_shelf_gain_db: float = 0.72
    air_shelf_hz: float = 15000.0

    # ── Loudness staging ───────────────────────────────────────────────────
    target_lufs: float = -14.0
    pre_headroom_db: float = -4.5
    lufs_fallback_peak_db: float = -3.0

    # ── Stage 6–7: Clip + limit (clip slightly below ceiling → limiter does TP) ─
    clipper_threshold_db: float = -0.65
    target_peak_db: float = -1.0
    limiter_lookahead_ms: float = 5.5
    limiter_release_ms: float = 78.0
    limiter_oversampling: int = 4

    # ── Dither ───────────────────────────────────────────────────────────────
    apply_dither: bool = True

    # ── Measurement ──────────────────────────────────────────────────────────
    tp_oversampling: int = 4
    dr_block_ms: float = 400.0
    dr_max: float = 30.0
    width_scale: float = 200.0
    width_max: float = 100.0
    epsilon: float = 1e-12

    # ── Visualisation ────────────────────────────────────────────────────────
    spec_n_mels: int = 128
    spec_fmax: float = 16000.0
    spec_dpi: int = 120
