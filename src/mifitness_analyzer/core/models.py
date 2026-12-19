# core/models.py

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path


@dataclass
class Activity:
    """Modello comune per qualsiasi attività Mi Fitness."""

    activity_id: str
    sport: str

    start_time: datetime
    end_time: datetime
    duration_seconds: int

    distance_meters: float | None = None
    calories: int | None = None

    avg_heart_rate: float | None = None
    min_heart_rate: int | None = None
    max_heart_rate: int | None = None

    raw_data_path: Path | None = None
    processed_data_path: Path | None = None

    metadata: dict[str, object] = field(default_factory=dict)

    @property
    def duration_formatted(self) -> str:
        """Restituisce la durata nel formato HH:MM:SS."""
        hours, remainder = divmod(self.duration_seconds, 3600)
        minutes, seconds = divmod(remainder, 60)

        return f"{hours:02d}:{minutes:02d}:{seconds:02d}"

    def __post_init__(self):
        if not self.activity_id:
            raise ValueError("activity_id non può essere vuoto")

        if not self.sport:
            raise ValueError("sport non può essere vuoto")

        if self.duration_seconds < 0:
            raise ValueError("La durata non può essere negativa")

        if self.distance_meters is not None and self.distance_meters < 0:
            raise ValueError("La distanza non può essere negativa")