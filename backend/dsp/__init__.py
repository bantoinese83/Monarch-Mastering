"""
DSP sub-package — public surface area.

Import anything the engine or tests need from here.
"""

from .analysis import (
    generate_spectrogram,
    measure_dynamic_range,
    measure_loudness,
    measure_stereo_width_pct,
    measure_true_peak,
    peak_normalize,
    remove_dc,
    tpdf_dither,
)
from .dynamics import (
    apply_dynamic_eq,
    compress_band,
    lookahead_limit,
    multiband_compress,
)
from .filters import (
    butter_filter,
    decode_ms,
    encode_ms,
    high_shelf,
    lr4_filter,
    tilt_filter,
)
from .jit_kernels import (
    jit_ballistics,
    jit_exciter,
    jit_hard_clip,
    jit_release_smooth,
    jit_tape_saturate,
    jit_tube_saturate,
)
from .saturation import (
    apply_air_shelf,
    apply_exciter,
    apply_parallel_saturation,
)
from .stereo import (
    apply_mono_bass,
    apply_stereo_width,
    apply_stereo_width_split,
)

__all__ = [
    "encode_ms", "decode_ms", "butter_filter", "lr4_filter",
    "tilt_filter", "high_shelf",
    "jit_tube_saturate", "jit_tape_saturate", "jit_ballistics",
    "jit_hard_clip", "jit_exciter", "jit_release_smooth",
    "compress_band", "multiband_compress", "lookahead_limit", "apply_dynamic_eq",
    "apply_parallel_saturation", "apply_air_shelf", "apply_exciter",
    "apply_stereo_width", "apply_stereo_width_split", "apply_mono_bass",
    "measure_loudness", "measure_true_peak", "measure_dynamic_range",
    "measure_stereo_width_pct", "tpdf_dither", "remove_dc",
    "peak_normalize", "generate_spectrogram",
]
