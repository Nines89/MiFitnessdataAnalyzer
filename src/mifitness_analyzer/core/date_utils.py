from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo


TIMEZONE = ZoneInfo("Europe/Rome")


def parse_date(value: str) -> date:
    """Converte una stringa GG/MM/AAAA in una data."""

    try:
        return datetime.strptime(value.strip(), "%d/%m/%Y").date()
    except ValueError as exc:
        raise ValueError(
            "Data non valida. Utilizzare il formato GG/MM/AAAA."
        ) from exc


def get_day_timestamp_range(target_date: date) -> tuple[int, int]:
    """Restituisce timestamp Unix di inizio e fine giornata."""

    start = datetime.combine(
        target_date,
        time.min,
        tzinfo=TIMEZONE,
    )

    end = datetime.combine(
        target_date + timedelta(days=1),
        time.min,
        tzinfo=TIMEZONE,
    )

    return int(start.timestamp()), int(end.timestamp())