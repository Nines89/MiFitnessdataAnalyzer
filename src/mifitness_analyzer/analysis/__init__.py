"""Moduli di analisi per gli allenamenti."""

from .swim_pause_detection import (
    LengthObservation,
    PauseDetectionConfig,
    detect_rest_periods,
    evaluate_detection,
)

__all__ = [
    "LengthObservation",
    "PauseDetectionConfig",
    "detect_rest_periods",
    "evaluate_detection",
]