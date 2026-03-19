"""
mastering_engine.py — SOTA v6.0 Mastering Pipeline Orchestrator.

This file owns only one thing: the order of operations.
Every DSP primitive lives in backend/dsp/*.

Bug-fixes vs prior version:
  - LUFS guard: catches -inf loudness (near-silence) before pyloudnorm normalize
  - Spectrogram: wrapped in try/except so it never crashes a render
  - Gain staging: two-pass approach (pre-clip headroom then post-limit LUFS verify)
  - config.py compatibility: mastering_config fields now match settings fields exactly

Pipeline:
  1.  DC Removal & Pre-headroom normalize
  2.  Parallel (Tube + Tape) Saturation Blend
  3.  Dynamic EQ & Resonance Suppression
  4.  M/S EQ (HPF, Tilt, Air shelf) + Mono-Bass Alignment
  5.  3-Band Linkwitz-Riley Multiband Glue
  6.  Psychoacoustic Stereo Widening
  7.  HF Harmonic Exciter
  8.  LUFS Normalization → target loudness
  9.  Soft-Knee Transient Hard-Clipping
  10. 4x Oversampled True-Peak Lookahead Limiter
  11. LUFS verification pass (trim any post-limiter overshoot)
  12. TPDF Dither
"""

from __future__ import annotations

import logging
import time
import warnings
from pathlib import Path

import librosa
import numpy as np
import pyloudnorm as pyln
import soundfile as sf

from .dsp import (
    apply_air_shelf,
    # Dynamics
    apply_dynamic_eq,
    apply_exciter,
    apply_mono_bass,
    # Saturation / HF
    apply_parallel_saturation,
    # Stereo
    apply_stereo_width,
    # EQ / Filters
    butter_filter,
    decode_ms,
    encode_ms,
    generate_spectrogram,
    high_shelf,
    # Limiter kernel (used for single-pass clip)
    jit_hard_clip,
    lookahead_limit,
    measure_dynamic_range,
    # Measurement & visualisation
    measure_loudness,
    measure_stereo_width_pct,
    measure_true_peak,
    multiband_compress,
    peak_normalize,
    # Pre-processing
    remove_dc,
    tilt_filter,
    tpdf_dither,
)
from .mastering_config import MasteringConfig

logger = logging.getLogger("MasteringEngine")


