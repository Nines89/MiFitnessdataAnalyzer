# sports/swimming/models.py

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class SwimLength:
    """Singola vasca o intervallo di pausa."""

    start_time: float
    end_time: float
    distance_meters: float
    strokes: int | None
    stroke_rate: int | None
    calories: int | None
    stroke: int | None = None
    active: bool = True
    swolf: int | None = None

    @property
    def duration_seconds(self) -> float:
        return self.end_time - self.start_time


@dataclass(frozen=True, slots=True)
class SwimLap:
    """Raggruppamento temporale di vasche e pause."""

    lengths: tuple[SwimLength, ...]

    @property
    def start_time(self) -> float:
        return self.lengths[0].start_time

    @property
    def end_time(self) -> float:
        return self.lengths[-1].end_time

    @property
    def duration_seconds(self) -> float:
        return self.end_time - self.start_time

    @property
    def distance_meters(self) -> float:
        return sum(length.distance_meters for length in self.lengths)

    @property
    def active_lengths(self) -> tuple[SwimLength, ...]:
        return tuple(length for length in self.lengths if length.active)


@dataclass(frozen=True, slots=True)
class HeartRateSample:
    """Campione di frequenza cardiaca associato a un istante."""

    timestamp: int
    bpm: int


@dataclass(frozen=True, slots=True)
class SwimmingMarker:
    """Marker di evento del flusso FDS del nuoto."""

    timestamp: int
    code: int
    value_a: int
    value_b: int
    raw_data: bytes
