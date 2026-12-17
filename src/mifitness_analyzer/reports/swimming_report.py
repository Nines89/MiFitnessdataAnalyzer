from datetime import datetime, timedelta, timezone

from mifitness_analyzer.parsers.swimming_decoder import (
    reconstruct_heart_rate,
    reconstruct_swim_lengths,
)
from mifitness_analyzer.analysis.swimming_analysis import (
    calculate_intervals,
)


def _format_duration(seconds: float) -> str:
    """Formatta una durata in HH:MM:SS oppure MM:SS."""

    total_seconds = round(seconds)
    minutes, seconds = divmod(total_seconds, 60)
    hours, minutes = divmod(minutes, 60)

    if hours:
        return f"{hours:02d}:{minutes:02d}:{seconds:02d}"

    return f"{minutes:02d}:{seconds:02d}"


def _format_pace(duration_seconds: float, distance_meters: float) -> str:
    """Calcola il passo medio in formato MM:SS/100m."""

    if distance_meters <= 0:
        return "-"

    pace_seconds = duration_seconds / distance_meters * 100

    return f"{_format_duration(pace_seconds)}/100m"


def render_swimming_report(header, segment, records) -> str:
    """Genera un report leggibile dell'allenamento di nuoto."""

    lines = []

    # Ricostruzione dati
    heart_rate_samples = reconstruct_heart_rate(
        records,
        start_timestamp=header.timestamp,
    )

    swim_lengths = reconstruct_swim_lengths(records)

    swim_lengths = sorted(
        (length for length in swim_lengths if length.active),
        key=lambda length: (length.start_time, length.end_time),
    )

    intervals = calculate_intervals(swim_lengths)

    # Statistiche generali
    total_distance = sum(
        length.distance_meters for length in swim_lengths
    )

    swimming_duration = sum(
        length.duration_seconds for length in swim_lengths
    )

    interval_duration = sum(
        max(0, interval.duration_seconds)
        for interval in intervals
    )

    overlap_count = sum(
        interval.overlaps for interval in intervals
    )

    lines.append("ALLENAMENTO NUOTO")
    lines.append("=" * 50)

    # Dati grezzi del payload FDS decodificato
    start_datetime = datetime.fromtimestamp(
        header.timestamp,
        tz=timezone(timedelta(minutes=header.timezone_offset_minutes)),
    )
    lines.append(
        f"Timestamp: {start_datetime.strftime('%d/%m/%Y %H:%M:%S')}"
    )
    lines.append(f"Record decodificati: {len(records)}")

    lines.append(f"Distanza: {total_distance:.0f} m")
    lines.append(f"Vasche: {len(swim_lengths)}")
    lines.append(
        f"Tempo di nuotata: {_format_duration(swimming_duration)}"
    )
    lines.append(
        f"Tempo tra vasche: {_format_duration(interval_duration)}"
    )
    lines.append(
        f"Passo medio attivo: "
        f"{_format_pace(swimming_duration, total_distance)}"
    )

    if swim_lengths:
        observed_duration = (
            swim_lengths[-1].end_time - swim_lengths[0].start_time
        )

        lines.append(
            f"Finestra osservata: {_format_duration(observed_duration)}"
        )

    if overlap_count:
        lines.append(
            f"ATTENZIONE: {overlap_count} intervalli con sovrapposizioni."
        )

    # Frequenza cardiaca
    lines.append("")
    lines.append("FREQUENZA CARDIACA")
    lines.append("-" * 50)

    if heart_rate_samples:
        bpm_values = [
            sample.bpm for sample in heart_rate_samples
        ]

        lines.append(f"Campioni validi: {len(bpm_values)}")
        lines.append(f"Minima: {min(bpm_values)} bpm")
        lines.append(f"Massima: {max(bpm_values)} bpm")
        lines.append(
            f"Media: {sum(bpm_values) / len(bpm_values):.1f} bpm"
        )
    else:
        lines.append("Nessun campione HR disponibile.")

    # Statistiche aggregate delle vasche
    lines.append("")
    lines.append("STATISTICHE AGGREGATE VASCHE")
    lines.append("-" * 50)

    if swim_lengths:
        durations = [
            length.duration_seconds for length in swim_lengths
        ]
        distances = [
            length.distance_meters for length in swim_lengths
        ]

        lines.append(
            f"Durata vasca - min: {_format_duration(min(durations))} | "
            f"max: {_format_duration(max(durations))} | "
            f"media: {_format_duration(sum(durations) / len(durations))}"
        )
        lines.append(
            f"Distanza vasca - min: {min(distances):.0f} m | "
            f"max: {max(distances):.0f} m | "
            f"media: {sum(distances) / len(distances):.1f} m"
        )
    else:
        lines.append("Nessuna vasca ricostruita.")

    # Dettaglio vasche e intervalli
    lines.append("")
    lines.append("DETTAGLIO VASCHE")
    lines.append("-" * 75)

    if not swim_lengths:
        lines.append("Nessuna vasca ricostruita.")
    else:
        lines.append(
            f"{'#':>3} | {'Distanza':>9} | {'Nuotata':>10} | "
            f"{'Passo':>12} | {'Intervallo successivo':>21}"
        )

        lines.append("-" * 75)

        for index, length in enumerate(swim_lengths):
            duration = length.duration_seconds

            pace = _format_pace(
                duration,
                length.distance_meters,
            )

            if index < len(intervals):
                interval = intervals[index]
                gap = interval.duration_seconds

                if gap < 0:
                    interval_text = (
                        f"ANOMALIA {abs(gap):.1f}s"
                    )
                else:
                    interval_text = _format_duration(gap)
            else:
                interval_text = "-"

            lines.append(
                f"{index + 1:>3} | "
                f"{length.distance_meters:>7.0f} m | "
                f"{_format_duration(duration):>10} | "
                f"{pace:>12} | "
                f"{interval_text:>21}"
            )

    lines.append("")
    lines.append(
        "Nota: gli intervalli indicano il tempo tra la fine di una "
        "vasca e l'inizio della successiva. Non sono necessariamente "
        "pause effettive."
    )

    return "\n".join(lines)