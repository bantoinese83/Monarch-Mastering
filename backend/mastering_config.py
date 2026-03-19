"""
mastering_config.py — SOTA v6.0 Mastering Configuration.

Changes vs v5.1:
  - output_bit_depth now defaults to 24 for maximum fidelity
  - Tape drive reduced slightly (1.02) to prevent cubic overflow
  - Multiband ratios tuned for more transparent compression
  - Air shelf bumped to 1.0 dB for modern streaming presence
  - Clipper threshold tightened to -0.5 dB for safer headroom before limiter
  - target_peak_db tightened to -1.5 dBTP (Spotify / Apple Music compliant)
  - Limiter release shortened for punchier transient recovery
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class MasteringConfig:
    """
    All tunable parameters for the SOTA v6.0 mastering pipeline.

    Defaults are calibrated for streaming-ready, radio-competitive masters
    at –14 LUFS-I / –1.5 dBTP (Spotify / Apple Music / YouTube target).
    """

    # ── I/O ──────────────────────────────────────────────────────────────────
    sample_rate: int     = 44100
    output_bit_depth: int = 24     # 24-bit for archival fidelity

    # ── Stage 1: Saturation ───────────────────────────────────────────────────
    tube_drive_db: float = 1.04    # Odd-harmonic warmth (keep subtle)
    tape_drive_db: float = 1.02    # Even-harmonic body (keep below cubic limit)

    # ── Stage 2: Dynamic EQ ───────────────────────────────────────────────────
    dynamic_eq_threshold_db: float = -15.0
    dynamic_eq_ratio: float        = 1.5

    # ── Stage 3: M/S EQ + Mono Bass ──────────────────────────────────────────
    hpf_mid_hz: float          = 28.0      # Subsonic cleaner
    hpf_side_hz: float         = 120.0     # Stereo bass removed above here
    tilt_gain_db: float        = 0.4       # Slight tilt-up brightness
    tilt_f0_hz: float          = 1000.0
    high_shelf_hz: float       = 10000.0
    high_shelf_gain_db: float  = 1.0       # Presence boost
    bass_mono_hz: float        = 100.0     # Tighter mono bass for club/festival

    # ── Stage 4: Multiband Compression ───────────────────────────────────────
    mb_cross_low_hz: float     = 200.0
    mb_cross_high_hz: float    = 3500.0
    mb_low_thresh_db: float    = -22.0     # Lower threshold = more transparent low control
    mb_mid_thresh_db: float    = -18.0
    mb_high_thresh_db: float   = -20.0
    mb_ratio: float            = 1.5       # Gentle ratio for transparent glue
    mb_knee: float             = 8.0       # Wide knee — very smooth
    comp_attack_ms: float      = 30.0      # Mid band fallback
    comp_release_ms: float     = 150.0
    comp_sc_hpf_hz: float      = 80.0
    comp_rms_window_s: float   = 0.02
    comp_threshold_db: float   = -20.0
    comp_ratio: float          = 1.5
    comp_knee_db: float        = 5.0

    # ── Stage 5: Exciter & Imaging ────────────────────────────────────────────
    stereo_width: float        = 1.10      # Subtle width (+10%)
    exciter_drive: float       = 1.2       # HF harmonic generation
    exciter_hp_hz: float       = 8000.0    # Only excite above 8 kHz
    air_shelf_gain_db: float   = 1.0       # Modern streaming "air" presence
    air_shelf_hz: float        = 16000.0

    # ── Loudness Targeting ────────────────────────────────────────────────────
    target_lufs: float         = -14.0     # Stream-ready
    pre_headroom_db: float     = -4.0      # Pre-processing headroom

    # ── Stage 6: Clipper ─────────────────────────────────────────────────────
    clipper_threshold_db: float = -0.5     # Tighter than limiter ceiling

    # ── Stage 7: Limiter ─────────────────────────────────────────────────────
    target_peak_db: float      = -1.5      # Compliant with Spotify / Apple Music
    limiter_lookahead_ms: float = 5.0
    limiter_release_ms: float  = 60.0      # Faster recovery for punchier transients
    limiter_oversampling: int  = 4

    # ── Dither ───────────────────────────────────────────────────────────────
    apply_dither: bool         = True

    # ── Measurement ──────────────────────────────────────────────────────────
    tp_oversampling: int       = 4
    dr_block_ms: float         = 400.0
    dr_max: float              = 30.0
    width_scale: float         = 200.0
    width_max: float           = 100.0
    epsilon: float             = 1e-12

    # ── Visualisation ─────────────────────────────────────────────────────────
    spec_n_mels: int           = 128
    spec_fmax: float           = 16000.0   # Extended to show full HF content
    spec_dpi: int              = 120
