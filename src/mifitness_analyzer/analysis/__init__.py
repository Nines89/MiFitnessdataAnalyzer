"""Moduli di analisi per gli allenamenti."""

from .swim_pause_detection import (
    PauseDetectionConfig,
    detect_rest_periods,
    estimate_rest_duration,
    split_lengths_with_pauses,
)

__all__ = [
    "PauseDetectionConfig",
    "detect_rest_periods",
    "estimate_rest_duration",
    "split_lengths_with_pauses",
]