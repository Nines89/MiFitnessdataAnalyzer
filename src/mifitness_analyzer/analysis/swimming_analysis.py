# analysis/swimming_analysis.py


from dataclasses import dataclass

from mifitness_analyzer.sports.swimming.models import SwimLength


@dataclass(frozen=True, slots=True)
class SwimInterval:
    """Intervallo temporale tra due vasche consecutive."""

    previous_length: SwimLength
    next_length: SwimLength

    @property
    def start_time(self) -> float:
        return self.previous_length.end_time

    @property
    def end_time(self) -> float:
        return self.next_length.start_time

    @property
    def duration_seconds(self) -> float:
        return self.end_time - self.start_time

    @property
    def overlaps(self) -> bool:
        return self.duration_seconds < 0


@dataclass(frozen=True, slots=True)
class SwimGroup:
    """Gruppo di vasche consecutive con criterio configurabile."""

    lengths: tuple[SwimLength, ...]
    target_distance_meters: float | None = None
    target_length_count: int | None = None

    def __post_init__(self):
        if (self.target_distance_meters is None) == (
            self.target_length_count is None
        ):
            raise ValueError(
                "Specificare esattamente un criterio di raggruppamento."
            )

    @property
    def length_count(self) -> int:
        return len(self.lengths)

    @property
    def distance_meters(self) -> float:
        return sum(
            length.distance_meters for length in self.lengths
        )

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
    def is_complete(self) -> bool:
        if self.target_distance_meters is not None:
            return self.distance_meters >= self.target_distance_meters

        return self.length_count == self.target_length_count


def calculate_intervals(
    lengths: list[SwimLength],
) -> list[SwimInterval]:
    """Calcola gli intervalli temporali tra vasche consecutive."""

    ordered_lengths = sorted(
        lengths,
        key=lambda length: (length.start_time, length.end_time),
    )

    return [
        SwimInterval(
            previous_length=previous,
            next_length=following,
        )
        for previous, following in zip(
            ordered_lengths,
            ordered_lengths[1:],
        )
    ]


def group_swim_lengths(
    lengths: list[SwimLength],
    *,
    group_distance_meters: float | None = None,
    group_length_count: int | None = None,
) -> list[SwimGroup]:
    """Raggruppa le vasche per distanza o numero di vasche."""

    if (group_distance_meters is None) == (
        group_length_count is None
    ):
        raise ValueError(
            "Specificare una sola modalità: distanza o numero di vasche."
        )

    if group_distance_meters is not None and group_distance_meters <= 0:
        raise ValueError("La distanza deve essere positiva.")

    if group_length_count is not None and group_length_count <= 0:
        raise ValueError("Il numero di vasche deve essere positivo.")

    ordered_lengths = sorted(
        lengths,
        key=lambda length: (length.start_time, length.end_time),
    )

    groups = []
    current_lengths = []
    current_distance = 0.0

    for length in ordered_lengths:
        current_lengths.append(length)
        current_distance += length.distance_meters

        if group_distance_meters is not None:
            group_complete = current_distance >= group_distance_meters
        else:
            group_complete = len(current_lengths) >= group_length_count

        if group_complete:
            groups.append(
                SwimGroup(
                    lengths=tuple(current_lengths),
                    target_distance_meters=group_distance_meters,
                    target_length_count=group_length_count,
                )
            )
            current_lengths = []
            current_distance = 0.0

    if current_lengths:
        groups.append(
            SwimGroup(
                lengths=tuple(current_lengths),
                target_distance_meters=group_distance_meters,
                target_length_count=group_length_count,
            )
        )

    return groups