class MasteringEngine:
    """
    Thin orchestrator: loads audio, runs the DSP chain, writes output.

    All DSP logic is delegated to the dsp/ sub-package.
    The engine itself contains zero floating-point math — only routing.
    """

    def __init__(self, config: MasteringConfig | None = None) -> None:
        self.cfg = config or MasteringConfig()

    # ── Public API ────────────────────────────────────────────────────────────

    def process(self, input_path: str, output_path: str) -> dict[str, float]:
        """
        Execute the full mastering pipeline and return measurement metadata.

        Returns:
            Dict with keys: initial_lufs, lufs, peak_db, dr, stereo_width, process_time
        """
        t0   = time.perf_counter()
        cfg  = self.cfg

        # ── Load ──────────────────────────────────────────────────────────────
        audio, rate = self._load(input_path)
        initial_lufs = measure_loudness(audio, rate)

        # Spectrogram of original (non-blocking; errors are logged, not raised)
        self._try_spectrogram(audio, rate, output_path, suffix="_orig.png")

        # ── Pre-processing ────────────────────────────────────────────────────
        audio = remove_dc(audio)
        audio = peak_normalize(audio, cfg.pre_headroom_db, epsilon=cfg.epsilon)

        # ── Stage 1: Parallel Harmonic Saturation ─────────────────────────────
        logger.info("Stage 1: Parallel (Tube + Tape) Saturation Blend")
        audio = apply_parallel_saturation(audio, cfg.tube_drive_db, cfg.tape_drive_db)

        # ── Stage 2: Dynamic EQ (Resonance Control) ───────────────────────────
        logger.info("Stage 2: Dynamic EQ & Resonance Suppression")
        audio = apply_dynamic_eq(audio, rate, cfg)

        # ── Stage 3: M/S EQ + Mono Bass ──────────────────────────────────────
        logger.info("Stage 3: M/S EQ & Mono-Bass Alignment")
        audio = self._apply_ms_eq(audio, rate)
        audio = apply_mono_bass(audio, rate, cfg.bass_mono_hz)

        # ── Stage 4: 3-Band Multiband Compression ─────────────────────────────
        logger.info(f"Stage 4: 3-Band Multiband Dynamic Glue "
                    f"({cfg.mb_cross_low_hz:.0f}Hz / {cfg.mb_cross_high_hz:.0f}Hz)")
        audio = multiband_compress(audio, rate, cfg)

        # ── Stage 5: Stereo Width ─────────────────────────────────────────────
        logger.info("Stage 5: High-Frequency Excitation & Imaging")
        audio = apply_stereo_width(audio, cfg.stereo_width)

        # ── Stage 5b: HF Exciter ──────────────────────────────────────────────
        audio = apply_exciter(audio, rate, cfg.exciter_drive, cfg.exciter_hp_hz)

        # ── Stage 5c: Air Shelf ───────────────────────────────────────────────
        audio = apply_air_shelf(audio, rate, cfg.air_shelf_gain_db, cfg.air_shelf_hz)

        # ── Gain Staging → Target LUFS ─────────────────────────────────────────
        audio = self._normalize_loudness(audio, rate, cfg.target_lufs)

        # ── Stage 6: Soft-Knee Hard Clipper ───────────────────────────────────
        logger.info(f"Stage 6: Transient Clipping @ {cfg.clipper_threshold_db:.1f} dBFS")
        clip_ceiling = 10.0 ** (cfg.clipper_threshold_db / 20.0)
        audio = jit_hard_clip(audio, clip_ceiling)

        # ── Stage 7: True-Peak Lookahead Limiter ──────────────────────────────
        logger.info(f"Stage 7: {cfg.limiter_oversampling}x Oversampled True-Peak Limiting")
        audio = lookahead_limit(audio, rate, cfg)

        # ── Stage 8: Verify LUFS (catches any post-clipper loudness creep) ────
        audio = self._normalize_loudness(audio, rate, cfg.target_lufs)

        # ── Stage 9: Dither ───────────────────────────────────────────────────
        if cfg.apply_dither and cfg.output_bit_depth < 32:
            audio = tpdf_dither(audio, cfg.output_bit_depth)

        # ── Mastered Spectrogram ──────────────────────────────────────────────
        self._try_spectrogram(audio, rate, output_path, suffix="_master.png")

        # ── Measure & Write ───────────────────────────────────────────────────
        stats    = self._measure(audio, rate, initial_lufs)
        self._write(audio, rate, output_path)

        duration = time.perf_counter() - t0
        logger.info(
            f"✓ Complete in {duration:.2f}s | "
            f"{stats['lufs']:.1f} LUFS | {stats['peak_db']:.2f} dBTP | DR{stats['dr']:.0f}"
        )

        return {**stats, "process_time": round(duration, 2)}

    # ── Private helpers ───────────────────────────────────────────────────────

    def _load(self, path: str) -> tuple[np.ndarray, int]:
        """Load audio, force stereo [N, 2] float32, C-contiguous."""
        data, rate = librosa.load(path, sr=self.cfg.sample_rate, mono=False, dtype=np.float32)
        if data.ndim == 1:
            data = np.stack([data, data], axis=0)  # mono → dual-mono
        return np.ascontiguousarray(data.T, dtype=np.float32), rate

    def _apply_ms_eq(self, audio: np.ndarray, rate: int) -> np.ndarray:
        """EQ in the Mid/Side domain: HPF, tilt, high shelf on Mid; HPF on Side."""
        cfg = self.cfg
        mid, side = encode_ms(audio)
        mid  = butter_filter(mid, cfg.hpf_mid_hz, rate, "hp")
        side = butter_filter(side, cfg.hpf_side_hz, rate, "hp")
        mid  = tilt_filter(mid, rate, cfg.tilt_gain_db, f0=cfg.tilt_f0_hz)
        mid  = high_shelf(mid, cfg.high_shelf_hz, rate, cfg.high_shelf_gain_db)
        return decode_ms(mid, side)

    def _normalize_loudness(
        self, audio: np.ndarray, rate: int, target_lufs: float
    ) -> np.ndarray:
        """
        Normalize integrated loudness to target.

        Guards against -inf LUFS (silence / near-silence) by falling back
        to a peak-based normalize so the pipeline can still complete.
        """
        lufs = measure_loudness(audio, rate)

        if not np.isfinite(lufs) or lufs < -70.0:
            logger.warning(
                f"Integrated LUFS is {'−∞' if not np.isfinite(lufs) else f'{lufs:.1f}'} — "
                "falling back to peak normalisation."
            )
            return peak_normalize(audio, target_lufs, epsilon=self.cfg.epsilon)

        # Suppress pyloudnorm's "possible clipped samples" warning — we handle it
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            return pyln.normalize.loudness(audio, lufs, target_lufs)

    def _measure(self, audio: np.ndarray, rate: int, initial_lufs: float) -> dict[str, float]:
        """Return all quality measurements as a rounded dict."""
        cfg = self.cfg
        return {
            "initial_lufs": round(float(initial_lufs), 1) if np.isfinite(initial_lufs) else -99.0,
            "lufs":         round(measure_loudness(audio, rate), 1),
            "peak_db":      round(measure_true_peak(audio, rate, cfg.tp_oversampling, cfg.epsilon), 2),
            "dr":           round(measure_dynamic_range(audio, rate, cfg.dr_block_ms, cfg.dr_max, cfg.epsilon), 1),
            "stereo_width": measure_stereo_width_pct(audio, cfg.width_scale, cfg.width_max, cfg.epsilon),
        }

    def _write(self, audio: np.ndarray, rate: int, output_path: str) -> None:
        """Write mastered audio to disk as 24-bit PCM WAV for maximum fidelity."""
        subtype = "PCM_16" if self.cfg.output_bit_depth == 16 else "PCM_24"
        sf.write(output_path, audio, rate, subtype=subtype)

    def _try_spectrogram(
        self, audio: np.ndarray, rate: int, output_path: str, suffix: str
    ) -> None:
        """Attempt to generate a Mel-spectrogram PNG; silently skip on failure."""
        try:
            cfg = self.cfg
            path = str(Path(output_path).with_suffix("")) + suffix
            generate_spectrogram(
                audio, rate,
                output_path=path,
                n_mels=cfg.spec_n_mels,
                fmax=cfg.spec_fmax,
                dpi=cfg.spec_dpi,
            )
        except Exception as exc:
            logger.warning(f"Spectrogram generation skipped: {exc}")
